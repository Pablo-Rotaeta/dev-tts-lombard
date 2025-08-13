# nailon/buffers/ring.py
"""
RingBuffer: A sample-by-sample circular buffer with two init paths:
- mirror prefill (head stage): pull size+1 and fabricate fake history
- external seeding (pivot stage): coordinator provides fake history; runtime stays pull-only

Implements the SampleBuffer interface using a fixed-size ring (circular) buffer
backed by Python's `array.array` or optionally NumPy.

This buffer:
- Converts incoming values to a consistent processing dtype
- Stores a fixed number of most recent samples
- Supports peek() with offset (0 = newest)
- Tracks the most recently removed and added samples
- Prefills either by mirrored bootstrap (head) or by external history (pivot)

This class is low-latency, forward-only, and suitable for online pipelines.
"""

from __future__ import annotations

import array
from typing import Sequence

from nailon.buffers.interface import SampleBuffer
from nailon.configs import ProcessingConfig, ConfigError, InvariantError
from nailon.sources.interface import SampleSource


# nailon/buffers/ring.py
# … header & imports unchanged …

class RingBuffer(SampleBuffer):
	# … docstring unchanged …

	def __init__(self, config: ProcessingConfig, source: SampleSource, *, seed_history: Sequence[float] | None = None):
		self.config = config
		self.source = source
		self.size = config.buffer.size
		self.backend = config.buffer.backend
		self.prefill = getattr(config.buffer, "prefill", "mirror")  # default for older configs

		# Resolve caster for storage (processing dtype → backend)
		if self.backend == "array":
			typecode = config.resolve(dtype=config.buffer.processing_dtype, backend="array", key="typecode")
			self._cast_store = config.resolve(dtype=config.buffer.processing_dtype, backend="array", key="cast")
			self.buffer = array.array(typecode, [0.0] * self.size)
		elif self.backend == "numpy":
			import numpy as np
			self._cast_store = config.resolve(dtype=config.buffer.processing_dtype, backend="numpy", key="cast")
			np_dtype = config.resolve(dtype=config.buffer.processing_dtype, backend="numpy", key="dtype")
			self.buffer = np.zeros(self.size, dtype=np_dtype)  # type: ignore[attr-defined]
		else:
			raise ConfigError.unsupported_value(
				component="RingBuffer", field="backend", value=self.backend, allowed=["array", "numpy"],
			)

		# Ingest caster
		if self.prefill == "mirror":
			self._cast_ingest = config.resolve(
				dtype=config.sample.input_dtype,
				backend=self.backend if self.backend != "numpy" else "array",
				key="cast",
			)
		elif self.prefill == "external":
			self._cast_ingest = self._cast_store
		else:
			raise ConfigError.unsupported_value(
				component="RingBuffer", field="prefill", value=self.prefill, allowed=["mirror", "external"]
			)

		self.write_index = 0
		self._added = 0.0
		self._removed = 0.0

		# Guarded API until first real write completes
		self.peek = self._pre_hop_peek_error
		self.added = self._pre_hop_added_error
		self.removed = self._pre_hop_removed_error
		self._ready = False  # <— NEW: flip to True after first real write

		# Initialisation path
		if self.prefill == "mirror":
			self._prefill_dual_inverted()
			self.hop = self._bootstrap_hop
			if seed_history is not None:
				raise ConfigError.conflict(
					component="RingBuffer",
					field="seed_history",
					value=f"len={len(seed_history)}",
					context={"hint": "Do not pass seed_history when prefill='mirror'"},
				)
		else:  # external
			if seed_history is None:
				raise ConfigError.missing_field(
					component="RingBuffer",
					field="seed_history",
					context={"hint": "prefill='external' requires seed_history (oldest→newest)"},
				)
			self._seed_history_from_sequence(seed_history)
			self.hop = self._real_hop  # no bootstrap queue in external path

	# ─────────────────────────────────────────────────────────────────────

	def _prefill_dual_inverted(self) -> None:
		self._bootstrap_data: list[float] = []
		for _ in range(self.size + 1):
			if self.source.done():
				raise ConfigError(
					code="CONFIG/SOURCE_TOO_SHORT",
					message="Source exhausted before buffer prefill completed",
					component="RingBuffer",
					field="size",
					value=self.size,
					context={"required_samples_for_prefill": self.size + 1},
				)
			self._bootstrap_data.append(self.source.pull())

		mirrored_slice = self._bootstrap_data[1:self.size + 1]
		for sample in reversed(mirrored_slice):
			self.buffer[self.write_index] = self._cast_store(-self._cast_ingest(sample))
			self.write_index = (self.write_index + 1) % self.size

		self._added = self.buffer[(self.write_index - 1) % self.size]
		self._removed = self.buffer[self.write_index % self.size]

	def _bootstrap_hop(self) -> None:
		sample = self._bootstrap_data.pop(0)
		self._write_sample(sample)
		if not self._ready:			# <— NEW: flip once on first real write
			self._flip_accessors()
		if not self._bootstrap_data:
			self.hop = self._real_hop

	# ─────────────────────────────────────────────────────────────────────

	def seed_history(self, history: Sequence[float]) -> None:
		if self.prefill != "external":
			raise InvariantError(
				message="seed_history() only valid when prefill='external'",
				component="RingBuffer",
				context={"prefill": self.prefill},
			)
		self._seed_history_from_sequence(history)

	def _seed_history_from_sequence(self, history: Sequence[float]) -> None:
		if len(history) != self.size:
			raise ConfigError.out_of_range(
				component="RingBuffer",
				field="seed_history.length",
				value=len(history),
				min=self.size,
				max=self.size,
			)
		for i, v in enumerate(history):
			self.buffer[i] = self._cast_store(v)
		self.write_index = 0
		# still guarded; will flip on first real hop

	# ─────────────────────────────────────────────────────────────────────

	def _write_sample(self, sample: int | float) -> None:
		self._removed = self.buffer[self.write_index]
		self._added = self._cast_store(self._cast_ingest(sample))
		self.buffer[self.write_index] = self._added
		self.write_index = (self.write_index + 1) % self.size

	def _real_hop(self) -> None:
		if self.source.done():
			raise StopIteration("End of input stream")
		self._write_sample(self.source.pull())
		if not self._ready:			# <— NEW: flip once on first real write (external path)
			self._flip_accessors()

	# ─────────────────────────────────────────────────────────────────────

	def _flip_accessors(self) -> None:
		"""Enable real accessors after first real write; idempotent via _ready flag."""
		self.peek = self._real_peek
		self.added = self._real_added
		self.removed = self._real_removed
		self._ready = True

	# Public interface & guards (unchanged) …
	# peek/added/removed pre-hop errors, _real_peek/_real_added/_real_removed, snapshot()

	# ─────────────────────────────────────────────────────────────────────
	# Public interface (guarded until first real hop)

	def hop(self) -> None:
		"""Advance buffer by one sample (dispatch to bootstrap or real-time mode)."""
		raise NotImplementedError("hop() is not initialised")

	def peek(self, offset: int = 0) -> float:  # replaced after first hop
		return self._pre_hop_error("peek")

	def added(self) -> float:  # replaced after first hop
		return self._pre_hop_error("added")

	def removed(self) -> float:  # replaced after first hop
		return self._pre_hop_error("removed")

	def _pre_hop_error(self, name: str):
		# Hot-loop misuse: unified runtime error family
		raise InvariantError(
			message=f"Cannot call `{name}()` before first hop(); buffer not yet populated with real samples",
			component="RingBuffer",
			context={"method": name},
		)

	def _pre_hop_peek_error(self, offset: int = 0) -> float:
		return self._pre_hop_error("peek")

	def _pre_hop_added_error(self) -> float:
		return self._pre_hop_error("added")

	def _pre_hop_removed_error(self) -> float:
		return self._pre_hop_error("removed")

	def _real_peek(self, offset: int = 0) -> float:
		"""
		Return the sample at offset steps before the most recent.

		Args:
			offset (int): 0 = newest, 1 = one step back, etc.

		Returns:
			float: Sample value at that offset.

		Raises:
			InvariantError: If offset is negative or exceeds buffer size.
		"""
		if offset < 0 or offset >= self.size:
			raise InvariantError(
				message=f"peek offset {offset} out of bounds (0–{self.size - 1})",
				component="RingBuffer",
				context={"offset": offset, "size": self.size},
			)
		index = (self.write_index - 1 - offset) % self.size
		return self.buffer[index]

	def _real_added(self) -> float:
		"""Return the last sample added to the buffer (peek(0))."""
		return self._added

	def _real_removed(self) -> float:
		"""Return the sample most recently overwritten by a hop()."""
		return self._removed

	def snapshot(self) -> list[float]:
		"""
		Return a full copy of the buffer in time order (oldest to newest).

		Returns:
			list: Copy of buffer contents in logical order.
		"""
		if self.backend == "array":
			return list(self.buffer[self.write_index:] + self.buffer[:self.write_index])
		else:
			# Lazy import here to avoid global dependency
			import numpy as np
			return list(np.concatenate([
				self.buffer[self.write_index:], self.buffer[:self.write_index]
			]))
