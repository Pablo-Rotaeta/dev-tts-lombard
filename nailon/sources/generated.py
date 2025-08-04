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
	"""

	def __init__(self, config: ProcessingConfig):
		self.config = config

		# ── Read relevant static config fields ───────────────────────────────
		self.rate        = config.sample.rate
		self.kind        = config.source.signal
		self.freq        = config.source.freq
		self.amplitude   = config.source.amplitude
		self.max_samples = config.source.max_samples

		if self.kind != "sine":
			raise NotImplementedError(f"Unsupported signal type: '{self.kind}'")

		# ── Resolve typecast function based on dtype/backend ────────────────
		self.cast = config.resolve(config.sample.input_dtype, config.buffer.backend, "cast")

		# ── Precompute per-sample phase increment ───────────────────────────
		self._phase_step = 2 * math.pi * self.freq / self.rate
		self._sample_index = 0

	def pull(self) -> int:
		"""
		Generate and return the next PCM sample.

		Returns:
			int: One sample (e.g. i16/i32) matching input dtype.

		Raises:
			StopIteration: If max_samples was specified and exhausted.
		"""
		if self.done():
			raise StopIteration("Generator exhausted")

		phase = self._phase_step * self._sample_index
		value = self.amplitude * math.sin(phase)
		self._sample_index += 1
		return self.cast(value)

	def done(self) -> bool:
		"""
		Returns:
			bool: True if generation is complete.
		"""
		return (
			self.max_samples is not None and
			self._sample_index >= self.max_samples
		)

	def close(self):
		"""
		No-op cleanup method (for interface compatibility).
		"""
		pass
