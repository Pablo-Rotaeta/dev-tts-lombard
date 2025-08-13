# nailon/demos/buffers_ring.py
"""
Demo: RingBuffer — mirror prefill (head) and external seeding (pivot).

Part 1 (head):
	Build a head ring with mirror prefill over a GeneratedSource, show the
	initial fake history (snapshot), then hop and print peek/removed/added.

Part 2 (pivot):
	Build a downstream ring with prefill='external', seed it from the head
	ring's snapshot, and use a CallbackSource whose next_fn() advances the
	head ring and returns a simple transform of the head's newest sample.
	Runtime remains pull-driven by the downstream ring.
"""

from nailon.buffers.ring import RingBuffer
from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.sources import GeneratedSource, CallbackSource


def part1_head_ring():
	cfg = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=10000, max_samples=64),
		buffer=BufferConfig(size=8, backend="array", processing_dtype="f64", prefill="mirror"),
	)

	src = GeneratedSource(cfg)
	ring = RingBuffer(cfg, src)

	print("== Head ring (mirror prefill) ==")
	print("Initial synthetic history (oldest → newest):")
	print(ring.snapshot())
	print()

	print("After each hop(): peek(0..4), removed, added")
	print("idx  recent[0..4]                 removed      added")

	try:
		for i in range(10):
			ring.hop()  # advance by one real sample
			kmax = min(5, ring.size)
			recent = [f"{ring.peek(k):7.1f}" for k in range(kmax)]
			print(f"{i:02}  {recent!r:<28}  {ring.removed():10.1f}  {ring.added():10.1f}")
	except StopIteration:
		print("End of head stream.")
	finally:
		src.close()

	return cfg, ring  # return to reuse snapshot for pivot seeding


def part2_pivot_ring(head_cfg: ProcessingConfig, head_ring: RingBuffer):
	# Prepare downstream config: external prefill, same size/dtype/backend.
	down_cfg = ProcessingConfig(
		sample=head_cfg.sample,
		source=head_cfg.source,		# not used by CallbackSource, but harmless
		buffer=BufferConfig(size=head_cfg.buffer.size, backend=head_cfg.buffer.backend,
		                    processing_dtype=head_cfg.buffer.processing_dtype, prefill="external"),
	)

	# Seed pivot fake history from the head ring's fake history (snapshot).
	seed = head_ring.snapshot()  # oldest→newest, length == size

	# Build a CallbackSource that *drives* the head ring and returns a transform.
	# For the demo we use identity (no gain) so comparisons are simpler.
	def next_fn():
		# advance head, then emit newest head sample
		head_ring.hop()
		return head_ring.peek(0)  # already in processing dtype

	def done_fn():
		# downstream ends when head source ends (head_ring.hop() would StopIteration)
		return False  # rely on StopIteration propagation from next_fn()

	cb_src = CallbackSource(down_cfg, next_fn=next_fn, done_fn=done_fn)

	down_ring = RingBuffer(down_cfg, cb_src, seed_history=seed)

	print("\n== Pivot ring (external prefill + CallbackSource) ==")
	print("Seeded synthetic history (oldest → newest):")
	print(down_ring.snapshot())
	print()

	print("After each hop(): peek(0..4), removed, added")
	print("idx  recent[0..4]                 removed      added")

	try:
		for i in range(10):
			down_ring.hop()  # this triggers next_fn() → head_ring.hop() inside
			kmax = min(5, down_ring.size)
			recent = [f"{down_ring.peek(k):7.1f}" for k in range(kmax)]
			print(f"{i:02}  {recent!r:<28}  {down_ring.removed():10.1f}  {down_ring.added():10.1f}")
	except StopIteration:
		print("End of pivot stream.")
	finally:
		cb_src.close()

def main():
	head_cfg, head_ring = part1_head_ring()
	part2_pivot_ring(head_cfg, head_ring)

if __name__ == "__main__":
	main()
