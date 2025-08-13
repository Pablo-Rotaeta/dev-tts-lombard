"""
Demo: RingBuffer sample evolution with hop and dual-inverted prefill.

This script builds a ProcessingConfig, wires a GeneratedSource into a RingBuffer,
shows the prefilled (synthetic) history, then advances the stream one sample at a time.

After each hop():
	- prints the five most recent samples via peek(0..4)
	- prints the sample removed and the sample added

Use this to sanity-check:
	- dual-inverted prefill (initial snapshot)
	- peek() offset logic
	- added()/removed() tracking
"""

from nailon.buffers.ring import RingBuffer
from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.sources.generated import GeneratedSource


def demo() -> None:
	# Build a small, readable configuration
	cfg = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=10000, max_samples=32),
		buffer=BufferConfig(size=8, backend="array", processing_dtype="f64"),
	)

	# Wire components (GeneratedSource → RingBuffer)
	src = GeneratedSource(cfg)
	buf = RingBuffer(cfg, src)

	# Show the synthetic history created by dual-inverted prefill (before any real hop)
	print("Initial synthetic history (oldest → newest):")
	print(buf.snapshot())
	print()

	print("After each hop(): peek(0..4), removed, added")
	print("idx  recent[0..4]                 removed      added")

	try:
		for i in range(20):
			buf.hop()  # advance by one real sample

			# show up to 5 most-recent samples; fewer if buffer is smaller
			kmax = min(5, buf.size)
			recent = [f"{buf.peek(k):7.1f}" for k in range(kmax)]
			print(f"{i:02}   {recent!r:<28}  {buf.removed():>8.1f}  {buf.added():>8.1f}")

	except StopIteration:
		print("End of input stream.")

	finally:
		src.close()


if __name__ == "__main__":
	demo()
