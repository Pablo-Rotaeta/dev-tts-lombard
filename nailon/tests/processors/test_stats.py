# nailon/tests/processors/test_stats.py
"""
Tests for OnlineStats processor.

Covers two scenarios in one file:

A) From tick 0 (while the ring still contains mirrored prefill):
   OnlineStats must match the *definition* of windowed mean/std computed
   directly from ring.peek(0..W-1).

B) After enough ticks to flush prefill from the last W samples for a ramp source:
   the window contains only consecutive real integers [..., cur-3, cur-2, cur-1, cur],
   so:
      mean = cur - (W-1)/2
      std  = sqrt((W^2 - 1) / 12)              (population std)
"""

from __future__ import annotations

from math import sqrt

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.buffers.ring import RingBuffer
from nailon.sources.callback import CallbackSource
from nailon.processors import compile_slots
from nailon.processors.peek import Peek
from nailon.processors.stats import OnlineStats


def _window_mean_std_via_peek(ring: RingBuffer, W: int) -> tuple[float, float]:
    """Compute mean/std of the current W-window directly from the ring via peek()."""
    # peek(0) is newest; we don't rely on order for mean/std, but we’ll reverse for clarity
    newest_to_older = [ring.peek(k) for k in range(W)]
    window = list(reversed(newest_to_older))
    n = float(W)
    s = sum(window)
    s2 = sum(x * x for x in window)
    mean = s / n
    var = (s2 / n) - (mean * mean)  # population variance
    std = sqrt(var) if var > 0.0 else 0.0
    return mean, std


def _build_chain(buffer_size: int = 8, W: int = 4):
    """
    Build a deterministic ramp chain:
      - CallbackSource yields 1,2,3,...
      - RingBuffer with mirror prefill
      - Peek(W-1) to supply the outgoing sample for a W-sized window
      - OnlineStats configured for window W (mean, std)
    Returns (ring, slots, idx, ordered_processors).
    """
    # Deterministic ramp source
    seq = list(range(1, 1000))
    i = 0

    def next_fn():
        nonlocal i
        x = seq[i]
        i += 1
        return x

    def done_fn():
        return i >= len(seq)

    cfg = ProcessingConfig(
        sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
        source=SourceConfig(type="generated"),
        buffer=BufferConfig(size=buffer_size, backend="array", processing_dtype="f64"),
    )

    src = CallbackSource(cfg, next_fn=next_fn, done_fn=done_fn)
    ring = RingBuffer(cfg, src)

    # Enable peek/history accessors
    ring.hop()

    # Processors
    peek = Peek(offsets=(W - 1,))
    stats = OnlineStats(
        global_metrics=(),
        windows=(W,),
        window_metrics=("mean", "std"),
        half_lives=(),
        decay_metrics=(),
    )

    slots, ordered = compile_slots(processors=[peek, stats], seeds=("current",))
    for p in ordered:
        p.bind(buffer=ring, slots=slots)

    idx = slots.index
    # Seed current
    slots.values[idx["current"]] = ring.peek(0)

    return ring, slots, idx, ordered


def test_stats_match_definition_from_tick0():
    """
    Scenario A:
      From tick 0, OnlineStats(w=W) must match the *definition* computed via ring.peek().
      This includes the presence of mirrored prefill in the early window.
    """
    W = 4
    ring, slots, idx, ordered = _build_chain(buffer_size=8, W=W)

    # Check several early ticks (prefill still present in the window)
    for _ in range(12):
        # Run processors
        for p in ordered:
            p.update()

        exp_mean, exp_std = _window_mean_std_via_peek(ring, W)
        got_mean = slots.values[idx["w4_mean"]]
        got_std = slots.values[idx["w4_std"]]

        assert abs(got_mean - exp_mean) < 1e-9, f"tick0+ mean mismatch: got={got_mean}, exp={exp_mean}"
        assert abs(got_std - exp_std) < 1e-9, f"tick0+ std mismatch:  got={got_std}, exp={exp_std}"

        # Advance one tick
        ring.hop()
        slots.values[idx["current"]] = ring.peek(0)


def test_windowed_ramp_property_after_flush():
    """
    Scenario B:
      After enough ticks to flush prefill from the *last W samples* (the window we use),
      the window for a ramp source contains [cur-(W-1), ..., cur], so:
        mean = cur - (W-1)/2
        std  = sqrt((W^2 - 1) / 12)
    """
    W = 4
    B = 8  # ring size (>= W)
    ring, slots, idx, ordered = _build_chain(buffer_size=B, W=W)

    # Run enough ticks to be *sure* the last W positions hold only real samples.
    # A safe bound is B ticks (conservative).
    ticks_to_flush = B
    for _ in range(ticks_to_flush):
        for p in ordered:
            p.update()
        ring.hop()
        slots.values[idx["current"]] = ring.peek(0)

    # Now the last W samples are purely real ramp values
    # Check a handful of ticks and assert the ramp property
    expected_std = sqrt((W * W - 1) / 12.0)
    for _ in range(10):
        for p in ordered:
            p.update()

        cur = slots.values[idx["current"]]
        wmean = slots.values[idx["w4_mean"]]
        wstd = slots.values[idx["w4_std"]]

        exp_mean = cur - (W - 1) / 2.0
        assert abs(wmean - exp_mean) < 1e-9, f"window mean mismatch (cur={cur}, got={wmean}, exp={exp_mean})"
        assert abs(wstd - expected_std) < 1e-9, f"window std mismatch (got={wstd}, exp={expected_std})"

        ring.hop()
        slots.values[idx["current"]] = ring.peek(0)


if __name__ == "__main__":
    test_stats_match_definition_from_tick0()
    test_windowed_ramp_property_after_flush()
    print("OK: OnlineStats matches definition from tick 0 and ramp property after flush.")
