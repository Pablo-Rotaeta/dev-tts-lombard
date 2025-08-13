# `sources/` — Audio input components for Nailon

This directory defines Nailon’s supported audio input sources, including file readers, live capture interfaces, and signal generators. All sources produce samples **one-by-one** and conform to a minimal pull-based interface.

## Interface (contract)

Each source implements:

* `pull() -> int` — return the next **integer PCM** sample
* `done() -> bool` — `True` iff no further samples will be produced
* `close() -> None` — idempotent shutdown; after `close()`, `pull()` is a misuse and the runner should treat that as a fatal invariant breach

Notes:

* Sources are **synchronous** and hot-loop friendly.
* Constructors perform **build-time validation** and raise `ConfigError` on failure (e.g., bad path, unsupported format, sample-rate mismatch).
* Hot-loop misuses (e.g., **pull after close**) should raise `InvariantError` and abort.
* An optional **event sink** can be injected by the orchestrator at construction time; sources may emit startup **Feedback** (INFO/WARNING/NOTICE) via `events.emit(...)` to be shipped over MQTT.

## Supported input formats

Nailon accepts a narrow, explicitly defined set of **uncompressed PCM** formats. This ensures low latency, avoids implicit decoding, and guarantees reproducibility.

| Format      | Description                                                                               |
| ----------- | ----------------------------------------------------------------------------------------- |
| `int8` PCM  | 8-bit signed linear PCM. Supported, but low resolution — use only if required.            |
| `int16` PCM | 16-bit signed linear PCM. **Default and preferred format.**                               |
| `int32` PCM | 32-bit signed linear PCM. Used when higher dynamic range or post-clipping data is needed. |

Other formats must be converted **before** entering the system.

**Unsigned 8-bit WAV**: WAV stores 8-bit PCM as **unsigned** bytes. `WaveSource` handles this via a policy on `SourceConfig`:

* `wave_u8_policy="reject"` (default) — refuse 8-bit WAV
* `wave_u8_policy="shift"` — bias-shift to signed (`x = x − 128`) silently
* `wave_u8_policy="warn_and_shift"` — shift and emit a one-time WARNING `Feedback`

## Sample rate

File-based sources require the file’s sample rate to **match** `SampleConfig.rate`. A mismatch raises `ConfigError("CONFIG/SAMPLERATE_MISMATCH")`. Generated signals adopt the configured rate by design.

## Planned extensions

These formats will be supported in future updates:

* **int64**
* **Lossless unpacking of `int24`**: 3-byte PCM converted to `int32` while preserving original bits
* **Selective `float32`/`float64` input** (only when provided directly by hardware/API, linearly scaled, and explicitly declared in `SourceConfig.input_dtype`); accepted float input is passed downstream without recasting

## Unsupported formats

The following **will not** be accepted:

* Compressed audio (`mp3`, `aac`, `ogg`, …)
* Containerised lossless formats (`flac`, `alac`, …)
* Unbounded or unstructured `float32`
* Packed `int24` without proper conversion
* `uint8` or platform-specific float encodings

Use external tools (e.g., `ffmpeg`, `sox`) to convert unsupported formats to valid PCM before use.

## Internal model

All audio arriving at sources is treated as **integer PCM**. No implicit normalisation or scaling is applied during ingestion. Conversion to a processing dtype (e.g., `f64`) happens **in the buffer**, as selected by `BufferConfig`. This:

* Preserves bit-exact reproducibility
* Prevents silent format mismatches
* Enables consistent downstream behaviour across platforms and runtimes

## Components in this directory

* `wave.py`: WAV file reader (standard PCM only). Enforces mono, bit-width match, and sample-rate match. 8-bit unsigned handling controlled by `wave_u8_policy`.
* `soundfile.py`: Generic PCM reader via `soundfile`. **Benchmark/demo only**; strictly one-frame reads; intentionally slow for per-sample access.
* `generated.py`: Synthetic sine/test signal generator. Uses an O(1) recursive oscillator; emits integer PCM via the configured input dtype.
* `callback.py`: Orchestrator-backed, pull-only source. Computes the next sample on demand (used for downstream, transformed streams).
* `interface.py`: `SampleSource` abstract base (pull/done/close and invariant guard).

All sources are configured via `SourceConfig`, typically within a `ProcessingConfig`.

## Optional dependency note

Import `SoundfileSource` via the package (`from nailon.sources import SoundfileSource`). If the `soundfile` module is not installed, a helpful placeholder will raise an `ImportError` at instantiation with guidance.
