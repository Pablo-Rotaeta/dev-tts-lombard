# nailon/tests/buffers/test_ring.py
"""
Tests: RingBuffer mirror prefill and external seeding + CallbackSource.

Covers:
	- Guard behaviour: peek/added/removed raise InvariantError pre-hop
	- Mirror prefill math: first added = x0; first removed = -xN
	- External seeding: seed_history length, guarded API, first hop flips guards
	- CallbackSource-driven pivot: downstream added equals head newest
	- Misuse cases: wrong seed length, seed with mirror, missing seed for external
"""

from nailon.buffers.ring import RingBuffer
from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.configs.errors import ConfigError, InvariantError
from nailon.sources import GeneratedSource, CallbackSource


def test_mirror_prefill_and_first_hops():
	# Deterministic sine source, small ring
	cfg = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=10000, max_samples=64),
		buffer=BufferConfig(size=8, processing_dtype="f64", backend="array", prefill="mirror"),
	)

	# Reference sequence x0..xN for assertions
	N = cfg.buffer.size
	ref_gen = GeneratedSource(cfg)
	ref = [ref_gen.pull() for _ in range(N + 1)]  # x0..xN

	gen = GeneratedSource(cfg)
	ring = RingBuffer(cfg, gen)

	# Pre-hop guards
	for name, fn in (("peek", lambda: ring.peek(0)), ("added", ring.added), ("removed", ring.removed)):
		try:
			fn()
			assert False, f"{name}() before first hop() must raise"
		except InvariantError:
			pass

	# First real hop: added = x0; removed = -xN
	ring.hop()
	assert ring.added() == ref[0], f"first added should be {ref[0]}, got {ring.added()}"
	assert ring.removed() == -ref[N], f"first removed should be {-ref[N]}, got {ring.removed()}"
	assert ring.peek(0) == ref[0], f"peek(0) should be {ref[0]}, got {ring.peek(0)}"

	# A couple more hops to sanity-check rolling behaviour
	for k in range(1, min(3, N - 1) + 1):
		ring.hop()
		assert ring.added() == ref[k], f"hop {k}: added mismatch"
		assert ring.removed() == -ref[N - k], f"hop {k}: removed mismatch"
		assert ring.peek(0) == ref[k], f"hop {k}: peek(0) mismatch"


def test_external_seed_with_callback_identity_transform():
	# Head ring (mirror) to provide seed and upstream drive
	head_cfg = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=10000, max_samples=64),
		buffer=BufferConfig(size=8, processing_dtype="f64", backend="array", prefill="mirror"),
	)
	head_src = GeneratedSource(head_cfg)
	head_ring = RingBuffer(head_cfg, head_src)

	seed = head_ring.snapshot()  # fake history (oldest→newest)

	# Downstream config with external prefill
	down_cfg = ProcessingConfig(
		sample=head_cfg.sample,
		source=head_cfg.source,
		buffer=BufferConfig(size=head_cfg.buffer.size, processing_dtype="f64", backend="array", prefill="external"),
	)

	# CallbackSource that advances head and returns head newest (identity transform)
	def next_fn():
		head_ring.hop()
		return head_ring.peek(0)

	cb = CallbackSource(down_cfg, next_fn=next_fn)

	down_ring = RingBuffer(down_cfg, cb, seed_history=seed)

	# Pre-hop guards active until first hop
	for name, fn in (("peek", lambda: down_ring.peek(0)), ("added", down_ring.added), ("removed", down_ring.removed)):
		try:
			fn()
			assert False, f"{name}() before first hop() must raise (external path)"
		except InvariantError:
			pass

	# First downstream hop triggers head hop and writes transformed newest
	down_ring.hop()
	assert abs(down_ring.added() - head_ring.peek(0)) < 1e-12, "pivot added must equal head newest (identity)"
	assert abs(down_ring.peek(0) - head_ring.peek(0)) < 1e-12, "pivot peek(0) must equal head newest"

	# Two more hops for good measure
	for _ in range(2):
		down_ring.hop()
		assert abs(down_ring.peek(0) - head_ring.peek(0)) < 1e-12

	# Close upstream source (idempotent); downstream is callback-only
	head_src.close()
	cb.close()


def test_misuse_cases():
	# Wrong seed length
	cfg_ext = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=10000, max_samples=16),
		buffer=BufferConfig(size=8, processing_dtype="f64", backend="array", prefill="external"),
	)
	cb = CallbackSource(cfg_ext, next_fn=lambda: 0)
	try:
		RingBuffer(cfg_ext, cb, seed_history=[0.0] * 7)  # length 7, expect 8
		assert False, "wrong seed length must raise ConfigError"
	except ConfigError:
		pass

	# seed_history passed to mirror
	cfg_mirror = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=10000, max_samples=16),
		buffer=BufferConfig(size=8, processing_dtype="f64", backend="array", prefill="mirror"),
	)
	src = GeneratedSource(cfg_mirror)
	try:
		RingBuffer(cfg_mirror, src, seed_history=[0.0] * 8)
		assert False, "seed_history with mirror prefill must raise ConfigError"
	except ConfigError:
		pass
	finally:
		src.close()

	# external without seed
	try:
		RingBuffer(cfg_ext, cb)  # missing seed_history
		assert False, "external prefill without seed_history must raise ConfigError"
	except ConfigError:
		pass

	cb.close()


if __name__ == "__main__":
	test_mirror_prefill_and_first_hops()
	test_external_seed_with_callback_identity_transform()
	test_misuse_cases()
	print("OK: RingBuffer mirror/external, guards, callback, and misuse cases")
