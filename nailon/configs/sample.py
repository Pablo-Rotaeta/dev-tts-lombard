from dataclasses import dataclass

@dataclass
class SampleConfig:
	"""
	Describes the format of incoming audio samples.

	Attributes:
		rate (int): Sampling rate in Hz, e.g. 16000.
		input_dtype (str): Format of incoming samples.
		                   Must be one of: "i8", "i16", "i32", or "f32".
		output_dtype (str): Format used when exporting or visualising
		                    processed data (e.g. for plots or WAV output).
	"""
	rate: int = 16000
	input_dtype: str = "i16"
	output_dtype: str = "f64"
