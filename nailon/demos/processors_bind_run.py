# nailon/demos/processors_bind_run.py
"""
Demo: bind processors, seed slots each hop, and run hot loop.

What this shows
---------------
- Keyword-only configs → GeneratedSource → RingBuffer
- SlotBank compilation and processor binding
- Orchestrator seeding the minimal inputs ('current', 'removed')
- Processors *return nothing*; they write results into slots
"""

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.sources.generated import GeneratedSource
from nailon.buffers.ring import RingBuffer
from nailon.processors import Processor, SlotBank, compile_slots


# --- Tiny processors (no returns) --------------------------------------------

class AbsVal(Processor):
	"""Write |current| → 'abs'."""
	def requires(self): return ("current",)
	def provides(self): return ("abs",)
	def update(self) -> None:
		vals = self._vals
		r,w = self._ridx, self._widx
		vals[w[0]] = abs(vals[r[0]])


class OverThreshold(Processor):
	"""Write bool: abs > T → 'loud'."""
	def __init__(self, T: float = 8000.0): self.T = T
	def requires(self): return ("abs",)
	def provides(self): return ("loud",)
	def update(self) -> None:
		vals = self._vals
		r,w = self._ridx, self._widx
		vals[w[0]] = bool(vals[r[0]] > self.T)


class DeltaSign(Processor):
	"""Write sign of latest delta using 'current' and 'removed'."""
	def requires(self): return ("current", "removed")
	def provides(self): return ("delta", "sign")
	def update(self) -> None:
		vals = self._vals
		r,w = self._ridx, self._widx
		d = vals[r[0]] - vals[r[1]]
		vals[w[0]] = d
		vals[w[1]] = 1.0 if d > 0 else (-1.0 if d < 0 else 0.0)


def main() -> None:
	# Build config (mirror prefill, array backend)
	cfg = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=10000, max_samples=64),
		buffer=BufferConfig(size=8, backend="array", processing_dtype="f64"),
	)

	# Wire source → buffer
	src = GeneratedSource(cfg)
	buf = RingBuffer(cfg, src)

	# Compile slots + order processors
	procs = [AbsVal(), OverThreshold(T=9000.0), DeltaSign()]
	slots, ordered = compile_slots(processors=procs, seeds=("current", "removed"))

	# Bind once
	for p in ordered:
		p.bind(buffer=buf, slots=slots)

	# Seed indices for the orchestrator (fast path)
	i_current  = slots.index["current"]
	i_removed  = slots.index["removed"]
	i_abs      = slots.index["abs"]
	i_loud     = slots.index["loud"]
	i_delta    = slots.index["delta"]
	i_sign     = slots.index["sign"]

	print("step | current     removed     abs        delta      sign   loud")
	try:
		for step in range(20):
			buf.hop()  # always hop first

			# Seed minimal inputs (orchestrator work)
			slots.values[i_current] = float(buf.peek(0))   # newest
			slots.values[i_removed] = float(buf.removed()) # just overwritten

			# Run processors in topo order
			for p in ordered:
				p.update()

			print(f"{step:4d} | {slots.values[i_current]:9.1f}  {slots.values[i_removed]:9.1f}  "
			      f"{slots.values[i_abs]:9.1f}  {slots.values[i_delta]:9.1f}  "
			      f"{slots.values[i_sign]:5.1f}  {int(slots.values[i_loud])}")

	except StopIteration:
		print("End of stream.")
	finally:
		src.close()


if __name__ == "__main__":
	main()
