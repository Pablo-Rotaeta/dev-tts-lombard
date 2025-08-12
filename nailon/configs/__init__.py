# nailon/configs/__init__.py — re-export errors from the shared configs component
from .sample  import SampleConfig
from .source  import SourceConfig
from .buffer  import BufferConfig
from .feature import FeatureConfig
from .config  import ProcessingConfig
from .types   import WindowSizes
from .dtypes  import resolve_dtype_info
from .errors  import NailonError, ConfigError, InvariantError  # ← new re-exports

__all__ = [
	"SampleConfig",
	"SourceConfig",
	"BufferConfig",
	"FeatureConfig",
	"ProcessingConfig",
	"WindowSizes",
	"resolve_dtype_info",
	"NailonError",
	"ConfigError",
	"InvariantError",
]
