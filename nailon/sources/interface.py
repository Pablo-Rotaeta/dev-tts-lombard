from abc import ABC, abstractmethod

class SampleSource(ABC):
	"""
	Abstract interface for all sample sources.

	Each implementation must support sample-by-sample
	pull-based audio access, and indicate when the stream is done.

	Sources must emit raw PCM integer samples (e.g. int16 or int32),
	consistent with the system's input_dtype configuration.
	"""

	@abstractmethod
	def pull(self) -> int:
		"""
		Retrieve the next sample.

		Returns:
			int: A single raw PCM sample matching input_dtype.
		"""
		pass

	@abstractmethod
	def done(self) -> bool:
		"""
		Check whether the source is exhausted.

		Returns:
			bool: True if no more samples will be produced.
		"""
		pass
