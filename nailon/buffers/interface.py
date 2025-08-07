"""
Interface: SampleBuffer

Defines the standard buffer contract for sample-by-sample audio processing
in the Nailon pipeline. Buffers store a rolling window of audio history
and provide efficient, peek-based access for feature extraction and filtering.

This interface is implemented by all buffers in `nailon.buffers`.

Design goals:
- Deterministic and constant-time access to recent samples
- Realtime compatibility via single-sample `hop()` model
- Backend-neutral: supports array, numpy, or other storage backends
- Explicit control over type conversion via ProcessingConfig
"""

from abc import ABC, abstractmethod


class SampleBuffer(ABC):
	"""
	Abstract base class for sample buffers in Nailon.

	All implementations must support:
	- A fixed-size, forward-only buffer of audio samples
	- Single-sample updates via `hop()`
	- Indexed lookback access via `peek(offset)`
	- Snapshot export for debug or visualisation

	The buffer behaves as a rolling window over recent samples.
	The most recent sample is always at `peek(0)`; older samples are
	accessed by increasing the offset.

	Notes:
	- `peek(0)` is equivalent to `added()`
	- `removed()` returns the sample that was overwritten by the last `hop()`
	- Negative or out-of-bounds offsets in `peek()` may raise IndexError
	  (see individual implementation for allowed behaviours)
	"""

	@abstractmethod
	def hop(self):
		"""
	Advance the buffer by one sample.

	Fetches the next sample from the connected provider and
	appends it to the buffer, overwriting the oldest.

	Raises:
		StopIteration: if the sample source is exhausted.
		Any: underlying exceptions from provider.
		"""
		pass

	@abstractmethod
	def peek(self, offset: int = 0) -> float:
		"""
	Retrieve a sample `offset` steps before the most recent.

	Offset 0 returns the newest sample;
	larger offsets access progressively older samples.

	Implementations MAY choose to support:
	- Negative indices (interpreted as from the oldest)
	- Modular access (wrap-around indexing)

	But these are not guaranteed and may raise IndexError.

	Args:
		offset (int): Number of steps back in time (0 = newest)

	Returns:
		float: The requested sample, cast to processing dtype.

	Raises:
		IndexError: If the offset is not supported
		"""
		pass

	@abstractmethod
	def added(self) -> float:
		"""
	Return the most recently added sample.

	Equivalent to `peek(0)`.

	Returns:
		float: Latest sample in the buffer.
		"""
		pass

	@abstractmethod
	def removed(self) -> float:
		"""
	Return the sample most recently overwritten.

	This is the value displaced by the last `hop()`.

	Returns:
		float: Oldest sample that was removed.
		"""
		pass

	@abstractmethod
	def snapshot(self):
		"""
	Return a full snapshot of the buffer contents.

	This is intended for debug or visualisation purposes only —
	processing code should rely on `peek()` or `added()`.

	Returns:
		list or np.ndarray: All samples in correct time order
		                    (oldest → newest).
		"""
		pass
