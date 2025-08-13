# nailon/tests/processors/test_compiler.py
"""
Tests: slot compiler (writers, requirements, ordering, cycles, seed conflicts).

Standalone: run as a script (no framework).
"""

from nailon.processors import Processor, compile_slots
from nailon.configs.errors import ConfigError


class P(Processor):
	def __init__(self, name, req=(), prov=()):
		self.name = name
		self._req = tuple(req)
		self._prov = tuple(prov)
	def requires(self): return self._req
	def provides(self): return self._prov
	def update(self): pass  # not executed here
	def __repr__(self): return f"P({self.name})"


def test_duplicate_writers_rejected():
	p1 = P("a_writer", prov=("a",))
	p2 = P("a_writer_2", prov=("a",))
	try:
		compile_slots(processors=(p1, p2), seeds=("current",))
		assert False, "duplicate writers must raise"
	except ConfigError:
		pass


def test_missing_provider_rejected():
	p1 = P("needs_x", req=("x",))
	try:
		compile_slots(processors=(p1,), seeds=("current",))
		assert False, "missing provider for 'x' must raise"
	except ConfigError:
		pass


def test_topological_ordering():
	p1 = P("p1", req=("current",), prov=("a",))
	p2 = P("p2", req=("a",),        prov=("b",))
	p3 = P("p3", req=("b",),        prov=("c",))
	slots, ordered = compile_slots(processors=(p3, p2, p1), seeds=("current",))
	# p1 must come before p2, which must come before p3
	order = {obj.name: i for i, obj in enumerate(ordered)}
	assert order["p1"] < order["p2"] < order["p3"], f"bad order: {ordered}"
	# SlotBank contains seeds + provided slots
	for s in ("current", "a", "b", "c"):
		assert s in slots.index, f"slot {s} missing"


def test_cycle_detected():
	# p1 needs 'b' and provides 'a'; p2 needs 'a' and provides 'b' → cycle
	p1 = P("p1", req=("b",), prov=("a",))
	p2 = P("p2", req=("a",), prov=("b",))
	try:
		compile_slots(processors=(p1, p2), seeds=("current",))
		assert False, "cycles must raise ConfigError"
	except ConfigError:
		pass


def test_seed_vs_processor_conflict():
	# If a processor also provides a seeded name (e.g., 'current'), it must raise
	p = P("clobber_seed", req=(), prov=("current",))
	try:
		compile_slots(processors=(p,), seeds=("current", "removed"))
		assert False, "processor providing a seeded name must raise"
	except ConfigError:
		pass


def test_only_seeds_is_ok_and_slotbank_shape():
	# No processors: just seeds produce a valid SlotBank
	slots, ordered = compile_slots(processors=(), seeds=("current", "removed"))
	assert ordered == [], "no processors expected"
	assert set(slots.index.keys()) == {"current", "removed"}
	assert len(slots.values) == 2, "values list must match slot count"


if __name__ == "__main__":
	test_duplicate_writers_rejected()
	test_missing_provider_rejected()
	test_topological_ordering()
	test_cycle_detected()
	test_seed_vs_processor_conflict()
	test_only_seeds_is_ok_and_slotbank_shape()
	print("OK: slot compiler writers/requirements/ordering/cycles/seeds")
