# `processors/` — Per-sample logic (no return values)

Processors read named inputs and write named outputs into a shared **slot bank**. Names are compiled once to indices; the hot loop uses list indexing only. Processors **do not return** values — `update()` mutates slots and returns `None`.

## Design principles

* **No returns**
  Communication is via slots only. This keeps call-sites uniform and the hot loop branch-free.

* **Compiled names**
  `requires()` / `provides()` are declared once; the builder compiles a `SlotBank` (name→index) and topologically orders processors so all requirements are met exactly once.

* **Tiny, focused processors**
  Prefer small units (e.g., a peek prefetcher, a delta/zero-cross tracker). Internal state is allowed; keep it private and branch-free where possible.

* **Prefill support**
  For derived rings, `HistoryView` provides `peek(k)` semantics over a static history so transforms can precompute downstream state without touching the hot loop.

## Public surface

```python
from nailon.processors import Processor, SlotBank, compile_slots, HistoryView
# and concrete processors:
from nailon.processors.peek  import Peek
from nailon.processors.delta import DeltaStats
```

## SlotBank and compiler

* `SlotBank.from_names(names)` builds `names`, `index`, and pre-sizes `values`.
* `compile_slots(processors=..., seeds=...) -> (SlotBank, ordered_processors)`:

  * Validates: every `requires()` has exactly one provider (seed or a single processor).
  * Validates: each slot has **at most one** writer (conflicts raise `ConfigError("CONFIG/CONFLICT")`).
  * Orders processors to satisfy dependencies.
  * Returns a ready `SlotBank` and the ordered list.

Seeds are names the orchestrator writes **every tick** before calling `update()` (at minimum `"current"`; many processors also benefit from `"prev"`).

## Processor interface

```python
class Processor(ABC):
	def requires(self) -> tuple[str, ...]: ...
	def provides(self) -> tuple[str, ...]: ...
	def slot_types(self) -> dict[str, str]: ...  # optional build-time hints

	def bind(self, *, buffer: SampleBuffer, slots: SlotBank) -> None:
		# Compiles name→index and caches: _buf, _vals, _ridx, _widx
		...

	@abstractmethod
	def update(self) -> None:
		# Read _vals[idx] and/or buffer; write _vals[idx]; return None
		...
```

`bind()` is called once by the orchestrator after compiling slots and before the tight loop. `update()` must be branch-free where possible and must not allocate.

## HistoryView (prefill helper)

A read-only adapter over an “oldest→newest” list used during prefill passes. Semantics match `SampleBuffer.peek(k)` (`peek(0)` is newest). Out-of-bounds raises `InvariantError`. This lets a transform pre-run over upstream synthetic history and seed the next ring’s external history without touching the main loop.

## Provided processors

### `Peek`

Precomputes buffer values at fixed offsets into slots, once per tick. Avoids repeated `peek()` calls and uses direct storage access with a power-of-two optimisation.

* `requires() = ()` (buffer-only reader)
* `provides() = ("peek_<k1>", "peek_<k2>", ...)`
* `history_depth_hint() = max(offsets)+1` (optional builder hint)

### `DeltaStats`

Computes delta/abs-delta and robust sign features using a **sticky effective sign** (zeros adopt the last non-zero sign so zero plateaus don’t mask sign changes). Everything is written into slots; no returns.

* reads: `"current"`, `"prev"`
* writes: `"delta"`, `"abs_delta"`, `"prev_sign"`, `"cur_sign"`, `"sign_change"`, `"zero_crossing"`

The zero-epsilon (`zero_eps`) allows treating very small magnitudes as zero in non-audio signals without destabilising sign logic.

## Orchestrator responsibilities (hot-loop)

1. Build `cfg → source → buffer` (and any derived rings).
2. Do the first `hop()` so history/peek are live.
3. Compile slots and order processors:
   `slots, procs = compile_slots(processors=[...], seeds=("current", "prev", ...))`
4. Seed `"current"` / `"prev"` from the buffer history.
5. Tight loop per tick:

   * Call `p.update()` in the compiled order.
   * Emit/consume downstream values (outside the loop when possible).
   * `buf.hop()`, then rotate seeds (`prev = current; current = buf.peek(0)`).

## Power-of-two rings and peeking

`Peek` detects power-of-two `buffer.size` and uses a bit-mask instead of modulo for index wrap-around. For pipelines that rely heavily on peeking, prefer sizes that are exact powers of two to minimise indexing overhead. The builder can warn when:

* the ring is **larger than required** by the deepest peek; and/or
* the size is close to the next power of two (suggest rounding up).

(Those checks live in the orchestrator/builder, not in processors.)

## Minimal example

```python
from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig
from nailon.sources.generated import GeneratedSource
from nailon.buffers.ring import RingBuffer
from nailon.processors import compile_slots
from nailon.processors.peek  import Peek
from nailon.processors.delta import DeltaStats

cfg  = ProcessingConfig(
	sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
	source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=12000, max_samples=128),
	buffer=BufferConfig(size=8, backend="array", processing_dtype="f64"),
)
src  = GeneratedSource(cfg)
buf  = RingBuffer(cfg, src)
buf.hop()

procs = [Peek((0, 1, 4)), DeltaStats(zero_eps=0.0)]
slots, ordered = compile_slots(processors=procs, seeds=("current", "prev"))

for p in ordered:
	p.bind(buffer=buf, slots=slots)

idx = slots.index
vals = slots.values
vals[idx["current"]] = buf.peek(0)
vals[idx["prev"]]    = buf.peek(1)

for _ in range(10):
	for p in ordered:
		p.update()
	# consume vals[...] here (printing/logging/etc), then advance:
	buf.hop()
	prev = vals[idx["current"]]
	vals[idx["current"]] = buf.peek(0)
	vals[idx["prev"]]    = prev

src.close()
```

## Status

Stable surface:

* `Processor`, `SlotBank`, `compile_slots`, `HistoryView`
* `Peek`, `DeltaStats`

As new processors are added, keep to the same contract: **no returns**, declare slots, bind once, keep the hot loop lean, and document the *why* in code comments.
