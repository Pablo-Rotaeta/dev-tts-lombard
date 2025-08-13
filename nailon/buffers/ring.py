"""
RingBuffer: A sample-by-sample circular buffer with dual-inverted prefill.

Implements the SampleBuffer interface using a fixed-size ring (circular) buffer
backed by Python's `array.array` or optionally NumPy.

This buffer:
- Converts raw input to a consistent processing dtype
- Stores a fixed number of most recent samples
- Supports peek() access with offset (0 = newest)
- Tracks the most recently removed and added samples
- Prefills with dual-inverted bootstrap data to simulate valid history

This class is low-latency, forward-only, and suitable for online pipelines.
"""

import array

from nailon.buffers.interface import SampleBuffer
from nailon.configs import ProcessingConfig, ConfigError, InvariantError
from nailon.sources.interface import SampleSource


class RingBuffer(SampleBuffer):
	"""
	Ring buffer for sample-wise audio input with mirrored bootstrap.

	Initialises from a `SampleSource` by preloading a dual-inverted mirror of
	the first N samples (negated and reversed) to simulate prior history.

	Attributes:
		size (int): Number of retained samples (buffer size).
		buffer: Internal array.array or numpy array depending on backend.
		write_index (int): Current write position (circular index).
		_added (float): Most recently added value.
		_removed (float): Most recently overwritten value.
	"""

	def __init__(self, config: ProcessingConfig, source: SampleSource):
		self.config = config
		self.source = source
		self.size = config.buffer.size
		self.backend = config.buffer.backend

		# Resolve cast function from config (input → processing dtype)
		self.cast = config.resolve(
			dtype=config.sample.input_dtype,
			backend=config.buffer.backend,
			key="cast"
		)

		# Select backend and allocate buffer
		if self.backend == "array":
			typecode = config.resolve(
				dtype=config.buffer.processing_dtype,
				backend="array",
				key="typecode"
			)
			self.buffer = array.array(typecode, [0.0] * self.size)

		elif self.backend == "numpy":
			import numpy as np
			np_dtype = config.resolve(
				dtype=config.buffer.processing_dtype,
				backend="numpy",
				key="dtype"
			)
			self.buffer = np.zeros(self.size, dtype=np_dtype)

		else:
			# Build-time invalid backend — keep error family consistent
			raise ConfigError.unsupported_value(
				component="RingBuffer",
				field="backend",
				value=self.backend,
				allowed=["array", "numpy"],
			)

		self.write_index = 0
		self._prefill_dual_inverted()
		self.hop = self._bootstrap_hop  # Use delayed hop until prefill data is exhausted

	# ─────────────────────────────────────────────────────────────────────

	def _prefill_dual_inverted(self):
		"""Preload buffer with dual-inverted bootstrap (no real samples inserted)."""
		self._bootstrap_data = []

		# Step 1: Pull `size + 1` real samples for bootstrap (first for real hop, rest for mirrored prefill)
		for _ in range(self.size + 1):
			if self.source.done():
				# Build-time failure: source too short to create synthetic history
				raise ConfigError(
					code="CONFIG/SOURCE_TOO_SHORT",
					message="Source exhausted before buffer prefill completed",
					component="RingBuffer",
					field="size",
					value=self.size,
					context={"required_samples_for_prefill": self.size + 1},
				)
			sample = self.source.pull()
			self._bootstrap_data.append(sample)

		# Step 2: Insert reversed, negated copy of real samples [1:size+1]
		mirrored_slice = self._bootstrap_data[1:self.size + 1]
		for sample in reversed(mirrored_slice):
			mirrored = -sample
			casted = self.cast(mirrored)
			self.buffer[self.write_index] = casted
			self.write_index = (self.write_index + 1) % self.size

		# Step 3: Initialise _added and _removed to reflect the pre-hop state
		self._added = self.buffer[(self.write_index - 1) % self.size]
		self._removed = self.buffer[self.write_index % self.size]

	# ─────────────────────────────────────────────────────────────────────

	def _write_sample(self, sample: int | float):
		"""Write one sample to buffer, casting and updating ring index."""
		self._removed = self.buffer[self.write_index]
		self._added = self.cast(sample)
		self.buffer[self.write_index] = self._added
		self.write_index = (self.write_index + 1) % self.size

	def _bootstrap_hop(self):
		sample = self._bootstrap_data.pop(0)
		self._write_sample(sample)

		# One-time transition to real accessors
		if len(self._bootstrap_data) == self.size:
			self.peek = self._real_peek
			self.added = self._real_added
			self.removed = self._real_removed

		# Last bootstrap sample written — switch hop mode
		if not self._bootstrap_data:
			self.hop = self._real_hop

	def _real_hop(self):
		"""Pull a new sample from source and insert into buffer."""
		if self.source.done():
			raise StopIteration("End of input stream")
		sample = self.source.pull()
		self._write_sample(sample)

	# ─────────────────────────────────────────────────────────────────────

	def hop(self):
		"""Advance buffer by one sample (dispatch to bootstrap or real-time mode)."""
		raise NotImplementedError("hop() is not initialised")

	def peek(self, offset: int = 0) -> float:
		"""Stub for abstract method — replaced after first hop."""
		return self._pre_hop_error("peek")

	def added(self) -> float:
		"""Stub for abstract method — replaced after first hop."""
		return self._pre_hop_error("added")

	def removed(self) -> float:
		"""Stub for abstract method — replaced after first hop."""
		return self._pre_hop_error("removed")

	def _pre_hop_error(self, name: str):
		# Hot-loop misuse: unified runtime error family
		raise InvariantError(
			message=f"Cannot call `{name}()` before first hop(); buffer not yet populated with real samples",
			component="RingBuffer",
			context={"method": name},
		)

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

	def snapshot(self) -> list:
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
