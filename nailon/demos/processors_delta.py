"""
Demo: DeltaStats (sticky effective sign) in a simple single-stage run.

Pattern
-------
1) Build cfg → source → buffer (mirror prefill).
2) Do one hop so history/peek are live.
3) Compile slot bank + order processors (compiler constructs SlotBank).
4) Seed slots ("current", "prev").
5) Tight loop: call processors in order each tick; printing is factored out
   (demo-only — in real apps, emit to logs/MQTT outside the hot loop).

Why factor printing out?
	To emphasise that side effects (I/O, logs, MQTT) should be handled by
	downstream consumers — the tight loop should just compute and write slots.
"""

from __future__ import annotations

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.sources.generated import GeneratedSource
from nailon.buffers.ring import RingBuffer

from nailon.processors import compile_slots
from nailon.processors.delta import DeltaStats


def _emit_line(vals, idx, step: int) -> None:
	"""Readable output kept out of the hot loop in real apps."""
	print(
		f"{step:02d}  cur={vals[idx['current']]:8.1f}  "
		f"prev={vals[idx['prev']]:8.1f}  "
		f"Δ={vals[idx['delta']]:8.1f}  |Δ|={vals[idx['abs_delta']]:8.1f}  "
		f"sign(prev,cur)=({int(vals[idx['prev_sign']])},{int(vals[idx['cur_sign']])})  "
		f"change={int(vals[idx['sign_change']])}  zeroX={int(vals[idx['zero_crossing']])}"
	)


def main() -> None:
	# 1) Config (small buffer for readability)
	cfg = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=12000, max_samples=64),
		buffer=BufferConfig(size=8, backend="array", processing_dtype="f64"),
	)

	src = GeneratedSource(cfg)
	buf = RingBuffer(cfg, src)

	# 2) First hop so peek()/history are available
	buf.hop()

	# 3) Compile slots + order processors (KEYWORD-ONLY call).
	#    Seeds are provided by the orchestrator each tick; compiler builds SlotBank.
	procs = [DeltaStats(zero_eps=0.0)]
	slots, ordered = compile_slots(processors=procs, seeds=("current", "prev"))
	idx = slots.index

	# Bind processors once (compile name→index, cache buffer/values references).
	for p in ordered:
		p.bind(buffer=buf, slots=slots)

	# 4) Seed via buffer history (done before entering the tight loop)
	slots.values[idx["current"]] = buf.peek(0)  # newest
	slots.values[idx["prev"]] = buf.peek(1)     # previous

	# 5) Run a few ticks (demo: print inside loop; real apps would emit elsewhere)
	print("step  cur        prev         Δ           |Δ|     sign(p,c)  change  zeroX")
	for step in range(14):
		for p in ordered:
			p.update()
		_emit_line(slots.values, idx, step)

		buf.hop()
		prev = slots.values[idx["current"]]
		cur = buf.peek(0)
		slots.values[idx["prev"]] = prev
		slots.values[idx["current"]] = cur

	src.close()


if __name__ == "__main__":
	main()
