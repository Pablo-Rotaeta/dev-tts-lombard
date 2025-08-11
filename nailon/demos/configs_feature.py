"""
Demo: FeatureConfig usage (keyword-only, tuple-only, immutable)

Purpose
-------
Show how to construct and inspect FeatureConfig, why it is keyword-only and
tuple-only, and how a builder would validate it once at startup.

Why this matters
----------------
- Keyword-only keeps build-time calls explicit and robust to future changes.
- Tuple-only avoids accidental mutation and is cheaper to iterate than a list.
- Empty tuple `()` means "no windowed features"; specific processors that
  require at least one window must validate that at build time.
"""

from nailon.configs import FeatureConfig, WindowSizes


def explain(cfg: FeatureConfig) -> None:
    """Print a compact, readable summary of the config."""
    ws = cfg.window_sizes
    print("FeatureConfig:")
    print(f"  window_sizes: {ws!r}")
    if ws:
        print(f"  count: {len(ws)}; min: {min(ws)}; max: {max(ws)} (samples/ticks)")
        print("  meaning: each value is the length of history a sliding tracker uses.")
    else:
        print("  meaning: no windowed features configured (processors may be no-ops).")
    print()


# --- Builder-time guards (run once when wiring the chain; never in the hot loop) ---

def require_non_empty_windows(ws: WindowSizes, *, who: str) -> None:
    """
    Example guard for processors that MUST have at least one window.
    Called at build time by the coordinator before wiring that processor.
    """
    if not ws:
        raise ValueError(f"{who} requires at least one window size")


def check_windows_fit_buffer(ws: WindowSizes, *, buffer_size: int) -> None:
    """
    Ensure all requested windows fit the ring buffer.
    We keep this out of FeatureConfig to avoid coupling configs to concrete buffers.
    """
    too_large = [w for w in ws if w > buffer_size]
    if too_large:
        raise ValueError(
            f"window_sizes {too_large} exceed buffer size {buffer_size} "
            f"(all windows must be <= buffer size)"
        )


# --- Demo scenarios ---

def demo_defaults() -> None:
    print("== Default (empty means 'no windowed features')")
    cfg = FeatureConfig()  # window_sizes=() by default in this variant
    explain(cfg)


def demo_custom_tuple() -> None:
    print("== Custom tuple (recommended)")
    cfg = FeatureConfig(window_sizes=(256, 512, 1024))
    explain(cfg)
    # Simulate builder-time checks:
    check_windows_fit_buffer(cfg.window_sizes, buffer_size=2048)
    # For a processor that requires non-empty windows:
    require_non_empty_windows(cfg.window_sizes, who="EnergyTracker")


def demo_keyword_only_violation() -> None:
    print("== Keyword-only enforcement (expected failure)")
    try:
        # Positional construction is not allowed and should raise TypeError
        FeatureConfig((4, 8, 16))  # type: ignore[arg-type]
    except TypeError as e:
        print("  OK: positional construction rejected:", e)
    print()


def demo_tuple_only_violation() -> None:
    print("== Tuple-only enforcement (expected failure)")
    try:
        # Lists must be converted at the TOML/builder boundary
        FeatureConfig(window_sizes=[4, 8, 16])  # type: ignore[arg-type]
    except TypeError as e:
        print("  OK: list input rejected (convert to tuple at build time):", e)
    print()


def main() -> None:
    demo_defaults()
    demo_custom_tuple()
    demo_keyword_only_violation()
    demo_tuple_only_violation()


if __name__ == "__main__":
    main()
