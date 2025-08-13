# `processors/` — Per-sample logic (no return values)

Processors read named inputs and write named outputs into a shared **slot bank**.
Names are compiled once to indices; the hot loop uses list indexing only.

- **No returns:** `update()` writes into the slot bank and returns `None`.
- **Dependencies:** `requires()` / `provides()` declare slot usage.
- **Ordering:** The builder compiles a `SlotBank` and topologically orders processors so all requirements are met exactly once.
- **Conventions:** Orchestrator seeds at least `"current"`. Pivot transforms write `"transformed"`.

For prefill passes on derived buffers, use `HistoryView`, which offers `peek(k)` semantics compatible with `SampleBuffer`.
