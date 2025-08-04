"""
Defines ProcessingConfig, the aggregated configuration object for Nailon.

This class unifies subconfigs for sample format, input source, buffer backend,
and feature tracking. It also exposes a dtype resolution utility that allows
components to resolve backend-specific type metadata at runtime.

No resolution is done pre-emptively: components are responsible for requesting
the dtype information they need, using the .resolve() method.

Example usage:
	cfg = ProcessingConfig()
	cast_fn = cfg.resolve(cfg.sample.input_dtype, cfg.buffer.backend, "cast")
"""

from .sample   import SampleConfig
from .source   import SourceConfig
from .buffer   import BufferConfig
from .feature  import FeatureConfig
from .dtypes   import resolve_dtype_info


class ProcessingConfig:
	"""
	Aggregated pipeline configuration for Nailon.

	This config object collects all runtime parameters relevant to a
	Nailon pipeline, including input formats, buffer sizing, storage
	backends, and feature tracking.

	It also exposes a general dtype resolution function:
		cfg.resolve(dtype, backend, key)
	This allows components to retrieve backend-specific implementation
	details on demand, without relying on shared utility state.
	"""

	def __init__(
		self,
		sample: SampleConfig = SampleConfig(),
		source: SourceConfig = SourceConfig(),
		buffer: BufferConfig = BufferConfig(),
		features: FeatureConfig = FeatureConfig()
	):
		self.sample   = sample
		self.source   = source
		self.buffer   = buffer
		self.features = features

		# Bind resolver function for downstream use
		self.resolve = resolve_dtype_info

	def __str__(self) -> str:
		# Summary string with minimal hard-coded backend assumptions
		return (
			"ProcessingConfig(\n"
			f"  sample:     {self.sample}\n"
			f"  source:     {self.source}\n"
			f"  buffer:     {self.buffer}\n"
			f"  features:   {self.features}\n"
			f"  dtype resolver available via `.resolve(dtype, backend, key)`\n"
			")"
		)
