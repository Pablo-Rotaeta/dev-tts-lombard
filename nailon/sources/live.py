# nailon/sources/live.py
"""
LiveSource — real-time, sample-by-sample capture from the default input device.

Backend
-------
Uses the optional `sounddevice` package (PortAudio). Opens a RawInputStream so
the audio callback receives raw bytes (no NumPy dependency).

Contract
--------
- Strict one-sample `pull()`: returns exactly one integer PCM sample.
- `done()` is False until `close()` is called; after close and queue drain,
  `pull()` raises StopIteration.
- Mono only; the stream is opened with channels=1.
- Sample rate must match `SampleConfig.rate` exactly; otherwise construction fails.
- Input dtype must be one of {"i8","i16","i32"}; float capture is out of scope here.

Design notes
------------
The callback runs on a PortAudio thread and pushes decoded integers into a small
deque. We cap the queue length and (once per session) emit a WARNING Feedback if
we detect overrun. There is no lookahead beyond what the driver+callback require.
"""

from __future__ import annotations

import struct
import threading
from collections import deque
from typing import Optional

try:
	import sounddevice as sd  # optional dependency
except Exception as _sd_e:  # pragma: no cover
	_sd_import_error = _sd_e
	sd = None  # type: ignore

from nailon.sources.interface import SampleSource
from nailon.configs import ProcessingConfig, ConfigError, Feedback


class LiveSource(SampleSource):
	"""
	Real-time mono capture using PortAudio via `sounddevice.RawInputStream`.

	Construction validates device access, sample rate, channels=1, and dtype.
	On success, a background callback decodes frames to integers and enqueues them.
	"""

	def __init__(self, config: ProcessingConfig, *, events=None, device: Optional[int | str] = None):
		super().__init__(config, events=events)
		self.config = config

		# Validate optional dependency
		if sd is None:  # pragma: no cover
			raise ImportError(
				"LiveSource requires the optional 'sounddevice' package (PortAudio)."
			) from _sd_import_error

		# ── Resolve capture parameters from config via the shared resolver ───
		rate = int(config.sample.rate)
		if rate <= 0:
			raise ConfigError.out_of_range(component="LiveSource", field="rate", value=rate, min=1)

		dty = config.sample.input_dtype

		# PortAudio dtype string, e.g., "int16"
		try:
			sd_dtype = config.resolve(dty, backend="sounddevice", key="dtype")
		except Exception:
			raise ConfigError.unsupported_value(
				component="LiveSource", field="input_dtype", value=dty, allowed=["i8", "i16", "i32"]
			)

		# Struct format for unpacking 1 mono sample (from "array" backend typecode)
		typecode = config.resolve(dty, backend="array", key="typecode")  # 'b'|'h'|'i'
		self._struct = struct.Struct("<" + typecode)
		self._unpack = self._struct.unpack_from
		self._sample_width = self._struct.size

		# Internal buffers
		self._q: deque[int] = deque()
		self._q_lock = threading.Lock()
		self._q_cv = threading.Condition(self._q_lock)
		self._q_max = max(rate // 2, 1024)  # cap ~0.5s or at least 1024 samples
		self._overrun_warned = False

		# ── Open RawInputStream: channels=1, exact samplerate, bytes callback ─
		self._stream = None
		try:
			self._stream = sd.RawInputStream(
                samplerate=rate,
                channels=1,
                dtype=sd_dtype,
                blocksize=256,
                device=device,
                callback=self._on_audio,
            )
			self._stream.start()
		except Exception as e:
			raise ConfigError(
				code="CONFIG/DEVICE_OPEN_FAILED",
				message="Failed to open live input stream",
				component="LiveSource",
				field="device",
				value=str(device) if device is not None else "default",
				context={"rate": rate, "dtype": sd_dtype, "channels": 1, "error": str(e)},
			) from e

		# Startup INFO
		self._emit(Feedback(
			level="INFO",
			code="SOURCE/LIVE/START",
			message="live capture started",
			component="LiveSource",
			context={"rate": rate, "dtype": dty, "device": device if device is not None else "default"},
		))

	def _on_audio(self, indata: bytes, frames: int, time, status) -> None:
		"""PortAudio callback: decode `frames` mono samples from `indata` bytes."""
		with self._q_cv:
			# Overrun/driver status notice (once)
			if status and not self._overrun_warned:
				self._emit(Feedback(
					level="WARNING",
					code="SOURCE/LIVE/OVERRUN",
					message=f"driver status: {str(status).strip()}",
					component="LiveSource",
				))
				self._overrun_warned = True

			# Append samples; drop oldest if queue cap exceeded
			offset = 0
			for _ in range(frames):
				val = self._unpack(indata, offset)[0]
				offset += self._sample_width
				if len(self._q) >= self._q_max:
					if not self._overrun_warned:
						self._emit(Feedback(
							level="WARNING",
							code="SOURCE/LIVE/QUEUE_OVERRUN",
							message="live queue overrun: dropping oldest samples",
							component="LiveSource",
							context={"q_max": self._q_max},
						))
						self._overrun_warned = True
					self._q.popleft()
				self._q.append(int(val))
			self._q_cv.notify_all()

	def pull(self) -> int:
		"""
		Return one captured sample (blocks briefly if none are ready).

		Returns:
			int: next integer PCM sample from the live device.

		Raises:
			StopIteration: after `close()` when the internal queue is drained.
		"""
		self._guard_open()

		with self._q_cv:
			while not self._q:
				# If closed while waiting, exit once queue drains
				if self._closed:
					raise StopIteration("LiveSource closed")
				self._q_cv.wait(timeout=0.1)
			return self._q.popleft()

	def done(self) -> bool:
		"""
		Live streams do not naturally finish; we report True only after close()
		and queue drain.
		"""
		with self._q_lock:
			return self._closed and not self._q

	def close(self) -> None:
		"""
		Stop the PortAudio stream and flush remaining samples (idempotent).
		"""
		if not self._closed:
			self._closed = True
			try:
                # Stop/close may raise if device disappeared; swallow to keep close idempotent.
				if self._stream is not None:
					self._stream.stop()
					self._stream.close()
			finally:
				with self._q_cv:
					self._q_cv.notify_all()
			self._emit(Feedback(
				level="NOTICE",
				code="SOURCE/LIVE/CLOSED",
				message="live capture stopped",
				component="LiveSource",
			))
