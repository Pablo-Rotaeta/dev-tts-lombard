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
