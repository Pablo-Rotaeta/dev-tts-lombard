# nailon/processors/interface.py
"""
Processor base class (no returns; slot-bank I/O).

Contract
--------
- A processor declares named inputs/outputs via requires()/provides().
- At build-time, the orchestrator compiles a SlotBank and topologically orders
  processors so that every requirement is satisfied exactly once.
- At runtime:
	- orchestrator seeds slots (e.g., "current") before calling update()
	- orchestrator calls processors in the compiled order
	- processors read via pre-compiled integer indices and write results
	- processors RETURN NOTHING; all communication goes through slots

Why compile indices?
	Avoid per-tick dict lookups. Name→index happens once in bind().

History budget hint (build-time only)
-------------------------------------
Some processors need a minimum amount of readable history from the buffer
(e.g., a peek-tap for offsets=(0,7,25) needs 26 samples). To keep the hot
loop free of checks while still right-sizing buffers and emitting useful
build-time notices, a processor may override history_depth_hint() to
declare its minimum requirement. The orchestrator can then enforce that
the configured buffer size is large enough, and optionally suggest a
power-of-two size for peek-heavy pipelines.

Notes
-----
- No runtime validation inside update(); this is a hot loop.
- A processor may keep internal state; store it as private attributes.
- Access to the bound SampleBuffer is allowed (e.g., for direct storage
  indexing in specialised processors), but most processors should prefer
  slot-only I/O for clarity and composition.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Tuple

from nailon.buffers.interface import SampleBuffer
from nailon.processors.slots import SlotBank


class Processor(ABC):
	"""Abstract base for per-sample processors (no returns)."""

	# --- Declarations (build-time introspection) ----------------------------

	def requires(self) -> Tuple[str, ...]:
		"""Names of input slots this processor reads each tick."""
		return ()

	def provides(self) -> Tuple[str, ...]:
		"""Names of output slots this processor writes each tick."""
		return ()

	def slot_types(self) -> dict[str, str]:
		"""
		Optional: declare loose type hints for provided slots (e.g., "float", "bool").
		Used by build-time consistency checkers only; ignored at runtime.
		"""
		return {}

	def history_depth_hint(self) -> int:
		"""
		Optional: minimal history depth (in samples) required by this processor.

		Default: 0 (no explicit history requirement).

		Examples:
			- A peek-tap that exposes offsets (0, 7, 25) would return 26.
			- A windowed tracker that conceptually needs W samples may return W.

		Why:
			Allows the builder to validate buffer size once at startup and
			emit guidance (e.g., “buffer larger than required”, “consider
			next power-of-two”) without adding branches in the hot loop.
		"""
		return 0

	# --- Binding (performed once by orchestrator) ---------------------------

	def bind(self, *, buffer: SampleBuffer, slots: SlotBank) -> None:
		"""
		Compile name→index and cache fast references for the hot loop.

		We store:
			- self._buf: SampleBuffer (for peek/added/removed or direct storage access)
			- self._vals: list (mutable slot values, per tick)
			- self._ridx: tuple[int, ...] (indices aligned with requires())
			- self._widx: tuple[int, ...] (indices aligned with provides())

		No validation here: the orchestrator/slot-compiler guarantees that
		all required slots are provided exactly once before bind() is called.
		"""
		self._buf = buffer
		self._vals = slots.values
		self._ridx = tuple(slots.index[name] for name in self.requires())
		self._widx = tuple(slots.index[name] for name in self.provides())

	# --- Hot loop -----------------------------------------------------------

	@abstractmethod
	def update(self) -> None:
		"""
		Process one tick: read inputs from self._vals[...] and/or buffer,
		write outputs into self._vals[...] using indices in _widx.

		Must not return a value.
		"""
		raise NotImplementedError
