# `configs/` — Declarative configuration model (build-time only)

This package defines the configuration surface for Nailon components. It is used to **construct pipelines from declarative (TOML) configs distributed over MQTT**. Configs are created once at startup, validated once, and then treated as immutable during runtime. No config code runs in the hot loop.

Exposed in one import:

```python
from nailon.configs import (
  ProcessingConfig, SampleConfig, SourceConfig, BufferConfig, FeatureConfig,
  WindowSizes, resolve_dtype_info,
)
````

## Design principles

* **Keyword-only construction**
  All config classes are keyword-only. Positional arguments are not accepted. This keeps call-sites explicit and resilient to future changes.

* **Immutable semantics**
  Configs are frozen (or treated as such) and often use `__slots__` to keep objects compact. No mutation during processing.

* **One-time validation**
  Validation happens at construction (build-time). The processing loop contains **no** config checks. (A dedicated `ConfigError` is planned; until then, code may raise `ValueError`.)

* **No runtime dependencies**
  Configs use only the standard library. Backend specifics (e.g., NumPy dtypes) are resolved lazily via the helper `resolve_dtype_info`.

* **Separation of concerns**
  Configs declare intent. Size/compatibility checks that require knowledge of two components (e.g., “window size fits buffer size”) are performed by the **builder/coordinator** at startup, not inside the config classes.

* **Microservice-friendly**
  Matches the two-tier TOML → MQTT model: a service listens for its declarative config, builds a pipeline, and reports errors/results back over MQTT.

## Public surface

* `SampleConfig` — nominal tick rate and I/O dtype labels.
* `SourceConfig` — input source selection and parameters (file/generated, etc.).
* `BufferConfig` — ring buffer size, backend, and processing dtype.
* `FeatureConfig` — windowed-feature parameters.
* `ProcessingConfig` — aggregation of the above; also exposes `.resolve(...)` for dtype mapping.
* `WindowSizes` — shared alias `Tuple[int, ...]` for window length tuples.
* `resolve_dtype_info` — function to obtain backend-specific casting/dtype/typecode.

All are re-exported via `nailon.configs`.

## Quick start

```python
from nailon.configs import (
  ProcessingConfig, SampleConfig, SourceConfig, BufferConfig, FeatureConfig
)

sample  = SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64")
source  = SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=10000, max_samples=64000)
buffer  = BufferConfig(size=1024, backend="array", processing_dtype="f64")
features = FeatureConfig(window_sizes=(256, 512, 1024))  # tuple-only; empty () is allowed

cfg = ProcessingConfig(sample=sample, source=source, buffer=buffer, features=features)

# dtype helper (also available directly as `resolve_dtype_info`)
cast_i16_to_proc = cfg.resolve(dtype="i16", backend=cfg.buffer.backend, key="cast")
```

**Notes**

* All constructors are **keyword-only**.
* `FeatureConfig.window_sizes` is a **tuple** (not a list). Empty `()` means “no windowed features”; any processor that requires at least one window should validate that at build-time.
* Buffer normalisation/scaling happens inside the buffer; processors see values in the **processing dtype**.

## From TOML (builder hint)

TOML arrays arrive in Python as lists; convert to tuples explicitly at the boundary:

```python
# Example adapter (build-time only)
def make_feature_config_from_toml(t):
    raw = t.get("window_sizes", [])            # list from TOML
    return FeatureConfig(window_sizes=tuple(raw))
```

Keep this conversion outside `FeatureConfig` so the class contract is unambiguous (“tuple in, tuple stored”).

## Coordination and validation (build-time)

Some checks require knowledge of multiple components. Perform them once when wiring the chain:

```python
from nailon.configs import FeatureConfig, BufferConfig

def validate_windows_vs_buffer(features: FeatureConfig, buffer: BufferConfig) -> None:
    ws = features.window_sizes
    if not ws:
        return  # "no windowed features" is a valid configuration
    too_large = [w for w in ws if w > buffer.size]
    if too_large:
        raise ValueError(f"window_sizes {too_large} exceed buffer size {buffer.size}")
```

(Planned: raise a structured `ConfigError` that can be serialised onto MQTT.)

## ProcessingConfig and dtype resolution

`ProcessingConfig` aggregates sub-configs and provides a single point to resolve dtype metadata:

```python
# get a NumPy dtype or a casting function, depending on `key`
np_dtype = cfg.resolve(dtype="f64", backend="numpy", key="dtype")
to_proc  = cfg.resolve(dtype=cfg.sample.input_dtype, backend=cfg.buffer.backend, key="cast")
```

Resolution is **lazy**; no backend imports are performed unless requested.

## FeatureConfig in detail

* **Type**: `window_sizes: WindowSizes` where `WindowSizes = Tuple[int, ...]`.
* **Tuple-only**: callers must pass a tuple; lists are rejected to keep contracts explicit at build-time.
* **Empty allowed**: `()` means “no windowed features” (the builder or processor may enforce non-empty when required).
* **One-time validation**: values must be positive integers; order is not enforced by default (a policy we can enable later).

Got it—and noted on the bars/decorations. I’ll stick to your style.

Here’s a tiny, low-churn addition you can drop into the README (fits what we implemented, no fluff):

## Validation and errors

All configs validate **once at construction** (build-time). Typical failures raise `ValueError` for now; a structured `ConfigError` is planned and will be serialisable on MQTT.

Guarantees:
- Constructors are **keyword-only** (positional args rejected).
- Values are checked for type/shape and basic constraints (e.g., `rate > 0`, supported dtype labels).
- Cross-component checks (e.g., “window ≤ buffer size”) are done by the **builder**.

Example (expected failure):

```python
from nailon.configs import SampleConfig
SampleConfig(rate=0)  # ValueError: SampleConfig.rate must be a positive int
````

## Examples and tests

Demos live in `nailon/demos/` and illustrate config usage:

* `sample_config.py`, `source_config.py`, `configs_config.py`

Lightweight tests live in `nailon/tests/` and can be run as scripts:

* `test_sample_config.py`, `test_source_config.py`, `test_configs_validation.py`

```

## Gotchas

* **Positional arguments are rejected** for all configs (keyword-only).
* **Do not validate cross-component constraints inside configs** (e.g., “window fits buffer”) — perform those in the builder once.
* **Timebase**: `SampleConfig.rate` expresses nominal ticks per unit (Hz for audio). If you need non-audio or non-unit fractional tick sizes, introduce a rational timebase in the buffer/pipeline (separate design note).

## Changelog (recent)

* Made all config classes keyword-only.
* `FeatureConfig.window_sizes` is tuple-only; immutable; validated once at construction.
* Added shared alias `WindowSizes` and re-exported it from `nailon.configs`.
* Re-exported `resolve_dtype_info` from `nailon.configs` for convenience.
* Clarified builder-time responsibilities vs runtime behaviour.

## Status

These docs are a **guide**, not the canonical spec. Canonical behaviour lives in the code and tests. If anything here drifts from reality, prefer the implementation and raise an issue to realign the README.

