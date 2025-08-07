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

## Design principles

* **Low latency**:
buffers are small and constant-sized to avoid accumulation delays
* **No mutation**:
buffer state is strictly forward-moving; no rewinding or repositioning
* **Deterministic conversion**:
all dtype casts follow an explicit mapping (via `DTYPE_INFO`)
* **Backend-neutral**:
buffers support multiple storage implementations
(e.g., canonical array.array; numpy is supported but has higher per-sample overhead)

### 🆕 Dual-inverted prefill

To guarantee valid processing from the first frame onward,
all buffers apply a **dual-inverted prefill** strategy during initialisation.

This ensures that:

* `peek(n)` always returns a valid value from step 0,
* all samples in the buffer have defined numeric content before any real audio is inserted.

#### What is dual-inverted prefill?

Dual-inverted prefill initializes the buffer with a time-reversed and sign-inverted copy of
the first N signal samples after the start sample.
The initial sample x₀ at t=0 is treated as the pivot, anchoring the start of real data.

This creates an antisymmetric buffer around the pivot point,
preserving numerical continuity and preventing onset artifacts such as
DC jumps, energy spikes, or derivative pollution — unlike zero-padding.

This gives us a plausible "past history" of the signal,
symmetrical in both time and amplitude, without introducing discontinuities or silence artefacts.

#### Why not zero-padding?

Zero-padding creates a step response when the first real sample is inserted, which pollutes derivative features (e.g. Δ, ΔΔ, energy onset). Dual inversion provides a more neutral and reversible fill.

#### Behaviour

* Prefill reads exactly `buffer_size` samples from the source
* If fewer are available, an exception is raised
* The first real sample is **not reused** — it is considered "already consumed" by prefill
* Bootstrap continues by reinserting the prefilled values in order before normal streaming begins

## Available implementations


* `ring.py`:
Standard ring buffer using Python `array` module.
Optimised for simple audio pipelines and fixed-size processing windows.
numpy backends are available but generally slower for per-sample access.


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
```

## Future directions

Planned extensions include:

* Dynamic buffer resizing (under controlled conditions)
* Timestamp-aware buffering for synchronisation
* Pluggable overflow behaviour (e.g., blocking, skipping)
* Multiple parallel buffers for multi-channel audio

