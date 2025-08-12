"""
WaveSource: Sample-by-sample audio input from a WAV file.

Reads mono PCM `.wav` files using the Python standard library.

Supported formats:
- 8, 16, or 32-bit integer PCM
- Mono only

The file must match `SampleConfig.input_dtype` **bit width** exactly:
no implicit resampling or channel reduction is applied.

Unsigned 8-bit note:
	WAV files encode 8-bit PCM as **unsigned** bytes (0..255), while Nailon’s
	`i8` is signed (-128..127). Handling is controlled by a policy on the
	source config:
		- wave_u8_policy="reject" (default) → refuse 8-bit WAV
		- "shift" → bias-shift to signed (x := x - 128)  → shift and emit a WARNING Feedback at startup
"""

import os
import wave
import struct

from nailon.sources.interface import SampleSource
from nailon.configs import ProcessingConfig, ConfigError, Feedback


class WaveSource(SampleSource):
	"""
	Stream-based sample reader for standard mono PCM WAV files.

	This class uses Python's built-in `wave` module to load and emit
	raw PCM samples one by one. The input file must conform to:
	- Mono channel layout
	- Integer PCM format (8, 16, or 32-bit)
	- Matching the declared `input_dtype` *bit width* in ProcessingConfig.sample

	No resampling, scaling, or format inference is performed.
	"""

	def __init__(self, config: ProcessingConfig, *, events=None):
		# Base wiring (idempotent close semantics, optional event sink)
		super().__init__(config, events=events)
		self.config = config
		self.path = config.source.input_filename

		# ── Validate file path ────────────────────────────────────────────────
		if not os.path.isfile(self.path):
			raise ConfigError(
				code="CONFIG/FILE_NOT_FOUND",
				message=f"WAV file not found: {self.path!r}",
				component="WaveSource",
				field="input_filename",
				value=self.path,
			)

		# ── Open WAV file ─────────────────────────────────────────────────────
		try:
			self._wave = wave.open(self.path, "rb")
		except Exception as e:
			raise ConfigError(
				code="CONFIG/FILE_NOT_FOUND",
				message=f"Failed to open WAV file: {self.path!r}",
				component="WaveSource",
				field="input_filename",
				value=self.path,
				context={"error": str(e)},
			) from e

		# ── Basic header checks ───────────────────────────────────────────────
		ch = self._wave.getnchannels()
		if ch != 1:
			raise ConfigError.unsupported_value(
                component="WaveSource", field="channels", value=ch, allowed=[1]
            )

		file_rate = self._wave.getframerate()
		cfg_rate = config.sample.rate
		if file_rate != cfg_rate:
			raise ConfigError(
				code="CONFIG/SAMPLERATE_MISMATCH",
				message="File sample rate does not match configured rate",
				component="WaveSource",
				field="rate",
				value=file_rate,
				context={"expected": cfg_rate, "file": self.path},
			)

		# ── Resolve struct code from dtype/backend ────────────────────────────
		dtype = config.sample.input_dtype
		backend = config.buffer.backend
		buffer_code = config.resolve(dtype, backend, "typecode")  # 'b' | 'h' | 'i'
		size_by_code = {"b": 1, "h": 2, "i": 4}
		if buffer_code not in size_by_code:
			raise ConfigError.unsupported_value(
				component="WaveSource",
				field="input_dtype",
				value=dtype,
				allowed=["i8", "i16", "i32"],
			)

		# ── Validate byte width and set unpacking format ──────────────────────
		sampwidth = self._wave.getsampwidth()  # bytes per sample in file
		expected_bytes = size_by_code[buffer_code]

		# 24-bit (3 bytes) is not supported by the stdlib struct path.
		if sampwidth not in (1, 2, 4):
			raise ConfigError.unsupported_value(
				component="WaveSource",
				field="sampwidth_bytes",
				value=sampwidth,
				allowed=[1, 2, 4],
			)

		# Ensure Nailon dtype bit width matches file bit width.
		if expected_bytes != sampwidth:
			raise ConfigError(
				code="CONFIG/CONFLICT",
				message="input_dtype bit width does not match WAV file sample width",
				component="WaveSource",
				field="input_dtype",
				value=dtype,
				context={"expected_bytes": expected_bytes, "wav_bytes": sampwidth},
			)

		# 8-bit WAV is *unsigned*. Apply policy to decide behaviour.
		self._u8_shift = False
		if sampwidth == 1:
			policy = getattr(config.source, "wave_u8_policy", "reject")
			if policy == "reject":
				raise ConfigError(
					code="CONFIG/U8_REJECT",
					message="8-bit WAV is unsigned; set SourceConfig.wave_u8_policy to 'shift' to accept this file.",
					component="WaveSource",
					field="wave_u8_policy",
					value=policy,
					context={"file": path, "sampwidth_bits": 8, "suggested": ["shift"]},
				)
			elif policy == "shift":
				self._u8_shift = True
				self._emit(Feedback(
					level="WARNING",
					code="CONFIG/U8_SHIFT",
					message="8-bit WAV is unsigned; applying bias shift to signed i8",
					component="WaveSource",
					context={"file": self.path, "policy": "shift"},
				))
			else:
				raise ConfigError.unsupported_value(
					component="SourceConfig",
					field="wave_u8_policy",
					value=policy,
					allowed=["reject", "shift"],
				)

		# Choose struct format for unpacking one frame
		if sampwidth == 1:
			# Read unsigned byte, convert later if shifting
			self._struct_fmt = "<B"
		elif sampwidth == 2:
			self._struct_fmt = "<h"
		else:  # 4 bytes
			self._struct_fmt = "<i"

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
		self._guard_open()
		if self.done():
			raise StopIteration("End of WAV file")

		raw = self._wave.readframes(1)
		if not raw:
			self._frames_remaining = 0
			raise StopIteration("End of WAV file")

		self._frames_remaining -= 1
		val = struct.unpack(self._struct_fmt, raw)[0]

		# Apply bias shift for unsigned 8-bit if configured
		if self._struct_fmt == "<B" and self._u8_shift:
			val = int(val) - 128

		return int(val)

	def done(self) -> bool:
		"""
		Check if all samples have been read.

		Returns:
		    bool: True if no more samples remain or the source is closed.
		"""
		return self._closed or (self._frames_remaining <= 0)

	def close(self) -> None:
		"""
		Close the underlying WAV file handle (idempotent).
		"""
		if not self._closed:
			self._closed = True
			try:
				self._wave.close()
			except Exception:
				# Be conservative: never raise from close in the hot path.
				pass
			self._frames_remaining = 0
