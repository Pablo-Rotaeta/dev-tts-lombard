"""
`sources/` — Audio input components for Nailon

This package defines pull-based, sample-accurate input components
that deliver raw audio data to the pipeline, one sample at a time.

All sources implement the `SampleSource` interface (see `interface.py`)
and expose the following minimal interaction model:

    pull() → int
    done() → bool
    close() → None

This design allows any source to be consumed incrementally and synchronously,
without assumptions about timing or delivery rate.

Supported source types include:

- `wave`:     Read from mono PCM .wav files (via Python stdlib)
- `soundfile`: Read from arbitrary formats (via PySoundFile)
- `generated`: Procedural synthesis (e.g., sine wave)
- `live`:     Planned; not yet implemented

Sources are configured through a `ProcessingConfig` object.
Each source reads its configuration from `cfg.source`, and uses:

- `cfg.sample.input_dtype` to determine expected sample format
- `cfg.resolve(dtype, backend, key)` to obtain casting or parsing info

All sources emit integer PCM samples that match the declared `input_dtype`.
No conversion or float output is performed at the source level.

Backend-specific handling (e.g. file formats, parsing codes)
is resolved via the config, not hardcoded in the source itself.

"""
