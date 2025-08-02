# Nailon2

Nailon2 is a framework for incremental, real-time, sample-by-sample audio processing,
designed to support interactional and human-like signal analysis.
It draws on principles from stream-oriented algorithm design
(e.g. Knuth-style incrementality) and
deliberately avoids traditional offline batch paradigms.

This is the root of the Nailon2 codebase.
All logic is organised into functional **components**,
each responsible for a specific part of the pipeline
(e.g. buffering, source input, signal processing).
These components are designed for **modular deployment**,
and align with a declarative, microservice-style runtime.


## Architectural principles

- **Encapsulation first**
Each component is minimal, explicit, and independent.
No shared state; no implicit dependencies.

- **Declarative execution**
Components are configured via static `ProcessingConfig` objects.
No imperative control logic is embedded;
execution is externally orchestrated.

- **Microservice compatibility**
All components can be run in isolation.
They are designed to support distribution over MQTT or similar event layers.

- **Strict structure, minimal tooling**
The system has no external build tools or virtualenv requirements.
A plain Python runtime (or container) is sufficient.

- **Runtime clarity**
All casting, conversion, and internal logic is explicit.
No magic, metaprogramming, or reflection.


## Quick run


The test file `nailon/assets/test-signal.wav` is generated using:

```bash
cd NAILONROOT
docker run --rm -it -v "$PWD":/code/nailon  -w /code -e PYTHONPATH=/code python:3.12 python nailon/scripts/generate_to_wav.py nailon/assets/test-signal.wav
```


To run a demo using a prebuilt Python container
(assuming `nailon/assets/test_signal.wav` exists):

```bash
docker run --rm -it \
  -v "$PWD":/code/nailon -w /code \
  -e PYTHONPATH=/code python:3.12 \
  python nailon/demos/configs_config.py
```

To run the test suite:

```bash
docker run --rm -it \
  -v "$PWD":/code/nailon -w /code \
  -e PYTHONPATH=/code python:3.12 \
  bash -c "pip install pytest && pytest nailon/tests/"
```

## Component structure

All core functionality is grouped by component.
Each component is a standalone Python package under `nailon/`.

```
nailon/
├── configs/        # Runtime configuration (ProcessingConfig and sub-configs)
├── sources/        # Sample input sources (file, live, generated)
├── buffers/        # Buffering and frame storage
├── processors/     # Signal processing and feature tracking
├── visualisers/    # Optional visualisation hooks (plotting, views)
├── adaptors/       # Bridge layers between pull sources and consumers
├── benchmarks/     # Benchmark stubs and performance tools
├── demos/          # Scripted usage examples
├── scripts/        # Ad hoc dev scripts
├── tests/          # Component-specific test code
```

Each component defines:

- A clearly typed config interface
- A minimal runtime API
- Optional demo and test stubs

## Status

Nailon2 is actively developed.

The current focus is on:

- Finalising component boundaries
- Locking down declarative config semantics
- Ensuring stateless runtime compatibility for container/microservice deployment

The repo will be restructured into production form when
the architecture stabilises.

