"""
`SampleSource` — interface for Nailon audio input sources.

Defines the abstract contract that all audio sources in Nailon must follow.

All sources:
- Provide pull-based, sample-by-sample access
- Emit raw, integer PCM values with no scaling
- Signal completion explicitly (via `done()` or `StopIteration`)

This interface ensures full compatibility with the Nailon signal flow.
"""

from abc import ABC, abstractmethod


class SampleSource(ABC):
	"""
	Abstract base class for audio input sources in Nailon.

	All sources expose a minimal pull-based interface, returning one
	raw PCM sample per call. Sources must not buffer, scale, or modify
	samples beyond their declared format.

	Design notes:
	- The pull-only model supports real-time, demand-driven processing
	- Output values must match the declared `input_dtype` (typically i16 or i32)
	- Source implementations may be file readers, signal generators, or live input
	- No shared or global state is allowed between sources
	"""

	@abstractmethod
	def pull(self) -> int:
		"""
		Retrieve the next raw PCM sample.

		Returns:
			int: A single sample value matching the declared input dtype.

		Raises:
			StopIteration: If the stream is exhausted (optional alternative to `done()`).
		"""
		pass

	@abstractmethod
	def done(self) -> bool:
		"""
		Check whether the source has finished emitting samples.

		Returns:
			bool: True if no further samples will be produced.
		"""
		pass
