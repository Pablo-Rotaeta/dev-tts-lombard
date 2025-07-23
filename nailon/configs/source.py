from dataclasses import dataclass
from typing import Optional

@dataclass
class SourceConfig:
	"""
	Configuration for audio input source.

	Attributes:
		type (str): Source type. One of: "wave", "soundfile", "generated", or "live".
		input_filename (str): Path to file, if applicable.
		signal (str): Type of synthetic signal to generate (e.g., "sine", "noise").
		freq (float): Frequency in Hz (for "sine", etc).
		amplitude (int): Peak amplitude of the generated signal.
		frames (Optional[int]): Max number of frames to generate. None = infinite stream.
	"""
	type: str = "wave"
	input_filename: str = "test_signal.wav"
	signal: str = "sine"
	freq: float = 440.0
	amplitude: int = 12000
	frames: Optional[int] = None
