"""
Test: Peek processor (power-of-two & non-power-of-two buffer sizes).

Verifies:
	- Provides expected slot names ("peek_<k>")
	- history_depth_hint matches max(offset)+1
	- Values written by Peek match RingBuffer.peek(k) after each hop
	- Covers both mask (size=8) and modulo (size=10) index paths

Style:
	Standalone script (no framework). Run as:
		python -m nailon.tests.processors.test_peek
	or:
		python nailon/tests/processors/test_peek.py
"""

from math import isclose

from nailon.processors.peek import Peek
from nailon.processors import compile_slots
from nailon.buffers.ring import RingBuffer
from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.sources.generated import GeneratedSource


def _run_case(buf_size: int, offsets: tuple[int, ...], steps: int = 6) -> None:
	# ── Build config and wire source→buffer ─────────────────────────────────
	cfg = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=10000, max_samples=1024),
		buffer=BufferConfig(size=buf_size, backend="array", processing_dtype="f64"),
	)
	src = GeneratedSource(cfg)
	buf = RingBuffer(cfg, src)

	# ── Processor under test ────────────────────────────────────────────────
	p = Peek(offsets)

	# Slot compilation (Peek has no requires; only provides)
	slots, ordered = compile_slots(processors=(p,), seeds=())
	assert ordered == [p], "Single processor should be ordered alone"

	# Sanity on provided names and hint
	expected_names = tuple(f"peek_{k}" for k in offsets)
	assert p.provides() == expected_names, "Provided slot names must match offsets"
	if offsets:
		assert p.history_depth_hint() == max(offsets) + 1
	else:
		assert p.history_depth_hint() == 0

	# Bind once
	for proc in ordered:
		proc.bind(buffer=buf, slots=slots)

	# ── Run a few hops; Peek after each hop must match buf.peek(k) ─────────
	vals = slots.values
	idx = slots.index
	for _ in range(steps):
		buf.hop()
		for proc in ordered:
			proc.update()
		for k in offsets:
			got = vals[idx[f"peek_{k}"]]
			ref = buf.peek(k)
			# Values are exact from array('d'), but keep a tolerance for safety
			assert isclose(got, ref, rel_tol=0.0, abs_tol=1e-12), f"peek_{k}: got {got}, ref {ref}"

	src.close()


def test_peek_power_of_two():
	"""Mask path: size=8; cover head, mid, tail offsets."""
	_run_case(buf_size=8, offsets=(0, 1, 3, 7))


def test_peek_non_power_of_two():
	"""Modulo path: size=10; cover head, mid, near-tail offsets."""
	_run_case(buf_size=10, offsets=(0, 2, 5, 9))


if __name__ == "__main__":
	test_peek_power_of_two()
	test_peek_non_power_of_two()
	print("OK: Peek processor (mask & modulo paths)")
