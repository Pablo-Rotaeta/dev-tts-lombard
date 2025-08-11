# nailon/configs/sample.py
"""
SampleConfig — nominal sample rate and I/O dtype labels for Nailon pipelines.

Why keep audio-centric documentation?
	Most deployments are audio; clear expectations (PCM, normalisation, Hz) help
	prevent subtle bugs. None of this prevents other regularly-sampled signals
	from using the same config; the semantics remain generic (ticks per unit),
	but we document audio conventions because they’re the dominant case.

Design goals:
	- Keyword-only construction for clarity in TOML→object builds.
	- One-time validation at construction; zero checks in the hot loop.
	- No heavy imports here; dtype mapping is delegated to the resolver.
"""

from dataclasses import dataclass

# Accepted user-facing dtype labels for inputs/outputs.
# Separated to reflect the current audio-first policy.
_ALLOWED_INPUT_DTYPES  = {"i8", "i16", "i32", "f32"}
_ALLOWED_OUTPUT_DTYPES = {"i16", "i32", "f32", "f64"}


@dataclass(kw_only=True, slots=True)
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

	def __post_init__(self) -> None:
		# Build-time validation only (hot loop stays free of checks).

		# Rate must be a positive integer (audio: Hz). Non-audio uses may still
		# treat this as "ticks per unit", but the constraint remains the same.
		if not isinstance(self.rate, int) or self.rate <= 0:
			raise ValueError(f"SampleConfig.rate must be a positive int, got {self.rate!r}")

		# Input dtype: restrict to the documented audio-first set.
		if self.input_dtype not in _ALLOWED_INPUT_DTYPES:
			raise ValueError(
				f"SampleConfig.input_dtype unsupported: {self.input_dtype!r} "
				f"(allowed: {sorted(_ALLOWED_INPUT_DTYPES)})"
			)

		# Output dtype: allow 64-bit float for analysis/plots, as documented.
		if self.output_dtype not in _ALLOWED_OUTPUT_DTYPES:
			raise ValueError(
				f"SampleConfig.output_dtype unsupported: {self.output_dtype!r} "
				f"(allowed: {sorted(_ALLOWED_OUTPUT_DTYPES)})"
			)
