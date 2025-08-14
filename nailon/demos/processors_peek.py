# nailon/demos/processors_peek_tap.py
"""
Demo: PeekTap writes frequently-used peeks into named slots once per hop.

Why
---
Many processors need the same historical samples (e.g., prev_1, prev_8).
A tiny 'tap' processor can read the buffer and fan those values out into slots
so downstream processors avoid repeated buffer peeks (and dict lookups).
"""

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.sources.generated import GeneratedSource
from nailon.buffers.ring import RingBuffer
from nailon.processors import Processor, compile_slots


class PeekTap(Processor):
	"""
	Write a set of buffer peeks into slots.

	offsets: tuple of (slot_name, offset) where offset = k means peek(k).
	Example: ("prev1", 1) writes the sample 1 step before newest.
	"""
	def __init__(self, offsets: tuple[tuple[str, int], ...]):
		self._decl = offsets

	def requires(self): return ("current",)  # we still expect orchestrator to seed it
	def provides(self): return tuple(name for name, _ in self._decl)

	def bind(self, *, buffer, slots) -> None:
		super().bind(buffer=buffer, slots=slots)
		# Cache (slot_index, offset) pairs for the hot loop
		self._targets = tuple((slots.index[name], off) for name, off in self._decl)

	def update(self) -> None:
		# One set of buffer peeks → several slots
		for idx, off in self._targets:
			self._vals[idx] = float(self._buf.peek(off))


def main() -> None:
	cfg = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=8000, max_samples=40),
		buffer=BufferConfig(size=8, backend="array", processing_dtype="f64"),
	)

	src = GeneratedSource(cfg)
	buf = RingBuffer(cfg, src)

	# Offsets: prev1..prev4 (note: peek(0)=newest, so prev1 → offset=1)
	tap = PeekTap(offsets=(("prev1", 1), ("prev2", 2), ("prev4", 4)))
	slots, ordered = compile_slots(processors=[tap], seeds=("current",))
	for p in ordered: p.bind(buffer=buf, slots=slots)

	i_current = slots.index["current"]
	i_prev1 = slots.index["prev1"]; i_prev2 = slots.index["prev2"]; i_prev4 = slots.index["prev4"]

	print("step | current     prev1       prev2       prev4")
	try:
		for step in range(12):
			buf.hop()
			slots.values[i_current] = float(buf.peek(0))
			for p in ordered: p.update()
			print(f"{step:4d} | {slots.values[i_current]:9.1f}  {slots.values[i_prev1]:9.1f}  "
			      f"{slots.values[i_prev2]:9.1f}  {slots.values[i_prev4]:9.1f}")
	except StopIteration:
		print("End of stream.")
	finally:
		src.close()


if __name__ == "__main__":
	main()
