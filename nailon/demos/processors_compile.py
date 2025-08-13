# nailon/demos/processors_compile.py
"""
Demo: Compile SlotBank and order processors (build-time only).

What this shows
---------------
- How processors declare dependencies via requires()/provides()
- How the compiler validates single-writer semantics and topo-orders processors
- The resulting SlotBank names/index and how you'd use them at runtime

Notes
-----
- No binding to buffers and no hot-loop .update() calls here — this is the
  orchestrator's build-time phase only.
- We keep the seed set minimal and deterministic: ('current',).
"""

from nailon.processors import Processor, compile_slots
from nailon.configs.errors import ConfigError


# ── Toy processors (no returns; no runtime work in this demo) ────────────────

class AbsVal(Processor):
	"""Compute absolute value of 'current' into slot 'abs'."""
	def requires(self): return ("current",)
	def provides(self): return ("abs",)
	def update(self): pass  # not used here

class OverThreshold(Processor):
	"""Boolean flag: 'abs' > T → 'loud'."""
	def __init__(self, T: float = 5000.0): self.T = T
	def requires(self): return ("abs",)
	def provides(self): return ("loud",)
	def update(self): pass  # not used here

class GateFlag(Processor):
	"""Copy 'loud' to a conventional 'flag' slot (example of chaining)."""
	def requires(self): return ("loud",)
	def provides(self): return ("flag",)
	def update(self): pass  # not used here


# ── Expected failure examples ────────────────────────────────────────────────

class DuplicateAbs(Processor):
	"""Writes 'abs' too (conflicts with AbsVal)."""
	def requires(self): return ("current",)
	def provides(self): return ("abs",)
	def update(self): pass

class NeedsMissing(Processor):
	"""Requires a slot nobody provides (compiler must reject)."""
	def requires(self): return ("nonexistent",)
	def provides(self): return ("noop",)
	def update(self): pass


# ── Demo helpers ────────────────────────────────────────────────────────────

def happy_path() -> None:
	print("== Happy path: compile with seed 'current' ==")
	procs = [GateFlag(), OverThreshold(T=8000.0), AbsVal()]
	seeds = ("current",)  # orchestrator will populate this each tick

	slots, ordered = compile_slots(processors=procs, seeds=seeds)

	print("SlotBank names:", slots.names)
	print("SlotBank index:", slots.index)
	print("Processor order:", [type(p).__name__ for p in ordered])
	print("Explanation:")
	print("  - 'current' is seeded by the orchestrator")
	print("  - AbsVal reads 'current' and writes 'abs'")
	print("  - OverThreshold reads 'abs' and writes 'loud'")
	print("  - GateFlag reads 'loud' and writes 'flag'")
	print()


def duplicate_writer_failure() -> None:
	print("== Expected failure: duplicate writer for 'abs' ==")
	try:
		compile_slots(
			processors=[AbsVal(), DuplicateAbs()],
			seeds=("current",),
		)
		print("ERROR: duplicate writers should have raised")
	except ConfigError as e:
		print("ok:", e)
	print()


def missing_provider_failure() -> None:
	print("== Expected failure: missing provider for 'nonexistent' ==")
	try:
		compile_slots(
			processors=[NeedsMissing()],
			seeds=("current",),
		)
		print("ERROR: missing provider should have raised")
	except ConfigError as e:
		print("ok:", e)
	print()


def main() -> None:
	happy_path()
	duplicate_writer_failure()
	missing_provider_failure()


if __name__ == "__main__":
	main()
