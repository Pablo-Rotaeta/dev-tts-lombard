"""
SoundfileSource: Sample-by-sample input using libsndfile.

Implements the SampleSource interface using the `soundfile` module,
which wraps libsndfile and supports a wide variety of formats
(FLAC, Ogg, WAV, etc).

Note:
    This source exists mainly for compatibility and benchmarking.
    It is **not** suitable for low-latency, high-performance use —
    `soundfile.read(1)` is expensive in tight sample-by-sample loops.
"""

import os
import soundfile as sf
from nailon.sources.interface import SampleSource
from nailon.configs.config import ProcessingConfig


class SoundfileSource(SampleSource):
	"""
	Sample-by-sample audio source via `soundfile` (libsndfile backend).

	Supports many input formats (WAV, FLAC, Ogg, etc.) but only mono channels.

	Intended for:
	- Benchmarking different decode paths
	- Prototyping with less common formats
	- Offline processing

	Not intended for:
	- Real-time or latency-critical processing

	The input file must match SampleConfig.input_dtype exactly.
	"""

	def __init__(self, config: ProcessingConfig):
		try:
			import soundfile as sf
		except ImportError as e:
			raise ImportError(
				"SoundfileSource requires the 'soundfile' package. "
				"Install it with: pip install soundfile"
			) from e

		self.config = config
		self.path = config.source.input_filename
		self.expected_dtype = config.sample.input_dtype

		# ── Verify file exists ──────────────────────────────────────────────
		if not os.path.isfile(self.path):
			raise FileNotFoundError(f"Audio file not found: {self.path}")

		# ── Open stream using soundfile ─────────────────────────────────────
		self._sf = sf.SoundFile(self.path)

		# ── Reject stereo or multichannel input ─────────────────────────────
		if self._sf.channels != 1:
			raise ValueError("SoundfileSource only supports mono audio")

		# ── Enforce exact sample format match ───────────────────────────────
		# No implicit conversion — config input_dtype must match file subtype
		file_subtype = str(self._sf.subtype).lower()

		subtype_map = {
			"i8":  "pcm_s8",
			"i16": "pcm_16",
			"i32": "pcm_32",
			"f32": "float",
		}

		expected_subtype = subtype_map.get(self.expected_dtype)
		if expected_subtype != file_subtype:
			raise ValueError(
				f"File format mismatch: Expected '{expected_subtype}' "
				f"for dtype '{self.expected_dtype}', but got '{file_subtype}'"
			)

		self._remaining = len(self._sf)

	def pull(self) -> int:
		"""
		Returns the next sample from file, or raises StopIteration when done.

		Returns:
			int or float: One sample (matching input_dtype)
		"""
		if self.done():
			raise StopIteration("End of audio stream")

		sample = self._sf.read(1, dtype=self.expected_dtype)[0]
		self._remaining -= 1
		return sample

	def done(self) -> bool:
		"""
		Returns True when all samples have been read.

		Returns:
			bool: Whether stream is exhausted
		"""
		return self._remaining <= 0

	def close(self):
		"""Closes the file stream."""
		self._sf.close()
