# nailon/configs/config.py
"""
ProcessingConfig — aggregated configuration object for Nailon.

Purpose:
	Unify sub-configs for sample format, input source, buffer backend, and
	feature tracking. Provide a single entry point for dtype metadata lookup.

Design:
	- Keyword-only construction (via call sites) for clarity.
	- One-time validation: ensure nested types are the expected classes.
	- Expose a `resolve(...)` helper that defers backend import/work until needed.

Why not merge all fields into one giant dataclass?
	Separation keeps each config focused and testable. The coordinator can
	construct this aggregate from TOML without entangling responsibilities.
"""

from .sample  import SampleConfig
from .source  import SourceConfig
from .buffer  import BufferConfig
from .feature import FeatureConfig
from .dtypes  import resolve_dtype_info
from .errors  import ConfigError


class ProcessingConfig:
	"""
	Aggregated configuration (validated at construction).

	Attributes:
		sample: SampleConfig
		source: SourceConfig
		buffer: BufferConfig
		features: FeatureConfig

	Methods:
		resolve(dtype, backend, key): Map user-facing dtype labels to backend-
			specific artifacts (e.g., NumPy dtype, array typecode, caster).
	"""

	def __init__(
		self, *,
		sample: SampleConfig = SampleConfig(),
		source: SourceConfig = SourceConfig(),
		buffer: BufferConfig = BufferConfig(),
		features: FeatureConfig = FeatureConfig(),
	):
		# Store references exactly as provided; sub-configs already self-validated.
		self.sample = sample
		self.source = source
		self.buffer = buffer
		self.features = features

		# Central dtype resolver passthrough (lazy; does not import backends unless used).
		self.resolve = resolve_dtype_info

		# One-time aggregation validation (type sanity only).
		self._validate()

	def _validate(self) -> None:
		# -- why: catching wrong object types here produces early, actionable errors
		if not isinstance(self.sample, SampleConfig):
			raise ConfigError(
				code="CONFIG/TYPE_ERROR",
				message="ProcessingConfig.sample must be SampleConfig",
				component="ProcessingConfig",
				field="sample",
				value=type(self.sample).__name__,
				context={"expected": "SampleConfig"},
			)
		if not isinstance(self.source, SourceConfig):
			raise ConfigError(
				code="CONFIG/TYPE_ERROR",
				message="ProcessingConfig.source must be SourceConfig",
				component="ProcessingConfig",
				field="source",
				value=type(self.source).__name__,
				context={"expected": "SourceConfig"},
			)
		if not isinstance(self.buffer, BufferConfig):
			raise ConfigError(
				code="CONFIG/TYPE_ERROR",
				message="ProcessingConfig.buffer must be BufferConfig",
				component="ProcessingConfig",
				field="buffer",
				value=type(self.buffer).__name__,
				context={"expected": "BufferConfig"},
			)
		if not isinstance(self.features, FeatureConfig):
			raise ConfigError(
				code="CONFIG/TYPE_ERROR",
				message="ProcessingConfig.features must be FeatureConfig",
				component="ProcessingConfig",
				field="features",
				value=type(self.features).__name__,
				context={"expected": "FeatureConfig"},
			)

	def __str__(self) -> str:
		return (
			"ProcessingConfig(\n"
			f"  sample:   {self.sample}\n"
			f"  source:   {self.source}\n"
			f"  buffer:   {self.buffer}\n"
			f"  features: {self.features}\n"
			f"  dtype resolver via `.resolve(dtype, backend, key)`\n"
			")"
		)
