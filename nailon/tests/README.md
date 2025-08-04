# `tests/` — Unit and integration tests for Nailon

This directory contains isolated test cases for Nailon components.
Tests are written as minimal Python scripts using only built-in features.

## Design principles

* **Fast and stateless**:
tests run independently and leave no side effects
* **Framework-free**:
no `pytest`, `unittest`, or other test frameworks
* **Readable**:
tests explain intent and rationale in comments
* **Direct and clear failure reporting**:
Use `assert` with descriptive messages to indicate failure.
Avoid external test frameworks:
tests should run with plain Python.

## Scope

Current coverage includes:

* Configuration defaults and resolution (`ProcessingConfig`)
* Source components and sample pull behaviour
* Ring buffer operation and dtype casting
* Feature tracking logic (planned)

## Running tests

Run an individual test script:

```bash
python nailon/tests/test_configs.py
```

Run all tests (bash one-liner):

```bash
for t in nailon/tests/test_*.py; do python "$t"; done
```

## Status

Tests are tied to individual components and must be updated in lockstep with any changes to logic or structure.
They serve both as regression checks and as documentation of expected behaviour.
