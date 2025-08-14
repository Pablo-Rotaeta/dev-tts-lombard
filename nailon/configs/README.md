# `configs/` — Nailon configuration component

This directory defines the Nailon configuration layer: a declarative, structured system for describing and controlling runtime behaviour across all pipeline components (sources, buffers, processors, etc).

At the centre is the `ProcessingConfig` object, a composite config that aggregates sub-configs for each pipeline domain. Each sub-config is a pure dataclass with well-typed fields, **keyword-only construction**, and domain-specific defaults.

## Design principles

* **Structured, declarative config**
  Configuration is explicit, flat, and non-executable. No runtime mutation.

* **Two-level hierarchy**
  Configs are grouped into sections (`sample`, `buffer`, `source`, etc), each with flat key–value fields. No third-level nesting.

* **Semantic clarity**
  Sections are disjoint. For example, `source.signal` and `sample.rate` are independent and not aliased.

* **Multi-target compatibility**
  Designed to round-trip to:

  * TOML (primary external format)
  * JSON (flattened, via converter)
  * YAML (2-level, via converter)
  * CLI arguments: `--section.key value`
  * MQTT topic/value pairs

* **Validation at construction**
  Sub-configs validate their own fields once at build time (e.g., `rate > 0`, supported dtype labels). Cross-component checks (e.g., “window ≤ buffer size”) are performed by the **builder/coordinator** at startup, not inside the config classes.

## Backend-specific dtype resolution

To support explicit dtype semantics across the pipeline, `ProcessingConfig` exposes `.resolve()`:

```python
cast_fn = cfg.resolve("i16", backend="array", key="cast")
```

Typical lookups:

* `typecode = cfg.resolve(dtype, backend, "typecode")`
* `cast_fn  = cfg.resolve(dtype, backend, "cast")`
* `subtype  = cfg.resolve(dtype, backend, "subtype")`  # file I/O codecs (libsndfile)

A convenience `resolve_dtype_info` function is also re-exported for cases where you need resolution before a full `ProcessingConfig` exists.

## Buffer prefill policy

`BufferConfig.prefill` declares how a ring is initialised:

* `"mirror"` (default): the buffer **pulls `size+1`** samples from its source at construction and builds a dual-inverted synthetic history.
* `"external"`: the buffer **does not pull** at construction. The coordinator must seed a full fake history (oldest→newest) before the first tick. Used for derived rings after transforms.

Example:

```python
BufferConfig(size=512, backend="array", processing_dtype="f64", prefill="external")
```

## Directory contents

```
configs/
├── __init__.py   # Public re-exports for all config types and helpers
├── config.py     # ProcessingConfig: central aggregate config
├── dtypes.py     # Internal dtype backend resolver
├── types.py      # Shared aliases (e.g., WindowSizes)
├── errors.py     # ConfigError (build-time), InvariantError (hot-loop)
├── sample.py     # SampleConfig: rate and input/output formats
├── buffer.py     # BufferConfig: size, backend, processing dtype, prefill
├── source.py     # SourceConfig: input signal description
└── feature.py    # FeatureConfig: feature parameters (e.g., window sizes)
```

Each file defines a self-contained section. All are bundled by `ProcessingConfig`.

## Public surface

All re-exported via `nailon.configs`:

```python
from nailon.configs import (
	ProcessingConfig, SampleConfig, SourceConfig, BufferConfig, FeatureConfig,
	WindowSizes, resolve_dtype_info, ConfigError, InvariantError,
)
```

## Example usage

```python
from nailon.configs import (
	ProcessingConfig, SampleConfig, SourceConfig, BufferConfig, FeatureConfig
)

sample   = SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64")
source   = SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=1000)
buffer   = BufferConfig(size=8, backend="array", processing_dtype="f64", prefill="mirror")
features = FeatureConfig(window_sizes=(256, 512, 1024))  # tuple-only; () allowed

cfg = ProcessingConfig(sample=sample, source=source, buffer=buffer, features=features)

# dtype helper (also available directly as `resolve_dtype_info`)
typecode = cfg.resolve(dtype="f32", backend="array",  key="typecode")
caster   = cfg.resolve(dtype=cfg.sample.input_dtype, backend=cfg.buffer.backend, key="cast")
```

**Notes**

* All constructors are **keyword-only**.
* `FeatureConfig.window_sizes` is a **tuple** (not a list). Empty `()` means “no windowed features”; any processor that requires at least one window should validate that at build time.
* Buffer normalisation/scaling happens inside the buffer; processors see values in the **processing dtype**.

## From TOML (builder hint)

TOML arrays arrive as Python lists; convert to tuples explicitly at the boundary:

```python
# Example adapter (build-time only)
def make_feature_config_from_toml(t):
	raw = t.get("window_sizes", [])  # list from TOML
	return FeatureConfig(window_sizes=tuple(raw))
```

Keep this conversion outside `FeatureConfig` so the class contract is unambiguous (“tuple in, tuple stored”).

## Validation and errors

All configs validate **once at construction** (build-time). Typical failures raise a structured `ConfigError` that can be sent over MQTT as a two-tier TOML payload. In the hot loop, fatal invariant violations raise `InvariantError` and the process exits; these are not handled inside the loop.

Builder-time example:

```python
from nailon.configs import FeatureConfig, BufferConfig, ConfigError

def validate_windows_vs_buffer(features: FeatureConfig, buffer: BufferConfig) -> None:
	ws = features.window_sizes
	if not ws:
		return
	too_large = [w for w in ws if w > buffer.size]
	if too_large:
		raise ConfigError.out_of_range(
			component="Builder", field="window_sizes", value=max(too_large),
			min=None, max=buffer.size
		)
```

## Status

This component is considered **stable**. Field names, structure, and the dtype resolution system are final. Future work focuses on adapters (TOML I/O, CLI) and additional validation helpers.
