# nailon/sources/interface.py
"""
Sample-by-sample source interface for Nailon.

Contract
--------
A source produces *one integer sample per call* in the configured input dtype
(e.g., i16) and must support a strict pull-based loop:

	while not src.done():
		x = src.pull()
		# …process x…

Design goals
------------
	- Minimal, synchronous API (no asyncio here).
	- One-sample granularity, no hidden buffering contracts.
	- Explicit shutdown via close() so orchestrators can always clean up.
	- Optional "event sink" for startup feedback (INFO/WARNING) without
	  introducing runtime dependencies (MQTT, asyncio, etc.) into sources.

Notes
-----
Sources should raise StopIteration from `pull()` at end-of-stream as a normal
control signal. Any *impossible* runtime state (e.g., `pull()` after `close()`)
must raise `InvariantError` and abort the run — we never try to recover inside
the hot loop.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable

from nailon.configs import ProcessingConfig, Feedback
from nailon.configs.types import EventSink
from nailon.configs.errors import InvariantError


class SampleSource(ABC):
	"""
	Abstract base for sample-by-sample sources.

	Subclasses must implement:
		- pull() -> int      : return next integer sample
		- done() -> bool     : True iff no further samples will be produced
		- close() -> None    : release resources; idempotent

	Common behaviour provided here:
		- `events` sink wiring (optional)
		- `_closed` flag and a guard for misuse after close
	"""

	def __init__(self, cfg: ProcessingConfig, *, events: EventSink | None = None) -> None:
		"""
		Build-time only. Store references and wire the optional event sink.

		Why pass an event sink?
			Components remain synchronous and fast; the orchestrator can inject
			a sink whose `emit(Feedback)` forwards to MQTT on an asyncio task.
			This lets sources report *startup* feedback (e.g., warnings about
			format coercions) without any runtime coupling.
		"""
		self._cfg = cfg
		self._emit: Callable[[Feedback], None] = (events.emit if events is not None else lambda fb: None)
		self._closed: bool = False

	@abstractmethod
	def pull(self) -> int:
		"""
		Return the next integer sample.

		Normal end-of-stream should raise StopIteration.
		Misuse after `close()` must raise InvariantError.
		"""
		raise NotImplementedError

	@abstractmethod
	def done(self) -> bool:
		"""Return True iff no more samples will be produced."""
		raise NotImplementedError

	@abstractmethod
	def close(self) -> None:
		"""
		Release resources; must be idempotent.

		Implementations should set `self._closed = True`. Calls to `pull()`
		after `close()` must raise InvariantError.
		"""
		raise NotImplementedError

	# ── Helpers for subclasses ─────────────────────────────────────────────

	def _guard_open(self) -> None:
		"""
		Hot-loop invariant: using a closed source is a fatal error.

		Raise InvariantError instead of returning status codes to keep the
		hot loop branch-free; the runner will publish the error and exit.
		"""
		if self._closed:
			raise InvariantError(message="pull after close", component=self.__class__.__name__)
