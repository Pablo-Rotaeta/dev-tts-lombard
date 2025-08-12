# nailon/configs/types.py
"""
Shared type aliases for Nailon configuration.

Rationale:
	We keep aliases here (rather than inside a specific config module) to:
		- avoid circular imports between the config aggregator and leaf configs
		- give contributors a single, discoverable place for shared type contracts
		- let us change the underlying representation in one place later

These are *static* typing aids only; they impose no runtime cost.
"""

from typing import Tuple

WindowSizes = Tuple[int, ...]
"""Immutable sequence of window lengths (in samples or ticks).

Why tuple?
	- Tuples are smaller than lists and faster to iterate (micro benefit).
	- Immutable by default → reduces accidental mutation in runtime code.
Where used?
	- Currently `FeatureConfig.window_sizes`, but exposed here to encourage
	  reuse by processors or builders that share the same contract.
"""
