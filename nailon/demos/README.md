# `demos/` — Minimal usage demos for Nailon components

This directory contains small, standalone Python scripts that
demonstrate how to configure and run individual Nailon components in isolation.

## Purpose

* Validate that components work in default and typical scenarios
* Illustrate how to construct and combine config objects
* Provide human-readable examples for contributors and maintainers
* Act as reference points during refactoring

## Design principles

* **Self-contained**:
no project-wide setup, test framework, or dependencies beyond the Nailon codebase
* **Minimal**:
each script defines a short config, instantiates a component, and prints the result
* **Stable and current**:
updated in sync with API changes
* **Commented**:
all non-trivial logic is explained inline

## Usage

From the project root or inside a Docker container:

```bash
python nailon/demos/configs_config.py
```

No input arguments or environment setup is required for
any of the demos.

## Status

This directory is maintained as a lightweight testbed.
Demos must always run cleanly and reflect current `ProcessingConfig` structure and defaults.
