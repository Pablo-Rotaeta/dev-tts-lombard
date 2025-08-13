"""
Test: RingBuffer — Prefill and hop correctness.

This test verifies:
- Dual-inverted prefill uses the first N+1 real samples
  and preloads [-x_N, -x_{N-1}, ..., -x_1] (no duplicate of x_0)
- First hop inserts x_0 and removes -x_N
- Subsequent hops insert x_k and remove -x_{N-k} for k < N
- added(), removed(), peek(0), and snapshot() are consistent
"""

from nailon.buffers.ring import RingBuffer
from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig, InvariantError
from nailon.sources.generated import GeneratedSource


def test_ringbuffer_prefill_and_hop():
	# ── Config: deterministic sine source, small ring buffer ───────────────
	cfg = ProcessingConfig(
		sample=SampleConfig(
			rate=16000,
			input_dtype="i16",
			output_dtype="f64",
		),
		source=SourceConfig(
			type="generated",
			signal="sine",
			freq=440.0,
			amplitude=10000,
			max_samples=64,
		),
		buffer=BufferConfig(
			size=8,
			processing_dtype="f64",
			backend="array",
		),
	)

	# Prepare a reference sequence of the first (N+1) input samples: x_0..x_N
	N = cfg.buffer.size
	ref_gen = GeneratedSource(cfg)
	ref = [ref_gen.pull() for _ in range(N + 1)]  # x_0, x_1, ..., x_N

	# ── Construct buffer with a fresh generator ────────────────────────────
	gen = GeneratedSource(cfg)
	ring = RingBuffer(cfg, gen)

	# Access before first hop should raise (guarded API)
	for fn_name, fn in (("peek", lambda: ring.peek(0)),
	                    ("added", ring.added),
	                    ("removed", ring.removed)):
		try:
			fn()
			raise RuntimeError(f"{fn_name}() before first hop() should raise")
		except InvariantError:
			pass

	# k = 0 (first hop): added = x_0, removed = -x_N
	ring.hop()
	if ring.added() != ref[0]:
		raise ValueError(f"First added should be {ref[0]}, got {ring.added()}")
	if ring.removed() != -ref[N]:
		raise ValueError(f"First removed should be {-ref[N]}, got {ring.removed()}")
	if ring.peek(0) != ref[0]:
		raise ValueError(f"peek(0) after first hop should be {ref[0]}, got {ring.peek(0)}")

	# k = 1..min(3, N-1): added = x_k, removed = -x_{N-k}
	max_k = min(3, N - 1)
	for k in range(1, max_k + 1):
		ring.hop()
		exp_added = ref[k]
		exp_removed = -ref[N - k]
		if ring.added() != exp_added:
			raise ValueError(f"Hop {k}: added should be {exp_added}, got {ring.added()}")
		if ring.removed() != exp_removed:
			raise ValueError(f"Hop {k}: removed should be {exp_removed}, got {ring.removed()}")
		if ring.peek(0) != exp_added:
			raise ValueError(f"Hop {k}: peek(0) should be {exp_added}, got {ring.peek(0)}")

	# Snapshot sanity: last element equals newest sample (peek(0))
	snap = ring.snapshot()
	if snap[-1] != ring.peek(0):
		raise ValueError("Snapshot last element should equal peek(0)")

	# Basic no-throw on a couple more hops (we won’t assert removed math
	# beyond k >= N because removed then transitions to real-sample removals)
	for _ in range(2):
		ring.hop()


if __name__ == "__main__":
	test_ringbuffer_prefill_and_hop()
	print("RingBuffer test passed.")
