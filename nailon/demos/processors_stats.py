# nailon/demos/processors_stats.py
"""
Demo: OnlineStats (global / windowed / EMA) using a Peek tap for outgoing samples.

Pattern
-------
1) Build cfg → source → ring (mirror prefill) and do one hop to enable peek().
2) Add Peek(offsets=W-1) to publish outgoing elements for each window W.
3) Add OnlineStats configured for global/window/EMA metrics.
4) Compile slots and order processors; **bind** each processor to (ring, slots).
5) Seed "current" from ring; tight loop: update processors, print via helper.
"""

from __future__ import annotations

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.sources.generated import GeneratedSource
from nailon.buffers.ring import RingBuffer

from nailon.processors import compile_slots
from nailon.processors.peek import Peek
from nailon.processors.stats import OnlineStats


def _print_line(vals, idx, step: int) -> None:
    """Readable output kept out of the hot loop in real apps."""
    print(
        f"{step:02d}  cur={vals[idx['current']]:8.1f}  "
        f"mean={vals[idx['mean']]:8.3f}  std={vals[idx['std']]:8.3f}  stderr={vals[idx['stderr']]:8.3f}  |  "
        f"w8(mean={vals[idx['w8_mean']]:8.3f}, std={vals[idx['w8_std']]:8.3f})  "
        f"w16(mean={vals[idx['w16_mean']]:8.3f}, std={vals[idx['w16_std']]:8.3f})  |  "
        f"ema8(mean={vals[idx['ema8_mean']]:8.3f}, std={vals[idx['ema8_std']]:8.3f})"
    )


def main() -> None:
    # Small buffer for readable numbers
    cfg = ProcessingConfig(
        sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
        source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=12000, max_samples=64),
        buffer=BufferConfig(size=16, backend="array", processing_dtype="f64"),
    )

    src = GeneratedSource(cfg)
    ring = RingBuffer(cfg, src)
    ring.hop()  # enable peek/history accessors

    # Windows we want stats for
    windows = (8, 16)

    # Peek must publish OUTGOING elements → offsets W-1 for each window W
    peek_offsets = tuple(w - 1 for w in windows)
    peek = Peek(offsets=peek_offsets)

    stats = OnlineStats(
        global_metrics=("mean", "std", "stderr"),
        windows=windows,
        window_metrics=("mean", "std"),
        half_lives=(8.0,),
        decay_metrics=("mean", "std"),
    )

    # Compiler builds the SlotBank and orders processors
    procs = [peek, stats]
    slots, ordered = compile_slots(processors=procs, seeds=("current",))

    # **Bind** processors to the ring and slot bank (required before update)
    for p in ordered:
        p.bind(buffer=ring, slots=slots)

    # Seed "current" from the ring
    idx = slots.index
    vals = slots.values
    vals[idx["current"]] = ring.peek(0)

    print("step  cur        mean        std       stderr   |   w8(mean,std)            w16(mean,std)           |   ema8(mean,std)")
    for step in range(16):
        for p in ordered:
            p.update()
        _print_line(vals, idx, step)

        ring.hop()
        vals[idx["current"]] = ring.peek(0)

    src.close()


if __name__ == "__main__":
    main()
