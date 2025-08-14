# nailon/demos/processors_delta.py
"""
Demo: DeltaStats as the first processor in a chain.

We keep printing in a small helper (`emit_row`) so it's clear that in real
systems printing/logging would live in a *downstream* consumer, not inline.
"""

from __future__ import annotations

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.sources.generated import GeneratedSource
from nailon.buffers.ring import RingBuffer
from nailon.processors.delta import DeltaStats
from nailon.processors import compile_slots


def emit_row(t: int, cur: float, prev: float, vals: list, idx: dict[str, int]) -> None:
	print(f"{t:>4}  {cur:>12.6f}  {prev:>12.6f}  "
	      f"{vals[idx['delta']]:>12.6f}  {vals[idx['abs_delta']]:>10.6f}  "
	      f"{vals[idx['delta_sign']]:>10d}  {vals[idx['cur_sign']]:>5d}  {vals[idx['prev_sign']]:>6d}  "
	      f"{str(vals[idx['sign_change']]):>7}  {str(vals[idx['zero_crossing']]):>5}  {str(vals[idx['is_identical']]):>5}")


def main() -> None:
	cfg = ProcessingConfig(
		sample=SampleConfig(rate=8000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=220.0, amplitude=4000, max_samples=96),
		buffer=BufferConfig(size=8, backend="array", processing_dtype="f64", prefill="mirror"),
	)

	src = GeneratedSource(cfg)
	ring = RingBuffer(cfg, src)

	procs = [DeltaStats(zero_eps=0.0, identical_eps=0.0)]
	slots, ordered = compile_slots(processors=procs, seeds=("current", "prev"))
	for p in ordered:
		p.bind(buffer=ring, slots=slots)

	vals = slots.values
	idx = slots.index

	# Seed 'prev' from the synthetic newest value (no branching in loop)
	prev = ring.snapshot()[-1]

	print("tick     current        prev          delta      abs_delta  delta_sign cur_s prev_s signchg zerox ident")
	print("----  ------------  ------------  ------------  ----------  ---------- ----- ------ ------- ----- -----")
	try:
		for t in range(16):
			ring.hop()
			cur = ring.peek(0)

			vals[idx["current"]] = cur
			vals[idx["prev"]] = prev

			for p in ordered:
				p.update()

			emit_row(t, cur, prev, vals, idx)
			prev = cur
	except StopIteration:
		print("End of stream.")
	finally:
		src.close()


if __name__ == "__main__":
	main()
