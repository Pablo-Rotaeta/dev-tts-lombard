"""
`configs/` — Declarative configuration model for Nailon.

This package defines structured config types for all core domains:
    - SampleConfig:       Sample rate and format
    - SourceConfig:       Audio input configuration
    - BufferConfig:       Internal buffer backend and precision
    - FeatureConfig:      Parameters for tracking or extraction
    - ProcessingConfig:   Aggregated config passed to all components

All public types are exposed via this namespace:
    from nailon.configs import ProcessingConfig, SampleConfig, ...

ProcessingConfig also exposes a dtype resolution helper:
    cfg.resolve(dtype, backend, key) → backend-specific casting or typecode
"""

from .sample import SampleConfig
from .source import SourceConfig
from .buffer import BufferConfig
from .feature import FeatureConfig
from .config import ProcessingConfig

__all__ = [
	"SampleConfig",
	"SourceConfig",
	"BufferConfig",
	"FeatureConfig",
	"ProcessingConfig",
]
