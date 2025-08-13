# `processors/` — Per-sample logic (no return values)

Processors read named inputs and write named outputs into a shared **slot bank**.
Names are compiled once to indices; the hot loop uses list indexing only.

- **No returns:** `update()` writes into the slot bank and returns `None`.
- **Dependencies:** `requires()` / `provides()` declare slot usage.
- **Ordering:** The builder compiles a `SlotBank` and topologically orders processors so all requirements are met exactly once.
- **Conventions:** The orchestrator seeds at least `"current"`. Pivot transforms write `"transformed"` (conventional, not reserved).

For prefill passes on derived buffers, use `HistoryView`, which offers `peek(k)` semantics compatible with `SampleBuffer` (`peek(0)` is newest, `peek(n)` walks back in time).

## Public surface

```python
from nailon.processors import Processor, SlotBank, compile_slots, HistoryView
````

## Concepts

### Slot bank

A compact container for per-tick values.

* Built once with an **ordered tuple of names**.
* Exposes `values: list` and `index: dict[str,int]`.
* Processors never touch names at runtime; they only index into `values`.

### Slot compiler

Build-time step that:

* Validates that each `requires()` is satisfied by exactly one writer (a processor or an orchestrator seed).
* Rejects duplicate writers (conflict) and missing writers (missing field).
* Produces a `SlotBank` and a **topologically ordered** list of processors.

### Processor interface

```python
class Processor:
	def requires(self) -> tuple[str, ...]: ...
	def provides(self) -> tuple[str, ...]: ...
	def slot_types(self) -> dict[str, str]: ...  # optional, build-time only
	def bind(self, *, buffer, slots) -> None: ...  # name→index compilation
	def update(self) -> None: ...  # hot loop; no returns
```

### HistoryView

Read-only adapter used during **prefill** for downstream rings:

* Constructed from an oldest→newest list.
* `peek(k)` matches buffer semantics; out-of-bounds is a fatal invariant.

## Minimal example

```python
from nailon.processors import Processor, compile_slots

class Mean2(Processor):
	def requires(self): return ("current", "prev")
	def provides(self): return ("m2",)
	def bind(self, *, buffer, slots):
		self._v = slots.values
		self._i_cur, self._i_prev = (slots.index[n] for n in self.requires())
		self._i_out, = (slots.index[n] for n in self.provides())
	def update(self):
		self._v[self._i_out] = 0.5 * (self._v[self._i_cur] + self._v[self._i_prev])

# Build-time
slots, ordered = compile_slots(
	processors=(Mean2(),),
	seeds=("current", "prev"),
)

# Runtime (per tick; orchestrator pseudocode)
vals = slots.values
vals[slots.index["current"]] = 0.1
vals[slots.index["prev"]]    = 0.05
for p in ordered:
	p.update()
# vals[slots.index["m2"]] now holds the result
```

## Gotchas

* **Exactly one writer per slot.** If two processors (or a seed and a processor) provide the same name, the compiler raises a config conflict.
* **No returns, no runtime checks.** All validation happens at build-time; `update()` is branch-free except for algorithmic needs.
* **Buffer access is optional.** Most processors should consume slots; taps/transformers that need history can read the buffer after `bind()`.

## Prefill flows (derived buffers)

When prebuilding the history for a pivoted ring:

* Orchestrator feeds processors with a `HistoryView` instead of a live buffer.
* Processors write their outputs to the slot bank as usual.
* The coordinator collects the prebuilt values to **seed** the downstream ring before the first hop.

```python
from nailon.processors import HistoryView
hist = HistoryView(seed_values_oldest_to_newest)
# call ordered processors with this view during prefill
```
