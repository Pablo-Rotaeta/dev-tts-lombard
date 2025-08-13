# nailon/processors/slots.py
"""
SlotBank + build-time slot compiler.

Background
----------
Processors don't return values. They read inputs and write outputs into a shared
per-tick "slot bank". To keep the hot loop fast, we compile slot *names* once to
*integer indices*, and processors then operate via list indexing.

Design choices
--------------
- SlotBank stores:
	- names: tuple[str, ...]  (immutable order for debugging/consistency)
	- index: dict[str, int]   (name → position in values)
	- values: list            (mutable per-tick storage; no runtime validation)
- Compiler runs at build time:
	- Validates that each required slot is provided exactly once (by an
	  orchestrator seed or a single processor).
	- Ensures no duplicate writers (one writer per slot).
	- Topologically orders processors to satisfy dependencies.
- No runtime checks on reads/writes; violations are programmer errors that
  should be caught in tests or by the compiler.

Conventions
-----------
- The orchestrator *must* seed at least "current".
- Transform/pivot processors should *provide* "transformed" by convention.

"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from nailon.configs.errors import ConfigError


@dataclass(frozen=True, slots=True)
class SlotBank:
	"""
	Per-tick slot storage with O(1) name→index lookup.

	Why a dataclass?
		Instances are tiny and constructed once. We keep "values" mutable but
		names/index immutable to prevent accidental shape drift at runtime.
	"""
	names: tuple[str, ...]
	index: dict[str, int]
	values: list

	@classmethod
	def from_names(cls, names: Sequence[str]) -> "SlotBank":
		# Build a stable, duplicate-free name list (compiler already enforces uniqueness;
		# this is defensive to avoid silent aliasing if misused).
		seen: set[str] = set()
		ordered: list[str] = []
		for n in names:
			if n in seen:
				raise ConfigError.conflict(component="SlotCompiler", field="slot", value=n, context={"reason": "duplicate name"})
			seen.add(n)
			ordered.append(n)
		idx = {n: i for i, n in enumerate(ordered)}
		# Initialise with Nones; orchestrator/processors will populate per tick.
		return cls(names=tuple(ordered), index=idx, values=[None] * len(ordered))


# ── Processor protocol notes (import-free) ────────────────────────────────────
# A Processor exposes:
#   requires() -> tuple[str, ...]
#   provides() -> tuple[str, ...]
# Compiler treats processors as opaque objects with those methods.


def compile_slots(*, processors: Sequence[object], seeds: Iterable[str]) -> tuple[SlotBank, list[object]]:
	"""
	Build-time graph check + slot bank creation.

	Inputs:
		- processors: candidate processors (must have requires()/provides()).
		- seeds: slot names pre-populated by the orchestrator (e.g., "current").

	Returns:
		(SlotBank, ordered_processors)

	Validation:
		- Each slot has at most one writer (seeds or exactly one processor).
		- Each required slot is provided by a seed or a processor in the set.
		- The processor dependency graph has no cycles.

	Errors:
		Raises ConfigError with codes:
			- CONFIG/CONFLICT      (duplicate writers, cycle)
			- CONFIG/MISSING_FIELD (missing provider for a required slot)
	"""
	# 1) Collect writers
	writers: dict[str, object | None] = {}   # slot → writer (None for seed)
	seed_set = set(seeds)
	for s in seed_set:
		if s in writers:
			raise ConfigError.conflict(component="SlotCompiler", field="slot", value=s, context={"reason": "duplicate seed"})
		writers[s] = None

	for p in processors:
		if not hasattr(p, "provides") or not callable(getattr(p, "provides")):
			raise ConfigError.type_error(component="SlotCompiler", field="processor.provides", value=repr(p), expected="callable")
		for slot in tuple(p.provides()):
			if slot in writers:
				prev = writers[slot]
				kind = "seed" if prev is None else type(prev).__name__
				raise ConfigError.conflict(
					component="SlotCompiler", field="slot", value=slot,
					context={"reason": "duplicate writer", "existing": kind, "new": type(p).__name__}
				)
			writers[slot] = p

	# 2) Validate requirements coverage
	for p in processors:
		if not hasattr(p, "requires") or not callable(getattr(p, "requires")):
			raise ConfigError.type_error(component="SlotCompiler", field="processor.requires", value=repr(p), expected="callable")
		for slot in tuple(p.requires()):
			if slot not in writers:
				raise ConfigError.missing_field(
					component="SlotCompiler",
					field=f"provider({slot})",
					context={"processor": type(p).__name__},
				)

	# 3) Build dependency graph: edge A→B if B requires a slot written by A
	# Seeds have no node; they satisfy requirements by definition.
	in_deg: dict[object, int] = {p: 0 for p in processors}
	adj: dict[object, list[object]] = {p: [] for p in processors}

	for consumer in processors:
		for slot in consumer.requires():
			writer = writers.get(slot)
			if writer is None:
				continue  # seed
			if writer is consumer:
				continue  # self-dependency is allowed only if not used before write; assume ok
			adj[writer].append(consumer)
			in_deg[consumer] += 1

	# 4) Kahn's algorithm for topo order
	queue = [p for p, d in in_deg.items() if d == 0]
	ordered: list[object] = []
	i = 0
	while i < len(queue):
		p = queue[i]
		i += 1
		ordered.append(p)
		for nb in adj[p]:
			in_deg[nb] -= 1
			if in_deg[nb] == 0:
				queue.append(nb)

	if len(ordered) != len(processors):
		# Find a minimal cycle witness
		cyclic = [type(p).__name__ for p, d in in_deg.items() if d > 0]
		raise ConfigError.conflict(
			component="SlotCompiler",
			field="graph",
			value="cycle",
			context={"processors_in_cycle": cyclic},
		)

	# 5) Build SlotBank names: seeds first (stable order), then providers in topo order
	names: list[str] = list(seed_set)  # order of seeds is not semantically important; orchestrator provides them all
	for p in ordered:
		for s in p.provides():
			names.append(s)

	return SlotBank.from_names(names), ordered
