"""
Demo orchestrator: single-stage pipeline with Peek.

What this shows
---------------
- Build ProcessingConfig (mirror prefill)
- Wire GeneratedSource → RingBuffer
- Compile slots and bind Peek processor
- Seed 'prev' from the ring's synthetic history (no branch in the loop)
- Hot loop: hop → seed ('prev','current') → update → read slots
"""

from __future__ import annotations

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.sources.generated import GeneratedSource
from nailon.buffers.ring import RingBuffer
from nailon.processors.peek import Peek
from nailon.processors import compile_slots


def main() -> None:
	# Config: small ring, float64 processing, generated sine
	cfg = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=10000, max_samples=128),
		buffer=BufferConfig(size=8, backend="array", processing_dtype="f64", prefill="mirror"),
	)

	# Stage: source → ring
	src = GeneratedSource(cfg)
	ring = RingBuffer(cfg, src)

	# Processor set: precompute a few peeks each tick
	procs = [Peek(offsets=(0, 1, 3, 7))]

	# Slot compilation: orchestrator guarantees seeds ("current", "prev")
	slots, ordered = compile_slots(processors=procs, seeds=("current", "prev"))

	# Bind processors once
	for p in ordered:
		p.bind(buffer=ring, slots=slots)

	vals = slots.values
	idx = slots.index

	# Seed 'prev' from the ring's *synthetic* newest value (no branch in loop)
	synth_newest = ring.snapshot()[-1]
	prev = synth_newest

	print("tick  current        prev           peek_0         peek_1         peek_3         peek_7")
	print("----  ------------  ------------  ------------  ------------  ------------  ------------")
	try:
		for t in range(16):
			# 1) Advance stream by one real sample
			ring.hop()

			# 2) Seed slots (no conditionals)
			cur = ring.peek(0)
			vals[idx["prev"]] = prev
			vals[idx["current"]] = cur

			# 3) Processors
			for p in ordered:
				p.update()

			# 4) Read back a few slots for display
			print(f"{t:>4}  {vals[idx['current']]:>12.6f}  {vals[idx['prev']]:>12.6f}  "
			      f"{vals[idx['peek_0']]:>12.6f}  {vals[idx['peek_1']]:>12.6f}  "
			      f"{vals[idx['peek_3']]:>12.6f}  {vals[idx['peek_7']]:>12.6f}")

			# 5) Prepare for next tick
			prev = cur
	except StopIteration:
		print("End of stream.")
	finally:
		src.close()


if __name__ == "__main__":
	main()
