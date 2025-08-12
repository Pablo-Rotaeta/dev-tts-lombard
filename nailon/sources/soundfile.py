"""
SoundfileSource: Sample-by-sample input using the `soundfile` library.

This implementation matches the behaviour of WaveSource:
- Reads raw mono PCM data one sample at a time
- Output format matches SampleConfig.input_dtype (e.g. i16 → int)
- No internal lookahead or caching (strict single-sample reads)

This is a benchmarking implementation — not for low-latency use.
"""

import os
import soundfile as sf

from nailon.sources.interface import SampleSource
from nailon.configs import ProcessingConfig, ConfigError


class SoundfileSource(SampleSource):
	"""
	Sample-by-sample audio input via `soundfile`.

	Reads one mono PCM sample at a time from the given file,
	decoding directly into the format specified by SampleConfig.input_dtype.

	This mimics WaveSource and is intended for benchmarking alternative backends.
	Strictly no read-ahead: exactly one frame is read per `pull()`.
	"""

	def __init__(self, config: ProcessingConfig, *, events=None):
		# Base wiring (idempotent close semantics)
		super().__init__(config, events=events)
		self.config = config
		self.path = config.source.input_filename

		# ── Validate file path ───────────────────────────────────────────────
		if not os.path.isfile(self.path):
			raise ConfigError(
				code="CONFIG/FILE_NOT_FOUND",
				message=f"Audio file not found: {self.path!r}",
				component="SoundfileSource",
				field="input_filename",
				value=self.path,
			)

		# ── Open with soundfile ──────────────────────────────────────────────
		try:
			self._sf = sf.SoundFile(self.path)
		except Exception as e:
			raise ConfigError(
				code="CONFIG/FILE_NOT_FOUND",
				message=f"Failed to open audio file: {self.path!r}",
				component="SoundfileSource",
				field="input_filename",
				value=self.path,
				context={"error": str(e)},
			) from e

		# ── Header checks (mono, samplerate match) ───────────────────────────
		if self._sf.channels != 1:
			raise ConfigError.unsupported_value(
				component="SoundfileSource",
				field="channels",
				value=self._sf.channels,
				allowed=[1],
			)

		file_rate = int(self._sf.samplerate)
		cfg_rate = int(config.sample.rate)
		if file_rate != cfg_rate:
			raise ConfigError(
				code="CONFIG/SAMPLERATE_MISMATCH",
				message="File sample rate does not match configured rate",
				component="SoundfileSource",
				field="rate",
				value=file_rate,
				context={"expected": cfg_rate, "file": self.path},
			)

		# Frames remaining (sample-accurate)
		self._remaining = len(self._sf)

		# Resolve correct dtype label for soundfile backend (e.g., "int16" for "i16")
		self._sf_dtype = config.resolve(
			dtype=config.sample.input_dtype,
			backend="soundfile",
			key="dtype",
		)

	def pull(self) -> int:
		"""
		Read the next PCM sample from file, as an int.

		Returns:
			int: One sample matching input_dtype (e.g., int16).

		Raises:
			StopIteration: When the end of stream has been reached.
		"""
		self._guard_open()
		if self.done():
			raise StopIteration("End of audio stream")

		# Strict single-sample read; no caching.
		frame = self._sf.read(1, dtype=self._sf_dtype, always_2d=False)
		if frame is None or (hasattr(frame, "__len__") and len(frame) == 0):
			self._remaining = 0
			raise StopIteration("End of audio stream")

		self._remaining -= 1

		# soundfile returns numpy scalar or array; cast to plain int
		return int(frame[0] if hasattr(frame, "__getitem__") else frame)

	def done(self) -> bool:
		return self._closed or (self._remaining <= 0)

	def close(self) -> None:
		"""Close the underlying soundfile handle (idempotent)."""
		if not self._closed:
			self._closed = True
			try:
				self._sf.close()
			except Exception:
				# Never raise from close; runner handles lifecycle.
				pass
			self._remaining = 0
