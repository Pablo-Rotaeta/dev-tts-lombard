"""
WaveSource: Sample-by-sample audio input from a WAV file.

Reads mono PCM `.wav` files using the Python stdlib.
Only 8/16/32-bit integer PCM is supported, and the file must match
SampleConfig.input_dtype exactly.
"""

import os
import wave
import struct
from nailon.sources.interface import SampleSource
from nailon.configs.config import ProcessingConfig


class WaveSource(SampleSource):
	"""
	Pull-based source that streams samples from a PCM WAV file.

	The file must be mono and match SampleConfig.input_dtype exactly.
	"""

	def __init__(self, config: ProcessingConfig):
		self.config = config
		self.path = config.source.input_filename

		if not os.path.isfile(self.path):
			raise FileNotFoundError(f"WAV file not found: {self.path}")

		self._wave = wave.open(self.path, "rb")

		if self._wave.getnchannels() != 1:
			raise ValueError("WaveSource only supports mono WAV files")

		# Resolve struct format from config
		buffer_code = config.resolved_info["input"]["buffer"]  # 'b', 'h', or 'i'
		if buffer_code not in ("b", "h", "i"):
			raise ValueError(
				f"Unsupported input dtype for WAV: '{buffer_code}' "
				"(only i8/i16/i32 PCM are accepted)"
			)

		self._struct_fmt = f"<{buffer_code}"

		expected_bytes = struct.calcsize(self._struct_fmt)
		actual_bytes = self._wave.getsampwidth()
		if actual_bytes != expected_bytes:
			raise ValueError(
				f"WAV bit depth {actual_bytes*8} does not match input_dtype "
				f"'{config.sample.input_dtype}' ({expected_bytes*8}-bit expected)"
			)

		self._frames_remaining = self._wave.getnframes()

	def pull(self) -> int:
		"""
		Read and return the next PCM sample as an int.

		Raises:
			StopIteration: when no more frames remain
		"""
		if self.done():
			raise StopIteration("End of WAV file")

		raw = self._wave.readframes(1)
		self._frames_remaining -= 1
		return struct.unpack(self._struct_fmt, raw)[0]

	def done(self) -> bool:
		return self._frames_remaining <= 0

	def close(self):
		self._wave.close()
