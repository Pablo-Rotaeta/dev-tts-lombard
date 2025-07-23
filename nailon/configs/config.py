"""
Central configuration aggregator for Nailon processing pipelines.

This module defines the ProcessingConfig class, which groups all sub-configs:
- SampleConfig (input and output dtype, sample rate)
- BufferConfig (ring buffer dtype, size, backend)
- SourceConfig (audio source selection and parameters)
- FeatureConfig (analysis and tracking settings)

It also resolves type and casting info needed at initialisation time for
buffer storage and input/output casting.
"""

import numpy as np
from nailon.configs.interface import (
	SampleConfig,
	BufferConfig,
	SourceConfig,
	FeatureConfig,
)


# Unified dtype specification for each supported backend
DTYPE_INFO = {
	"i8": {
		"array":  { "buffer": 'b', "cast": int },
		"numpy":  { "buffer": np.int8, "cast": np.int8 }
	},
	"i16": {
		"array":  { "buffer": 'h', "cast": int },
		"numpy":  { "buffer": np.int16, "cast": np.int16 }
	},
	"i32": {
		"array":  { "buffer": 'i', "cast": int },
		"numpy":  { "buffer": np.int32, "cast": np.int32 }
	},
	"f32": {
		"array":  { "buffer": 'f', "cast": float },
		"numpy":  { "buffer": np.float32, "cast": np.float32 }
	},
	"f64": {
		"array":  { "buffer": 'd', "cast": float },
		"numpy":  { "buffer": np.float64, "cast": np.float64 }
	},
}


def resolve_dtype_info(dtype: str, backend: str):
	"""
	Returns buffer and cast information for a dtype/backend pair.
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

	Attributes:
	    sample (SampleConfig): Input and output sample configuration.
	    buffer (BufferConfig): Internal buffer and processing format.
	    source (SourceConfig): Audio input source parameters.
	    features (FeatureConfig): Feature tracking and analysis.
	"""

	def __init__(
		self,
		sample: SampleConfig = SampleConfig(),
		buffer: BufferConfig = BufferConfig(),
		source: SourceConfig = SourceConfig(),
		features: FeatureConfig = FeatureConfig()
	):
		self.sample = sample
		self.buffer = buffer
		self.source = source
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
			f"  buffer:     {self.buffer}\n"
			f"  source:     {self.source}\n"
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
