"""
Defines ProcessingConfig, the aggregated configuration object for Nailon.

This class combines subconfigs for sample format, source, buffer, and features,
and resolves dtype/cast info used across the processing pipeline.

To access configuration components, use:
    from nailon.configs import ProcessingConfig
"""

from .sample   import SampleConfig
from .source   import SourceConfig
from .buffer   import BufferConfig
from .feature  import FeatureConfig

# ─────────────────────────────────────────────────────────────────────────────
# Unified subtype definition (independent of backend)
#
# This maps each supported logical dtype to its corresponding
# file format encoding subtype (e.g., for use with soundfile).
# These are backend-independent and used wherever external I/O
# or file writing is performed.
# ─────────────────────────────────────────────────────────────────────────────

GENERAL_DTYPES = {
	"i8":  { "subtype": 'pcm_s8' },
	"i16": { "subtype": 'pcm_16' },
	"i32": { "subtype": 'pcm_32' },
	"f32": { "subtype": 'float' },
	"f64": { "subtype": 'double' },
}


def resolve_dtype_info(dtype: str, backend: str) -> dict:
	"""
	Returns buffer and cast information for a dtype/backend pair.

	This resolution is backend-specific:
	- For `"array"`: Uses Python's built-in `array` module specifiers.
	- For `"numpy"`: Dynamically imports NumPy and provides dtype objects.

	Args:
	    dtype (str): Logical type key, e.g. "i16", "f32"
	    backend (str): One of: "array", "numpy"

	Returns:
	    dict with keys:
	        - "buffer": either array typecode (e.g. 'h') or NumPy dtype object
	        - "cast": callable that converts to this type
	        - "subtype": string identifier for file I/O encoding

	Raises:
	    ImportError: if NumPy is not available when backend == "numpy"
	    ValueError: for unsupported dtype/backend combinations
	"""

	if backend == "array":
		# Static mapping for array.array
		ARRAY_DTYPES = {
			"i8":  { "buffer": 'b', "cast": int },
			"i16": { "buffer": 'h', "cast": int },
			"i32": { "buffer": 'i', "cast": int },
			"f32": { "buffer": 'f', "cast": float },
			"f64": { "buffer": 'd', "cast": float },
		}
		if dtype not in ARRAY_DTYPES:
			raise ValueError(f"Unsupported dtype for array backend: {dtype}")

		return {
			**GENERAL_DTYPES[dtype],
			**ARRAY_DTYPES[dtype],
		}

	elif backend == "numpy":
		try:
			import numpy as np
		except ImportError:
			raise ImportError("NumPy is required for 'numpy' backend but is not installed")

		NUMPY_DTYPES = {
			"i8":  { "buffer": np.int8,    "cast": np.int8 },
			"i16": { "buffer": np.int16,   "cast": np.int16 },
			"i32": { "buffer": np.int32,   "cast": np.int32 },
			"f32": { "buffer": np.float32, "cast": np.float32 },
			"f64": { "buffer": np.float64, "cast": np.float64 },
		}
		if dtype not in NUMPY_DTYPES:
			raise ValueError(f"Unsupported dtype for numpy backend: {dtype}")

		return {
			**GENERAL_DTYPES[dtype],
			**NUMPY_DTYPES[dtype],
		}

	else:
		raise ValueError(f"Unsupported backend: {backend}")


class ProcessingConfig:
	"""
	Aggregate configuration for all parts of the Nailon pipeline.

	This config class encapsulates all processing components:
	sample format, input source, buffer backend, and feature extraction.
	It also resolves dtype handling for storage and casting.

	Typical usage:
	    cfg = ProcessingConfig()
	    dtype_info = cfg.resolved_info["input"]  # → dict with buffer + cast
	"""

	def __init__(
		self,
		sample: SampleConfig = SampleConfig(),
		source: SourceConfig = SourceConfig(),
		buffer: BufferConfig = BufferConfig(),
		features: FeatureConfig = FeatureConfig()
	):
		self.sample = sample
		self.source = source
		self.buffer = buffer
		self.features = features

	@property
	def resolved_info(self) -> dict:
		"""
		Returns buffer and cast resolution info for each dtype role.

		Each entry in the returned dict corresponds to a logical role
		in the pipeline: "input", "processing", or "output".

		Returns:
		    dict[str, dict[str, Any]]:
		    {
		        "input":      {"buffer": ..., "cast": ..., "subtype": ...},
		        "processing": {...},
		        "output":     {...}
		    }
		"""
		backend = self.buffer.backend
		return {
			"input":      resolve_dtype_info(self.sample.input_dtype, backend),
			"processing": resolve_dtype_info(self.buffer.processing_dtype, backend),
			"output":     resolve_dtype_info(self.sample.output_dtype, backend),
		}

	def __str__(self) -> str:
		info = self.resolved_info
		return (
			"ProcessingConfig(\n"
			f"  sample:     {self.sample}\n"
			f"  source:     {self.source}\n"
			f"  buffer:     {self.buffer}\n"
			f"  features:   {self.features}\n"
			f"  buffer specifiers: "
			f"[input: {info['input']['buffer']}, "
			f"processing: {info['processing']['buffer']}, "
			f"output: {info['output']['buffer']}]\n"
			f"  cast functions: "
			f"[input: {info['input']['cast'].__name__}, "
			f"processing: {info['processing']['cast'].__name__}, "
			f"output: {info['output']['cast'].__name__}]\n"
			f"  subtypes: "
			f"[input: {info['input']['subtype']}, "
			f"processing: {info['processing']['subtype']}, "
			f"output: {info['output']['subtype']}]\n"
			")"
		)
