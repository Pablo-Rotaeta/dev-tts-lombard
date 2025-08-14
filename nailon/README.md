# Nailon2

Nailon2 is a framework for incremental, real-time, sample-by-sample audio processing,
designed to support interactional and human-like signal analysis.

It draws on principles from stream-oriented algorithm design
(e.g. Knuth-style incrementality) and
deliberately avoids traditional offline batch paradigms.

This is the root of the Nailon2 codebase.
All logic is organised into functional **components**,
each responsible for a specific part of the pipeline
(e.g. buffering, source input, signal processing).
These components are designed for **modular deployment**,
and align with a declarative, microservice-style runtime.

## Architectural principles

- **Encapsulation first**
Each component is minimal, explicit, and independent.
No shared state; no implicit dependencies.

- **Declarative execution**
Components are configured via static `ProcessingConfig` objects.
No imperative control logic is embedded;
execution is externally orchestrated.

- **Microservice compatibility**
All components can be run in isolation.
They are designed to support distribution over MQTT or similar event layers.

- **Strict structure, minimal tooling**
The system has no external build tools or virtualenv requirements.
A plain Python runtime (or container) is sufficient.

- **Runtime clarity**
All casting, conversion, and internal logic is explicit.
No magic, metaprogramming, or reflection.

## Quick run

The test file `nailon/assets/test-signal.wav` is generated using:

```bash
cd NAILONROOT
docker run --rm -it -v "$PWD":/code/nailon  -w /code -e PYTHONPATH=/code python:3.12 python nailon/scripts/generate_to_wav.py nailon/assets/test-signal.wav
```

To run a demo using a prebuilt Python container
(assuming the WAV file exists):

```bash
docker run --rm -it \
  -v "$PWD":/code/nailon -w /code \
  -e PYTHONPATH=/code python:3.12 \
  python nailon/demos/configs_config.py
```

To run the test suite:

```bash
docker run --rm -it \
  -v "$PWD":/code/nailon -w /code \
  -e PYTHONPATH=/code python:3.12 \
  bash -c "pip install pytest && pytest nailon/tests/"
```

## Component structure

All core functionality is grouped by component.
Each component is a standalone Python package under `nailon/`.

```
nailon/
├── configs/        # Runtime configuration (ProcessingConfig and sub-configs)
├── sources/        # Sample input sources (file, live, generated)
├── buffers/        # Buffering and frame storage
├── processors/     # Signal processing and feature tracking
├── visualisers/    # Optional visualisation hooks (plotting, views)
├── adaptors/       # Bridge layers between pull sources and consumers
├── benchmarks/     # Benchmark stubs and performance tools
├── demos/          # Scripted usage examples
├── scripts/        # Ad hoc dev scripts
├── tests/          # Component-specific test code
```

Each component defines:

- A clearly typed config interface
- A minimal runtime API
- Optional demo and test stubs

## Dtype handling

All casting, buffer format, and external encoding subtype logic is declaratively resolved.
Each component specifies only **what role it is fulfilling** (`input`, `processing`, or `output`) and uses:

```python
cfg.resolve(dtype, backend, key)
```

This resolver is available as part of every `ProcessingConfig`.

### Example:

```python
cfg.resolve("i16", "array", "typecode")   # → 'h'
cfg.resolve("f64", "array", "cast")(-1.23)  # → -1.23 as float64
```

### Supported backends:
- `array` — Python's built-in `array.array`
- `numpy` — NumPy ndarray backend
- `soundfile` — Subtype string for file I/O

### Supported dtypes:
- `i8`, `i16`, `i32` — Integer PCM formats
- `f32`, `f64` — Floating-point formats

### Notes:

- The `.resolve(...)` interface replaces all legacy implicit dtype logic.
- No component should import `dtypes.py` directly.
- `cfg.resolved_info[...]` is retained for transition only and will be deprecated.

## Orchestrator contract

The orchestrator is the only place that coordinates configuration, bootstrap, and per-tick execution. Components remain declarative and stateless with respect to control flow.

### Responsibilities

Build time (startup)

- Construct rings and banks
	- Head ring uses `prefill='mirror'` and pulls `size+1` real samples to fabricate a symmetric fake history.
	- Pivoted rings use `prefill='external'` and are **seeded by the orchestrator** (no pulls during prefill).
- Enforce size constraints
	- At each pivot: `downstream.size ≤ upstream.size`, else raise `ConfigError("CONFIG/CONFLICT")` with context.
- Compile slot banks and order processors
	- Collect seeds (at minimum `"current"`, often `"prev"`), merge with each processor’s `requires()`/`provides()`.
	- Run the compiler to get a `SlotBank` and a topological processor order. Duplicate writers or missing providers raise `ConfigError`.
- Prefill for pivots (transform-specific, history-only)
	- Take an upstream **history snapshot** (oldest→newest), then select the last `N_out` where `N_out = downstream.size`.
	- Wrap that slice in a `HistoryView` and call the transform’s `prefill_from_history(history_view, slots)` to compute the downstream fake history and advance internal state.
	- Seed the downstream ring with the returned history using external seeding (no future values; do not peek past the pivot point).

Runtime (hot loop)

- For each bank (stage) per tick
	- Set `slots["current"] = ring.peek(0)` before running processors.
	- Call processors in the compiled order. Processors **do not return**; they read from and write to the slot bank only.
- Pivot between stages
	- Read the transform’s output slot (convention `"transformed"` unless you configure another name).
	- The downstream ring is backed by a `CallbackSource`; when it calls `pull()`, return the transform’s value for this tick.
	- Set the downstream bank’s `"current"` accordingly and run its processors.
- Publishing
	- Choose gating/downsampling policy here. Processors always emit into slots; they never self-gate.

Error contract

- Build-time failures (validation, graph, size policy) → raise `ConfigError` with `component`, `field`, `value`, and `context` filled. The object’s `to_wire()` is two-tier-TOML compatible for MQTT.
- Hot-loop invariant violations (e.g., using a closed source, calling `peek` before the first hop) → raise `InvariantError`. The runner publishes once and exits; no attempts to continue.

Async/MQTT note

- Orchestrators remain synchronous. If you need MQTT feedback or control, inject a lightweight event sink at build time; forward on a separate async task outside the hot loop.

### Terms

- **Ring**: a `SampleBuffer` (`RingBuffer`) with either `prefill='mirror'` (head) or `prefill='external'` (pivoted).
- **Bank**: a `SlotBank` plus an ordered list of processors bound to a specific ring.
- **Pivot**: transition point from one ring/bank to the next via a transform’s output slot (default `"transformed"`).

### Bootstrap and one tick (ASCII)

Head (mirror) → Bank A → Pivot → Bank B

```

```
 Source ──pull──▶ Ring A (mirror prefill done)
                      ▲             │
                      │             ▼ peek(0) each tick
                   snapshot      seed slots["current"]
```

Bank A processors (ordered) write slots (no returns)
└── transform writes slots\["transformed"]

CallbackSource(next\_fn = slots\["transformed"])
│
└─pull──▶ Ring B (external; preseeded from A’s history)
│
▼
Bank B processors (ordered)

```

### Minimal pivot checklist

- Check `downstream.size ≤ upstream.size` at build time.
- Build `SlotBank` and order processors (no duplicate writers).
- Prefill downstream with **history-only** values via `prefill_from_history(...)`.
- Use a `CallbackSource` to feed the downstream ring at runtime from the transform’s output slot.
- Seed `"current"` at each bank before calling `update()` on processors.
- Choose and implement a publish policy outside the hot loop.
```

## Status

Nailon2 is actively developed.

The current focus is on:

- Finalising component boundaries
- Locking down declarative config semantics
- Ensuring stateless runtime compatibility for container/microservice deployment

The repository will be restructured into production form once
the core architecture is stabilised.
