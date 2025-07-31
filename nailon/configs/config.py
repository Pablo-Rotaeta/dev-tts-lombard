"""
Defines ProcessingConfig, the aggregated configuration object for Nailon.

This class combines subconfigs for sample format, source, buffer, and features,
and resolves dtype/cast info used across the processing pipeline.

To access configuration components, use:
    from nailon.configs import ProcessingConfig
"""

import numpy as np

from .sample   import SampleConfig
from .source   import SourceConfig
from .buffer   import BufferConfig
from .features import FeatureConfig

# ─────────────────────────────────────────────────────────────────────────────
# Unified dtype specification per backend
#
# For each supported logical dtype (i8/i16/i32/f32/f64), this dict defines:
# - how it's stored in array.array
# - how it's stored in numpy
# - how to cast values
# - subtype: the file-encoding string used by `soundfile` and similar libs
#
# Note: keys like 'input', 'processing', and 'output' are consistently used
# throughout Nailon to refer to the role of each dtype in the pipeline.
# ─────────────────────────────────────────────────────────────────────────────

DTYPE_INFO = {
	"i8": {
		"array":  { "buffer": 'b', "cast": int },
		"numpy":  { "buffer": np.int8, "cast": np.int8 },
		"subtype": "pcm_s8"
	},
	"i16": {
		"array":  { "buffer": 'h', "cast": int },
		"numpy":  { "buffer": np.int16, "cast": np.int16 },
		"subtype": "pcm_16"
	},
	"i32": {
		"array":  { "buffer": 'i', "cast": int },
		"numpy":  { "buffer": np.int32, "cast": np.int32 },
		"subtype": "pcm_32"
	},
	"f32": {
		"array":  { "buffer": 'f', "cast": float },
		"numpy":  { "buffer": np.float32, "cast": np.float32 },
		"subtype": "float"
	},
	"f64": {
		"array":  { "buffer": 'd', "cast": float },
		"numpy":  { "buffer": np.float64, "cast": np.float64 },
		"subtype": "double"
	},
}


def resolve_dtype_info(dtype: str, backend: str):
	"""
	Returns buffer and cast information for a dtype/backend pair.

	Args:
	    dtype (str): Logical type, e.g. 'i16'
	    backend (str): 'array' or 'numpy'

	Returns:
	    dict[str, Any]: A dict with keys:
	        - 'buffer': type specifier or dtype object
	        - 'cast': a cast function (e.g. int or np.int16)

	Raises:
	    ValueError: if the combination is not supported
	"""
	try:
		return DTYPE_INFO[dtype][backend]
	except KeyError:
		raise ValueError(f"Unsupported dtype/backend combo: {dtype}/{backend}")


class ProcessingConfig:
	"""
	Aggregate configuration for all parts of the Nailon pipeline.

	Encapsulates sub-configs and resolves dtype and casting behaviour
	for internal buffer storage and external format interfaces.

	This is the main config used by pipeline entrypoints.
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
	def resolved_info(self):
		"""
		Returns buffer/cast resolution info for each dtype role.

		Each entry is a dict with:
		    - 'buffer': the type used to allocate buffer storage
		    - 'cast': a callable used to convert values to this dtype

		Returns:
		    dict[str, dict[str, Any]]: keys = input, processing, output

		Note:
		    These keys refer to logical roles in the pipeline:
		    - input: the dtype of incoming raw samples
		    - processing: the internal buffer dtype
		    - output: the dtype for visualisation or export
		"""
		backend = self.buffer.backend
		return {
			"input": resolve_dtype_info(self.sample.input_dtype, backend),
			"processing": resolve_dtype_info(self.buffer.processing_dtype, backend),
			"output": resolve_dtype_info(self.sample.output_dtype, backend),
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
			")"
		)
