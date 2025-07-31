# nailon/configs/sample.py

"""
SampleConfig — defines sample-level audio format settings for Nailon.

This config governs how raw samples are interpreted and how processed
data should be formatted during export or visualisation.

See `ProcessingConfig` for how this is used in practice.
"""

from dataclasses import dataclass

@dataclass
class SampleConfig:
	"""
	Specifies sample format and rate for Nailon pipelines.

	All Nailon audio is treated as uncompressed, signed PCM.

	Fields:
	    rate (int): Sampling rate in Hz (e.g., 16000).
	                This value is used throughout the pipeline for
	                time-normalised processing (e.g., frame sizing).

	    input_dtype (str): Format of *incoming* samples.
	        Must be one of:
	            - "i8"   : 8-bit signed PCM
	            - "i16"  : 16-bit signed PCM (default)
	            - "i32"  : 32-bit signed PCM
	            - "f32"  : 32-bit float (must be normalised if used)
	        These formats must match what the input source provides.
	        Unsupported formats should be converted externally.

	    output_dtype (str): Format used when *exporting* processed samples.
	        Must be one of:
	            - "i16"  : export as 16-bit PCM
	            - "i32"  : export as 32-bit PCM
	            - "f32"  : export as float32 (e.g., for plots)
	            - "f64"  : export as float64 (default)
	        This affects visualisation, logging, and file writing.
	"""
	rate: int = 16000
	input_dtype: str = "i16"
	output_dtype: str = "f64"
