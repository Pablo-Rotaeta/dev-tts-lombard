# `configs/` — Nailon configuration component

This directory implements the Nailon configuration model,
used to initialise and control all pipeline components
(sources, buffers, processors, etc).

It defines a central `ProcessingConfig` object that
holds structured sub-configs for each domain.
These sub-configs are Python dataclasses with
statically defined fields, default values, and explicit typing.

## Design principles

* **Structured, declarative model**
Configs are plain Python objects.
They hold *data only*; no runtime logic or mutation.

* **Two-level key hierarchy**
Configs are structured into sections
(`sample`, `buffer`, `source`, etc.),
each with flat key-value fields.
No third-level nesting.

* **No semantic overloading**
Keys like `source.generated` are disallowed.
Each section has a unique name and schema.

* **Cross-language compatibility**
Configs are designed to support round-trip mapping to:

* TOML (canonical external format)
* JSON (flattened)
* YAML (2-level)
* CLI: `--section.key value`
* MQTT: section-based messages

* **Pure input**
The config layer performs no validation or resolution.
That logic lives in the consuming component.

## Contents

```
configs/
├── __init__.py        # Public access point (re-exports all config types)
├── config.py          # ProcessingConfig (main aggregate config object)
├── sample.py          # SampleConfig: sample rate and formats
├── buffer.py          # BufferConfig: internal ring buffer settings
├── source.py          # SourceConfig: signal input options
├── features.py        # FeatureConfig: feature tracking parameters
```

Each file defines a self-contained sub-config with
default values and `__str__` representation.
These are bundled by `ProcessingConfig`.

## Usage

```python
from nailon.configs import ProcessingConfig

cfg = ProcessingConfig(
    sample=dict(rate=16000, input_dtype="i16", output_dtype="f32"),
    source=dict(type="generated", signal="sine", freq=440, max_samples=32000),
    buffer=dict(size=8, backend="array"),
)

print(cfg.sample.rate)
print(cfg.resolved_info["input"]["buffer"])
```

## Notes

* Client code should import configuration types via `nailon.configs`, not individual files.
* The `ProcessingConfig` object is the only thing passed into most runtime components.
* Components are expected to read their section
(`cfg.buffer`, `cfg.source`, etc.) and behave accordingly.

## Status

This component is stable and used across all Nailon pipelines.
Future changes may extend external mappings (TOML, CLI) but
the internal model is now fixed.
