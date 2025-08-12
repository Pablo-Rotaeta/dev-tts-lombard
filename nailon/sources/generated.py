import math
from typing import Optional

from nailon.sources.interface import SampleSource
from nailon.configs import ProcessingConfig


class GeneratedSource(SampleSource):
	"""
	Pull-based synthetic waveform generator for Nailon.

	Emits integer-valued audio samples one by one, simulating real-time
	sample acquisition (e.g. from a microphone or ADC).

	Currently supports sine wave generation only.

	Output samples are cast using the input dtype specified in
	the sample config (`sample.input_dtype`). The cast function
	is resolved via `config.resolve(dtype, backend, "cast")`.

	Config fields used:
	  - sample.rate: Sample rate in Hz (e.g. 16000)
	  - sample.input_dtype: Logical input type (e.g. "i16")
	  - buffer.backend: Backend name (e.g. "array", "numpy")
	  - source.signal: Signal type (only "sine" supported)
	  - source.freq: Frequency of waveform in Hz
	  - source.amplitude: Peak amplitude of output
	  - source.max_samples: Optional sample limit

	Implementation notes:
		- Uses a second-order recursive oscillator for sine:
			  y[n] = 2*cos(ω)*y[n-1] − y[n-2]
		  Seeded with y[0]=0 and y[1]=sin(ω). This avoids per-sample sin()
		  calls and keeps the hot loop fast in pure Python.
		- Performs occasional re-normalisation of the oscillator state to
		  limit floating-point drift (cheap and branch-predictable).
		- Implements close() semantics: after close(), done() is True and
		  pull() raises an InvariantError via the base class guard.
	"""

	def __init__(self, config: ProcessingConfig, *, events=None):
		# Wire base class (sets _closed flag and optional event sink).
		super().__init__(config, events=events)
		self.config = config

		# ── Read relevant static config fields ───────────────────────────────
		self.rate        = config.sample.rate
		self.kind        = config.source.signal
		self.freq        = config.source.freq
		self.amplitude   = config.source.amplitude
		self.max_samples = config.source.max_samples

		# Only 'sine' is implemented right now; keep constructor failures as ConfigError.
		if self.kind != "sine":
			raise ConfigError.unsupported_value(
				component="GeneratedSource",
				field="signal",
				value=kind,
				allowed=["sine"],
			)

		# ── Resolve typecast function based on dtype/backend ────────────────
		self.cast = config.resolve(config.sample.input_dtype, config.buffer.backend, "cast")

		# ── Precompute oscillator constants (recursive sine) ────────────────
		omega = 2.0 * math.pi * self.freq / self.rate  # SampleConfig enforces rate > 0
		self._osc_c = 2.0 * math.cos(omega)            # recurrence coefficient
		self._y_nm2 = 0.0                               # y[-2] (initially y[0-2]; see seed below)
		self._y_nm1 = math.sin(omega)                   # y[-1] = sin(ω); yields y[1] on first recursion
		self._renorm_every = max(2048, min(32768, self.rate))  # cheap heuristic

		self._sample_index = 0
		self._done = False

	def pull(self) -> int:
		"""
		Generate and return the next PCM sample.

		Returns:
			int: One sample (e.g. i16/i32) matching input dtype.

		Raises:
			StopIteration: If max_samples was specified and exhausted.
		"""
		self._guard_open()
		if self.done():
			raise StopIteration("Generator exhausted")

		# ── Recursive oscillator emits y[n] without calling sin() ───────────
		if self._sample_index == 0:
			y = 0.0
		elif self._sample_index == 1:
			y = self._y_nm1
		else:
			y = self._osc_c * self._y_nm1 - self._y_nm2
			self._y_nm2, self._y_nm1 = self._y_nm1, y

			# Periodic re-normalisation to limit numeric drift.
			if (self._sample_index % self._renorm_every) == 0:
				r = math.hypot(self._y_nm1, self._y_nm2)
				if r > 0.0:
					self._y_nm1 /= r
					self._y_nm2 /= r

		value = self.amplitude * y
		self._sample_index += 1

		# End condition: optional finite length
		if self.max_samples is not None and self._sample_index >= self.max_samples:
			self._done = True

		# Cast to input dtype integer using the configured backend's semantics
		return self.cast(value)

	def done(self) -> bool:
		"""
		Returns:
			bool: True if generation is complete (or the source is closed).
		"""
		return self._closed or (self.max_samples is not None and self._sample_index >= (self.max_samples or 0)) or self._done

	def close(self) -> None:
		"""
		Idempotent cleanup method.

		After close():
			- done() returns True
			- pull() is a misuse and will raise via _guard_open()
		"""
		if not self._closed:
			self._closed = True
			self._done = True
