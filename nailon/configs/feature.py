# FeatureConfig — keyword-only, frozen, slotted, tuple-only.
# Note: imports the alias from .types to avoid cycles with config.py

from __future__ import annotations

from dataclasses import dataclass

from .types import WindowSizes  # central alias; no import from config.py

@dataclass(frozen=True, slots=True, kw_only=True)
class FeatureConfig:
    """Feature window configuration (build-time only, immutable).

    Design:
      - Keyword-only construction ensures clarity at call sites.
      - Frozen + slots for compact, non-mutable objects.
      - One type everywhere: WindowSizes (a Tuple[int, ...]).
      - Empty tuple `()` is allowed → "no windowed features" (processors that
        require windows must validate that at build time).

    Notes:
      We do not coerce lists to tuples here; the TOML→builder layer should
      convert explicitly so the contract stays unambiguous.
    """
    window_sizes: WindowSizes = ()

    def __init__(self, *, window_sizes: WindowSizes = ()):
        # Enforce tuple-only to keep the contract explicit at build time.
        if not isinstance(window_sizes, tuple):
            raise TypeError(
                "window_sizes must be a tuple[int, ...]; "
                "convert from list at the TOML/builder boundary"
            )
        # One-time validation (no hot-loop checks).
        if any((not isinstance(w, int)) for w in window_sizes):
            raise ValueError("window_sizes must be integers")
        if any(w <= 0 for w in window_sizes):
            raise ValueError("window_sizes must be positive integers")

        # Optional policy (disabled): enforce strictly increasing order
        # if any(a >= b for a, b in zip(window_sizes, window_sizes[1:])):
        #     raise ValueError("window_sizes must be strictly increasing")

        object.__setattr__(self, "window_sizes", window_sizes)
