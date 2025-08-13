# `buffers/` — Internal sample buffers for Nailon

This directory implements internal buffers used to
store, transform, and access audio samples in the Nailon pipeline.
Buffers mediate between low-level sources and high-level processors, and
handle all format conversion for processing.

## Purpose

Buffers serve two primary functions:

* **Decoupling**:
they absorb variability in sample delivery
(e.g., I/O jitter)
* **Conversion**:
they convert incoming audio to a consistent processing format
(e.g., `float64`)

They operate in a strict pull-based model:
processors request samples as needed, and
the buffer fetches or computes them from its backing source.

## Core assumptions

* Input samples are provided one at a time
(`pull()` interface)
* Internal storage is fixed-size, circular (ring) buffer
* Input values are cast to a configured
`processing_dtype` (`float32` or `float64`)
* All casting behaviour is defined by the
`BufferConfig` and `ProcessingConfig`
* End-of-stream is signalled by `StopIteration` during `hop()`

## Design principles

* **Low latency**:
buffers are small and constant-sized to avoid accumulation delays
* **No mutation**:
buffer state is strictly forward-moving; no rewinding or repositioning
* **Deterministic conversion**:
all dtype casts follow an explicit mapping (via the config resolver)
* **Backend-neutral**:
buffers support multiple storage implementations
(e.g., canonical array.array; numpy is supported but has higher per-sample overhead)

### Dual-inverted prefill

To guarantee valid processing from the first frame onward,
all buffers apply a **dual-inverted prefill** strategy during initialisation.

This ensures that:

* `peek(n)` always returns a valid value from step 0,
* all samples in the buffer have defined numeric content before any real audio is inserted.

#### What is dual-inverted prefill?

Dual-inverted prefill initialises the buffer with a time-reversed and sign-inverted copy of
the first `N` signal samples *after* the initial sample `x₀`, where `N = buffer_size`.
Concretely, the buffer is filled with `[-x_N, -x_{N-1}, …, -x_1]` so that the first real hop
can insert `x₀` without creating onset artefacts.

This creates an antisymmetric buffer around the pivot point,
preserving numerical continuity and preventing onset artefacts such as
DC jumps, energy spikes, or derivative pollution — unlike zero-padding.

This gives us a plausible "past history" of the signal,
symmetrical in both time and amplitude, without introducing discontinuities or silence artefacts.

#### Why not zero-padding?

Zero-padding creates a step response when the first real sample is inserted, which pollutes derivative features (e.g. Δ, ΔΔ, energy onset). Dual inversion provides a more neutral and reversible fill.

#### Behaviour

* Prefill reads exactly `buffer_size + 1` samples from the source: `x₀, x₁, …, x_N`
* The buffer is initialised with `[-x_N, -x_{N-1}, …, -x_1]` (no duplicate of `x₀`)
* The subsequent **bootstrap phase** performs `buffer_size + 1` hops by reinserting `x₀, x₁, …, x_N` in order
  before switching to normal streaming from the source
* On the **first** bootstrap hop: `added = x₀`, `removed = -x_N`
* After the bootstrap phase, all hops pull fresh samples from the source

## Available implementations

* `ring.py`:
Standard ring buffer using Python `array` module.
Optimised for simple audio pipelines and fixed-size processing windows.
NumPy backends are available but generally slower for per-sample access.

## API surface

* `hop()` — advance by one sample (bootstrap until exhausted, then real-time)
* `peek(offset)` — `offset=0` is newest; larger offsets walk back in time
* `added()` — last value written by the most recent hop
* `removed()` — value overwritten by the most recent hop
* `snapshot()` — full buffer from oldest to newest (copy)

## Errors and invariants

* Construction failures raise **`ConfigError`**:
  * unsupported backend
  * source too short for prefill
* Misuse in the hot loop raises **`InvariantError`**:
  * calling `peek()/added()/removed()` before the first hop
  * `peek(offset)` out of bounds
* Normal end-of-stream is signalled by **`StopIteration`** from `hop()`

## Configuration

Buffers are configured via
the `BufferConfig` section of a `ProcessingConfig` object.

Example:

```python
from nailon.configs import ProcessingConfig

cfg = ProcessingConfig(
	buffer=dict(
		size=8,
		processing_dtype="f64",
		backend="array"
	)
)
