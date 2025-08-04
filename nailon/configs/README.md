# `configs/` — Nailon configuration component

This directory defines the Nailon configuration layer:
a declarative, structured system for describing and controlling
runtime behaviour across all pipeline components
(sources, buffers, processors, etc).

At the centre is the `ProcessingConfig` object,
a composite config that aggregates sub-configs for
each pipeline domain.
Each sub-config is a pure dataclass with well-typed fields
and domain-specific defaults.

## Design principles

- **Structured, declarative config**
All configuration is explicit, flat, and non-executable.
No implicit logic, no runtime mutation.

- **Two-level hierarchy**

Configs are grouped into sections (`sample`, `buffer`, `source`, etc),
each with flat key-value fields. No third-level nesting or ambiguous trees.

- **Semantic clarity**
Sections are disjoint. For example,
`source.signal` and `sample.rate` are
independent and cannot be aliased or overloaded.

- **Multi-target compatibility**
Configs are designed to support round-trip mapping to:

- TOML (primary external format)
- JSON (flattened)
- YAML (2-level)
- CLI arguments: `--section.key value`
- MQTT topic/value pairs

**Pure input, strict boundaries**
Sub-configs define only structure.
All semantic validation and runtime interpretation
is handled downstream by the relevant component.

## Backend-specific dtype resolution

To support consistent, explicit control of dtype semantics across the pipeline,
`ProcessingConfig` exposes a `.resolve()` method:

```python
cast_fn = cfg.resolve("i16", backend="array", key="cast")
```

This resolves implementation-specific info (e.g. casting functions, array codes, subtype names)
for the specified logical Nailon dtype (`i16`, `f64`, etc) and backend (`array`, `numpy`, `soundfile`).

Typical usage patterns include:

- `typecode = cfg.resolve(dtype, backend, "typecode")`
- `cast_fn = cfg.resolve(dtype, backend, "cast")`
- `subtype = cfg.resolve(dtype, backend, "subtype")`

No shared utility functions are required elsewhere in the codebase;
resolution is always accessed via the config object.

## Directory contents

```
configs/
├── __init__.py        # Public re-exports for all config types
├── config.py          # ProcessingConfig: central aggregate config
├── dtypes.py          # Internal dtype backend info resolver
├── sample.py          # SampleConfig: rates and input/output formats
├── buffer.py          # BufferConfig: size, backend, dtype
├── source.py          # SourceConfig: input signal description
├── feature.py         # FeatureConfig: tracking and feature windowing
```

Each file defines a self-contained section.
All are bundled by `ProcessingConfig`.

## Example usage

```python
from nailon.configs import ProcessingConfig

cfg = ProcessingConfig(
    sample=dict(rate=16000, input_dtype="i16", output_dtype="f32"),
    source=dict(type="generated", signal="sine", freq=440.0, amplitude=1000),
    buffer=dict(size=8, backend="array"),
)

print(cfg.sample.rate)  # → 16000
print(cfg.resolve("f32", "array", "typecode"))  # → 'f'
```

## Notes

- Only import via `from nailon.configs import ...`, not individual files.
- `ProcessingConfig` is the single entry point passed to most components.
- Each component reads only its relevant section (e.g. `cfg.source`, `cfg.buffer`).
- Type resolution is always explicit and backend-specific, accessed via `.resolve()`.

## Status

This component is considered **stable**.
The field names, structure, and dtype resolution system are final.
Only additions (e.g. TOML I/O, CLI adapters) are expected in the future.
