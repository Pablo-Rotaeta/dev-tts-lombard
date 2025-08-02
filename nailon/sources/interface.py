"""
Interface: SampleSource

Defines the abstract interface that all Nailon audio input sources must implement.

This contract ensures that:
- All sources provide pull-based, sample-by-sample access
- Sources are interchangeable and stateless between calls
- Input data is emitted in raw, integer PCM form (no implicit scaling)
"""

from abc import ABC, abstractmethod


class SampleSource(ABC):
    """
    Abstract base class for all audio sample sources in Nailon.

    All sources must expose a minimal pull-based interface, returning one
    raw PCM sample per call, and signalling completion explicitly.

    Design rationale:
    - Pull-only API enforces real-time, demand-driven processing
    - Abstract base class ensures interface compliance across sources
    - Integer output guarantees reproducibility and format traceability

    Notes:
    - Output must match the declared `input_dtype` in SourceConfig
    - Sources may read from files, generate signals, or stream from live input
    - No internal state sharing is permitted between sources
    """

    @abstractmethod
    def pull(self) -> int:
        """
        Retrieve the next raw PCM sample.

        Returns:
            int: A single sample value (e.g., i16/i32), consistent with input_dtype.

        Raises:
            StopIteration: May optionally be used instead of `done()` if the stream ends.
        """
        pass

    @abstractmethod
    def done(self) -> bool:
        """
        Check whether the source has completed.

        Returns:
            bool: True if no further samples will be produced.
        """
        pass
