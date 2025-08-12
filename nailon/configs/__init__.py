# nailon/configs/__init__.py
"""
`configs/` — Declarative configuration model for Nailon.

Public re-exports so call-sites can do:
	from nailon.configs import ProcessingConfig, SampleConfig, ...
"""

from .sample   import SampleConfig
from .source   import SourceConfig
from .buffer   import BufferConfig
from .feature  import FeatureConfig
from .config   import ProcessingConfig
from .types    import WindowSizes, EventSink
from .dtypes   import resolve_dtype_info
from .errors   import NailonError, ConfigError, InvariantError
from .feedback import Feedback

__all__ = [
	"SampleConfig",
	"SourceConfig",
	"BufferConfig",
	"FeatureConfig",
	"ProcessingConfig",
	"WindowSizes",
	"EventSink",
	"resolve_dtype_info",
	"NailonError",
	"ConfigError",
	"InvariantError",
	"Feedback",
]
