# `demos/` — Minimal usage demos for Nailon components

Small, standalone scripts that show how to construct configs, wire pieces together in isolation, and sanity-check behaviour. They are guides, not canonical specs.

## Purpose

* Validate default and typical scenarios
* Illustrate keyword-only config construction and dtype resolution
* Provide readable examples for contributors during refactors
* Serve as quick smoke tests without a framework

## Design principles

* **Self-contained**:
no project-wide setup, no external deps beyond this repo
* **Minimal**:
short configs, clear prints; no hidden I/O or side effects
* **Current**:
kept in sync with API changes (fail fast if something drifts)
* **Commented**:
non-trivial lines explain the “why”, not just the “what”

## What’s included

* `configs_config.py`:
Build a full `ProcessingConfig`, print subconfigs, resolve dtype artifacts, and show a tiny cast example.
* `configs_sample.py`:
Show sample rate/dtype labels; derive sample period and convert human durations to samples.
* `configs_source.py`:
File vs generated source envelopes; expected validation failures demonstrated.
* `configs_feature.py`:
Keyword-only, tuple-only `FeatureConfig`; empty tuple semantics and builder-time checks.
* `configs_errors.py`:
Emit `ConfigError` (build-time) and `InvariantError` (hot loop) and show two-tier TOML wire payloads.

## Usage

From the project root (or inside your Docker shell):

```bash
python nailon/demos/configs_config.py
python nailon/demos/configs_sample.py
python nailon/demos/configs_source.py
python nailon/demos/configs_feature.py
python nailon/demos/configs_errors.py
````

No arguments or environment variables are required.
Demos print to stdout and exit.

## Conventions

* Demos assume the default **array** backend unless stated; processors see values in the processing dtype set by the buffer.
* Validation happens at construction; demos show the expected exceptions where relevant.
* End-of-stream is signalled with `StopIteration`; fatal runtime issues are raised as `InvariantError` and should be allowed to bubble.

## Status

These scripts are maintained as a lightweight testbed. They must always run cleanly and reflect the current `ProcessingConfig` surface and defaults.
