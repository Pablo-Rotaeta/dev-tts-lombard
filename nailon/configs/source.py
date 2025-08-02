from dataclasses import dataclass
from typing import Optional

@dataclass
class SourceConfig:
    """
    Configuration for audio input source components.

    This defines the source type and any required parameters for operation.
    Depending on the selected type, some fields may be unused.

    Attributes:
        type (str): Type of source to use. One of:
                    - "wave": Read from 16-bit WAV file
                    - "soundfile": Generic PCM reader via soundfile
                    - "generated": Synthetic test signal (sine, noise)
                    - "live": Live input from default audio device

        input_filename (str): Path to input file (used for 'wave' and 'soundfile').
        signal (str): Type of synthetic signal if type == "generated".
                      One of: "sine", "noise"
        freq (float): Frequency in Hz for generated signals (e.g., 440.0).
        amplitude (int): Peak amplitude for generated signal.
        max_samples (Optional[int]): Number of samples to emit. None = infinite stream.
    """
    type: str = "wave"
    input_filename: str = "test_signal.wav"
    signal: str = "sine"
    freq: float = 440.0
    amplitude: int = 12000
    max_samples: Optional[int] = None
