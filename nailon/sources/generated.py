import math
from typing import Optional
from nailon.sources.interface import SampleSource
from nailon.configs.config import ProcessingConfig


class GeneratedSource(SampleSource):
	"""
	Pull-based synthetic waveform generator.

	Emits integer-valued audio samples generated in real-time style,
	typically a sine wave. Used for testing or offline simulation.

	Config fields (from ProcessingConfig.source):
		- signal (str): "sine", "noise", etc. (currently only "sine")
		- freq (float): Frequency in Hz (used by sine).
		- amplitude (int): Peak amplitude (within dtype range).
		- frames (Optional[int]): Max number of samples to emit.

	Output samples conform to SampleConfig.input_dtype.
	Supported input types: "i8", "i16", "i32"
	"""

	def __init__(self, config: ProcessingConfig):
		self.config = config
		self.rate = config.sample.rate
		self.kind = config.source.signal
		self.freq = config.source.freq
		self.amplitude = config.source.amplitude
		self.max_frames = config.source.frames
		self.cast = config.resolved_info["input"]["cast"]

		self._t = 0  # Internal sample index

	def pull(self) -> int:
		"""
		Returns next integer sample, or raises StopIteration if done.

		Returns:
			int: Raw PCM sample matching input_dtype.
		"""
		if self.done():
			raise StopIteration("Generator exhausted")

		# Currently: only sine wave is implemented
		phase = 2 * math.pi * self.freq * self._t / self.rate
		value = self.amplitude * math.sin(phase)

		self._t += 1
		return self.cast(value)

	def done(self) -> bool:
		"""
		Returns True if the generator is exhausted.

		Returns:
			bool: True if all samples have been emitted.
		"""
		return (
			self.max_frames is not None and
			self._t >= self.max_frames
		)

	def close(self):
		"""No-op. Present for compatibility."""
		pass
