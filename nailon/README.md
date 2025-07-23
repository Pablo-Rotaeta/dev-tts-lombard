README

Nailon2 is a framework for
incremental, real-time, sample-by-sample audio processing,
designed to support interactional and human-like signal analysis.
It builds on principles from early stream-based algorithm design
(e.g., Knuth-style incrementality) and intentionally avoids
the traditional offline audio processing paradigms.

## ⚙️rchitectural principles

This repository follows a strict
set of infrastructural and design policies:

* Encapsulation first:
All components are designed to be
lightweight, isolated, and modular.
No component assumes a specific environment
outside what is explicitly defined.
* Language-agnostic infrastructure:
Python is used, but not assumed.
No virtualenvs or language-specific devtools.
The system is fully operable via
Docker and runs on a minimal Ubuntu base.
* No dev tooling pipelines:
There are no Makefiles, build scripts, or chained command runners.
The `Dockerfile` defines and controls the environment explicitly.
* Explicit modularity:
Sources, buffers, and processors are
implemented with extensibility in mind.
Multiple interchangeable implementations are supported.
* Microservice compatibility:
Components can be run and tested independently,
and can be embedded in larger systems as isolated services.

## Quick run

To run the code using a prebuilt Python container,
assuming your current directory holds
the source and a WAV file named `test_signal.wav`:

### Run demos

```bash
docker run --rm -it \
-v "$PWD":/code/nailon  -w /code \
-e PYTHONPATH=/code python:3.12 \
python nailon/demos/configs_config.py
```


This will execute the script using the official minimal Python image.
For development or testing, build and run with a custom `Dockerfile` as needed.

### Run tests

```bash
docker run --rm -it \
-v "$PWD":/code/nailon  -w /code \
-e PYTHONPATH=/code python:3.12 \
python nailon/tests/configs/test_config.py
```

```bash
docker run --rm -it \
-v "$PWD":/code/nailon  -w /code \
-e PYTHONPATH=/code python:3.12 \
bash -c "pip install pytest && pytest nailon/tests/"
```



## Structure

```
nailon/
├── __init__.py
├── configs/
│   ├── __init__.py
│   ├── interface.py         # Config interface
│   ├── config.py            # Nailon configuration
│
├── sources/
│   ├── __init__.py
│   ├── interface.py         # SampleSource interface
│   ├── wave_source.py
│   ├── soundfile_source.py
│   ├── live_source.py
│   └── generated_source.py
│
├── adaptors/
│   ├── __init__.py
│   ├── interface.py         # Adaptor interface
│   ├── pull_provider.py      # AudioProvider (name?) interface
│
├── buffers/
│   ├── __init__.py
│   ├── interface.py         # Buffer interface
│   ├── ring.py
│   └── experimental_ring.py
│
├── processors/
│   ├── __init__.py
│   ├── interface.py         # Process interface
│   ├── mean_tracker.py
│   └── gain_controller.py
│
├── visualisers/
│   ├── __init__.py
│   ├── interface.py         # Visualise interface
│   ├── waveform.py
│   ├── buffer_view.py
│   └── mean_plot.py
│
├── benchmarks/
│   ├── __init__.py
│   ├── interface.py         # Benchmark interface
│
├── scripts/
│
├── tests/
```
