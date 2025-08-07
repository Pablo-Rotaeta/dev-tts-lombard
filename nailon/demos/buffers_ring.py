"""
Demo: RingBuffer sample evolution with hop and dual-inverted prefill.

This script instantiates a RingBuffer, fills it using dual-axis inverted
bootstrap prefill, and then performs sample-wise updates using a dummy
AudioProvider source. After each `hop()`, it prints:

- The five most recent samples (peeked)
- The sample that was removed
- The sample that was just added

Intended for:
- Manual inspection of ring buffer behaviour
- Verifying correct offset logic in `peek()`
- Debugging stream progression and overwrite logic
"""

from nailon.buffers.ring import RingBuffer
from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.sources.generated import GeneratedSource


def demo():
	"""Visualise buffer contents as they evolve during streaming."""
	cfg = ProcessingConfig(
		sample=SampleConfig(
			rate=16000,
			input_dtype="i16",
			output_dtype="f64",
		),
		source=SourceConfig(
			signal="sine",
			freq=440.0,
			amplitude=10000,
			max_samples=32,
		),
		buffer=BufferConfig(
			size=8,
			processing_dtype="f64",
			backend="array",
		),
	)

	# Use a GeneratedSource to simulate audio input
	source = GeneratedSource(cfg)
	buffer = RingBuffer(cfg, source)

	print("🎧 RingBuffer state after each hop():")
	print("     peek(0:5)        |  removed   |   added")
	print("──────────────────────────────────────────────────")

	try:
		for i in range(20):
			buffer.hop()
			peeked = [f"{buffer.peek(k):7.1f}" for k in range(5)]
			print(
				f"[{i:02}] {peeked} | {buffer.removed():>8.1f} | {buffer.added():>8.1f}"
			)
	except StopIteration:
		print("🔚 End of audio stream.")

	source.close()


# ── CLI entrypoint ─────────────────────────────────────────────
if __name__ == "__main__":
	demo()
