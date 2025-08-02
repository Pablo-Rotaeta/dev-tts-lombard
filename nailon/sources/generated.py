import math
from typing import Optional
from nailon.sources.interface import SampleSource
from nailon.configs.config import ProcessingConfig


class GeneratedSource(SampleSource):
    """
    Pull-based synthetic waveform generator.

    Emits integer-valued audio samples one-by-one, simulating
    real-time sample acquisition (e.g. from a microphone or ADC).

    The signal shape is determined by the `signal` field in SourceConfig.
    Currently, only sine wave generation is supported.

    Output samples are cast to match `SampleConfig.input_dtype`
    (typically "i16", but also supports "i8", "i32").

    Config fields used (from ProcessingConfig):
        - sample.rate (int): Sample rate in Hz (e.g. 16000).
        - source.signal (str): Signal type, e.g. "sine".
        - source.freq (float): Frequency of the waveform in Hz.
        - source.amplitude (int): Max amplitude of the output.
        - source.max_samples (Optional[int]): Optional stream limit.
    """

    def __init__(self, config: ProcessingConfig):
        self.config = config

        # Read static config values
        self.rate = config.sample.rate
        self.kind = config.source.signal
        self.freq = config.source.freq
        self.amplitude = config.source.amplitude
        self.max_samples = config.source.max_samples

        # Validate supported waveform type
        if self.kind != "sine":
            raise NotImplementedError(f"Unsupported signal type: '{self.kind}'")

        # Resolve cast function from sample dtype (e.g., int for i16)
        self.cast = config.resolved_info["input"]["cast"]

        # Precompute phase increment per sample
        # This avoids repeated multiplications and division in the inner loop
        self._phase_step = 2 * math.pi * self.freq / self.rate

        # Internal sample index counter (not time)
        self._sample_index = 0

    def pull(self) -> int:
        """
        Generate and return the next integer-valued sample.

        Returns:
            int: Single PCM sample matching input_dtype.

        Raises:
            StopIteration: If max_samples was set and has been reached.
        """
        if self.done():
            raise StopIteration("Generator exhausted")

        # Compute phase angle for current sample index
        phase = self._phase_step * self._sample_index

        # Sine wave at this phase, scaled by amplitude
        value = self.amplitude * math.sin(phase)

        # Advance to next sample
        self._sample_index += 1

        # Convert to configured dtype and return
        return self.cast(value)

    def done(self) -> bool:
        """
        Check whether the generator has emitted all requested samples.

        Returns:
            bool: True if generation is complete.
        """
        return (
            self.max_samples is not None and
            self._sample_index >= self.max_samples
        )

    def close(self):
        """
        Cleanup hook (no-op for generated sources).

        Present for compatibility with other SampleSource implementations.
        """
        pass
