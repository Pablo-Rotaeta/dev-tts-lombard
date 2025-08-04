"""
SoundfileSource: Sample-by-sample input using the `soundfile` library.

This implementation matches the behaviour of WaveSource:
- Reads raw mono PCM data one sample at a time
- Output format matches SampleConfig.input_dtype (e.g. i16 → int)
- No casting or conversion is performed inside the source

This is a benchmarking implementation — not for low-latency use.
"""

import os
import soundfile as sf

from nailon.sources.interface import SampleSource
from nailon.configs import ProcessingConfig


class SoundfileSource(SampleSource):
	"""
	Sample-by-sample audio input via `soundfile`.

	Reads one mono PCM sample at a time from the given file,
	decoding directly into the format specified by SampleConfig.input_dtype.
	No rescaling or casting is applied.

	This mimics WaveSource and is intended for benchmarking alternative backends.
	"""

	def __init__(self, config: ProcessingConfig):
		self.config = config
		self.path = config.source.input_filename

		if not os.path.isfile(self.path):
			raise FileNotFoundError(f"Audio file not found: {self.path}")

		self._sf = sf.SoundFile(self.path)

		if self._sf.channels != 1:
			raise ValueError("SoundfileSource only supports mono audio")

		self._remaining = len(self._sf)

		# Resolve correct dtype for `soundfile`, e.g. "int16" for "i16"
		self._sf_dtype = config.resolve(
			dtype=config.sample.input_dtype,
			backend="soundfile",
			key="dtype"
		)

	def pull(self) -> int:
		"""
		Read the next PCM sample from file, as an int.

		Returns:
			int: One sample matching input_dtype (e.g., int16)
		"""
		if self.done():
			raise StopIteration("End of audio stream")

		sample = self._sf.read(1, dtype=self._sf_dtype)
		self._remaining -= 1
		return int(sample[0])

	def done(self) -> bool:
		return self._remaining <= 0

	def close(self):
		self._sf.close()
