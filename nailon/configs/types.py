"""
Shared type aliases for Nailon configs.

We keep aliases here to avoid circular imports between modules that define
config classes and the module that aggregates them.
"""

from typing import Tuple

WindowSizes = Tuple[int, ...]
"""Immutable sequence of window lengths (in samples or ticks).

Used by FeatureConfig and any processors/components that need multiple
sliding window sizes at build time.
"""

