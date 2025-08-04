"""
WaveSource: Sample-by-sample audio input from a WAV file.

Reads mono PCM `.wav` files using the Python standard library.

Supported formats:
- 8, 16, or 32-bit signed integer PCM
- Mono only

The file must match `SampleConfig.input_dtype` exactly:
no implicit casting, conversion, or channel reduction is applied.
"""

import os
import wave
import struct

from nailon.sources.interface import SampleSource
from nailon.configs.config import ProcessingConfig


class WaveSource(SampleSource):
	"""
	Stream-based sample reader for standard mono PCM WAV files.

	This class uses Python's built-in `wave` module to load and emit
	raw PCM samples one by one. The input file must conform to:
	- Mono channel layout
	- Integer PCM format (8, 16, or 32-bit)
	- Matching the declared `input_dtype` in ProcessingConfig.sample

	No resampling, scaling, or format inference is performed.
	"""

	def __init__(self, config: ProcessingConfig):
		self.config = config
		self.path = config.source.input_filename

		# ── Validate file path ────────────────────────────────────────────────
		if not os.path.isfile(self.path):
			raise FileNotFoundError(f"WAV file not found: '{self.path}'")

		# ── Open WAV file ─────────────────────────────────────────────────────
		self._wave = wave.open(self.path, "rb")

		if self._wave.getnchannels() != 1:
			raise ValueError("WaveSource requires mono WAV files (1 channel only)")

		# ── Resolve backend-specific struct code ──────────────────────────────
		dtype = config.sample.input_dtype
		backend = config.buffer.backend
		buffer_code = config.resolve(dtype, backend, "typecode")

		if buffer_code not in ("b", "h", "i"):
			raise ValueError(
				f"Unsupported input_dtype for WAV input: '{buffer_code}'. "
				"Only i8, i16, and i32 are supported."
			)

		self._struct_fmt = f"<{buffer_code}"  # Little-endian PCM

		# ── Validate byte width consistency ───────────────────────────────────
		expected_bytes = struct.calcsize(self._struct_fmt)
		actual_bytes = self._wave.getsampwidth()

		if expected_bytes != actual_bytes:
			raise ValueError(
				f"Mismatch between input_dtype '{dtype}' "
				f"({expected_bytes * 8}-bit) and WAV file sample width "
				f"({actual_bytes * 8}-bit)."
			)

		self._frames_remaining = self._wave.getnframes()

	# ─────────────────────────────────────────────────────────────────────────

	def pull(self) -> int:
		"""
		Return the next sample from the WAV file.

		Returns:
		    int: The next integer PCM sample.

		Raises:
		    StopIteration: If the end of file has been reached.
		"""
		if self.done():
			raise StopIteration("End of WAV file")

		raw = self._wave.readframes(1)
		self._frames_remaining -= 1
		return struct.unpack(self._struct_fmt, raw)[0]

	def done(self) -> bool:
		"""
		Check if all samples have been read.

		Returns:
		    bool: True if no more samples remain.
		"""
		return self._frames_remaining <= 0

	def close(self):
		"""
		Close the underlying WAV file handle.
		"""
		self._wave.close()
