"""
`configs/` — Declarative configuration model for Nailon.

This package defines structured config types for all core domains:
    - SampleConfig:       Sample rate / format
    - SourceConfig:       Input source parameters
    - BufferConfig:       Internal buffer backend and precision
    - FeatureConfig:      Feature tracking / extraction parameters
    - ProcessingConfig:   Aggregated config passed to components

All public types and helpers are exposed via this namespace:
    from nailon.configs import (
        ProcessingConfig, SampleConfig, SourceConfig, BufferConfig, FeatureConfig,
        WindowSizes, resolve_dtype_info,
    )

Notes:
    - `ProcessingConfig` also surfaces the dtype utility as a bound method:
        cfg.resolve(dtype, backend, key) -> backend-specific cast/dtype/typecode
      The same function is re-exported here as `resolve_dtype_info` for cases
      where a component needs the resolver *before* a full ProcessingConfig
      exists (e.g., during early wiring or tests).

    - `WindowSizes` is a shared type alias (Tuple[int, ...]) used where multiple
      window lengths are configured. Keeping it here avoids circular imports and
      makes the contract discoverable.
"""

# Core config classes
from .sample  import SampleConfig
from .source  import SourceConfig
from .buffer  import BufferConfig
from .feature import FeatureConfig
from .config  import ProcessingConfig

# Shared aliases/types (kept in a tiny module to avoid cycles)
from .types   import WindowSizes

# Convenience re-export of the dtype resolver (also available via ProcessingConfig.resolve)
from .dtypes  import resolve_dtype_info

__all__ = [
    "SampleConfig",
    "SourceConfig",
    "BufferConfig",
    "FeatureConfig",
    "ProcessingConfig",
    "WindowSizes",
    "resolve_dtype_info",
]
