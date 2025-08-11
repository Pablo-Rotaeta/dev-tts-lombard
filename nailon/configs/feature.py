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
			raise TypeError("FeatureConfig.window_sizes must be a tuple[int, ...]")

		# -- why: values represent sample/tick counts; must be positive integers
		if any((not isinstance(w, int)) for w in window_sizes):
			raise ValueError("FeatureConfig.window_sizes must contain integers")
		if any(w <= 0 for w in window_sizes):
			raise ValueError("FeatureConfig.window_sizes must be positive integers")

		# Optional future policy (disabled): enforce strictly increasing windows
		# if any(a >= b for a, b in zip(window_sizes, window_sizes[1:])):
		# 	raise ValueError("window_sizes must be strictly increasing")

		# Assign into a frozen dataclass (keeps the instance immutable).
		object.__setattr__(self, "window_sizes", window_sizes)
