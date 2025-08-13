# nailon/tests/test_processors_compiler.py
"""
Tests: slot compiler (writers, requirements, ordering).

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

if __name__ == "__main__":
	test_duplicate_writers_rejected()
	test_missing_provider_rejected()
	test_topological_ordering()
	print("OK: slot compiler writers/requirements/ordering")
