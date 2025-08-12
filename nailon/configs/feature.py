# nailon/configs/feature.py
"""
FeatureConfig — parameters for windowed feature tracking.

Design choices:
	- Keyword-only construction for clarity at build time.
	- Tuple-only `window_sizes` to make immutability explicit and iteration cheap.
	- Empty tuple `()` is allowed to represent "no windowed features".
	  (Processors that require at least one window must validate that at build-time.)
	- One-time validation; the processing loop pays zero overhead.
"""

from __future__ import annotations

from dataclasses import dataclass

from .types import WindowSizes
from .errors import ConfigError


@dataclass(frozen=True, slots=True, kw_only=True)
class FeatureConfig:
	"""
	Configuration for feature processors (validated once).

	Attributes:
		window_sizes: Immutable tuple of window lengths (in samples/ticks).
			Example: (256, 512, 1024). May be empty `()` to disable windowed
			features for a given pipeline.

	Why not coerce lists to tuples here?
		Boundary adapters (TOML → objects) should convert explicitly so the
		contract is unambiguous ("tuple in, tuple stored").
	"""
	window_sizes: WindowSizes = ()

	def __init__(self, *, window_sizes: WindowSizes = ()):
		# -- why: explicit tuple requirement avoids ambiguity at callsites
		if not isinstance(window_sizes, tuple):
			raise ConfigError(
				code="CONFIG/TYPE_ERROR",
				message="FeatureConfig.window_sizes must be a tuple[int, ...]",
				component="FeatureConfig",
				field="window_sizes",
				value=repr(window_sizes),
				context={"expected": "tuple[int, ...]"},
			)

		# -- why: values represent sample/tick counts; must be positive integers
		if any((not isinstance(w, int)) for w in window_sizes):
			raise ConfigError(
				code="CONFIG/TYPE_ERROR",
				message="FeatureConfig.window_sizes must contain integers",
				component="FeatureConfig",
				field="window_sizes",
				value=repr(window_sizes),
			)
		if any(w <= 0 for w in window_sizes):
			offenders = [w for w in window_sizes if w <= 0]
			raise ConfigError.out_of_range(
				component="FeatureConfig",
				field="window_sizes",
				value=offenders,
				min=1,
			)

		# Optional future policy (disabled): enforce strictly increasing windows
		# if any(a >= b for a, b in zip(window_sizes, window_sizes[1:])):
		# 	raise ValueError("window_sizes must be strictly increasing")

		# Assign into a frozen dataclass (keeps the instance immutable).
		object.__setattr__(self, "window_sizes", window_sizes)
