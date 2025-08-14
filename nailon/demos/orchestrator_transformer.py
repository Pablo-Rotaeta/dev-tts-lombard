"""
Demo orchestrator: two-stage pipeline with a derived (external-prefill) ring.

What this shows
---------------
- Stage 1 (head): GeneratedSource → RingBuffer(prefill='mirror')
- Stage 1 processors:
	* Gain:      y = g * current     → slot 'transformed' (float)
	* PCMEncode: int(round(y))       → slot 'transformed_pcm' (int, demo-only)
- Seed Stage 2 history by running Stage 1 processors once over Stage 1's synthetic
  history (oldest→newest), producing an *integer* history for Stage 2.
- Stage 2 (derived): CallbackSource(next_fn reads 'transformed_pcm') → RingBuffer(prefill='external')
- Stage 2 processor: Peek on derived stream

Notes
-----
- The callback does *no* math — it just returns the precomputed integer slot.
- In real pipelines, PCM encoding should match the configured input dtype policy.
"""

from __future__ import annotations

from typing import Tuple

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.sources.generated import GeneratedSource
from nailon.sources.callback import CallbackSource
from nailon.buffers.ring import RingBuffer
from nailon.processors.peek import Peek
from nailon.processors import Processor, compile_slots


# --- Tiny, local processors for the demo -------------------------------------

class Gain(Processor):
	"""Write 'transformed' = factor * current."""
	def __init__(self, factor: float) -> None:
		self._g = float(factor)
	def requires(self) -> Tuple[str, ...]:
		return ("current",)
	def provides(self) -> Tuple[str, ...]:
		return ("transformed",)
	def update(self) -> None:
		v = self._vals[self._ridx[0]]
		self._vals[self._widx[0]] = self._g * v  # float math in processing dtype


class PCMEncode(Processor):
	"""
	Demo-only integer encoder: 'transformed_pcm' = int(round(transformed)).

	In real use, match the system's input dtype scaling and clamping policy.
	"""
	def requires(self) -> Tuple[str, ...]:
		return ("transformed",)
	def provides(self) -> Tuple[str, ...]:
		return ("transformed_pcm",)
	def update(self) -> None:
		y = self._vals[self._ridx[0]]
		self._vals[self._widx[0]] = int(round(y))


def main() -> None:
	# Shared sample/dtype; Stage 2 uses external prefill
	cfg1 = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=8000, max_samples=256),
		buffer=BufferConfig(size=8, backend="array", processing_dtype="f64", prefill="mirror"),
	)
	cfg2 = ProcessingConfig(
		sample=cfg1.sample,
		source=cfg1.source,  # unused by CallbackSource; kept coherent
		buffer=BufferConfig(size=8, backend="array", processing_dtype="f64", prefill="external"),
	)

	# Stage 1 (head)
	src1 = GeneratedSource(cfg1)
	ring1 = RingBuffer(cfg1, src1)

	# Stage 1 processors (transform → integer for downstream source)
	proc_stage1 = [Gain(0.5), PCMEncode()]

	# Compile a slot bank for stage-1 transforms; orchestrator seeds 'current'
	slots1, ordered1 = compile_slots(processors=proc_stage1, seeds=("current",))

	for p in ordered1:
		p.bind(buffer=ring1, slots=slots1)

	# --- Build derived (integer) history for Stage 2 by running stage-1 processors
	#     over Stage 1's synthetic history (oldest→newest).
	hist1 = ring1.snapshot()  # float processing dtype
	vals1 = slots1.values
	idx1 = slots1.index
	derived_history_int: list[int] = []
	for x in hist1:
		vals1[idx1["current"]] = x
		for p in ordered1:
			p.update()
		derived_history_int.append(vals1[idx1["transformed_pcm"]])

	# Stage 2 source: pure callback — returns the precomputed integer slot
	src2 = CallbackSource(
		cfg2,
		next_fn=lambda: slots1.values[idx1["transformed_pcm"]],
		done_fn=src1.done,
	)
	ring2 = RingBuffer(cfg2, src2, seed_history=derived_history_int)

	# Stage 2 processing: precompute a couple of peeks
	proc_stage2 = [Peek(offsets=(0, 2, 7))]
	slots2, ordered2 = compile_slots(processors=proc_stage2, seeds=("current",))
	for p in ordered2:
		p.bind(buffer=ring2, slots=slots2)
	vals2 = slots2.values
	idx2 = slots2.index

	print("tick  s1.current      s1.transformed_pcm    s2.current      s2.peek_2      s2.peek_7")
	print("----  -------------   -------------------   ------------    ------------   ------------")
	try:
		for t in range(16):
			# 1) Advance stage 1
			ring1.hop()
			s1_cur = ring1.peek(0)

			# 2) Produce transformed integer for this tick (stage-1 processors)
			vals1[idx1["current"]] = s1_cur
			for p in ordered1:
				p.update()
			s1_pcm = vals1[idx1["transformed_pcm"]]

			# 3) Advance stage 2; its source pulls from the callback (which reads slots1)
			ring2.hop()

			# 4) Seed stage-2 'current' and run its processors
			vals2[idx2["current"]] = ring2.peek(0)
			for p in ordered2:
				p.update()

			print(f"{t:>4}  {s1_cur:>13.6f}   {s1_pcm:>19d}   "
			      f"{vals2[idx2['current']]:>12.6f}    {vals2[idx2['peek_2']]:>12.6f}   {vals2[idx2['peek_7']]:>12.6f}")
	except StopIteration:
		print("End of stream.")
	finally:
		src1.close()
		src2.close()


if __name__ == "__main__":
	main()
