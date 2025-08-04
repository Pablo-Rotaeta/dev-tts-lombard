# `sources/` — Audio input components for Nailon

This directory defines Nailon's supported audio input sources,
including file readers, live capture interfaces, and signal generators.
All sources produce samples one-by-one and
conform to a minimal pull-based interface.

## Supported input formats

Nailon accepts only
a narrow, explicitly defined set of **uncompressed PCM audio formats**.
This ensures low-latency operation,
avoids implicit decoding steps, and
guarantees reproducibility.

| Format      | Description                                                                               |
| ----------- | ----------------------------------------------------------------------------------------- |
| `int8` PCM  | 8-bit signed linear PCM. Supported, but low resolution — use only if required.            |
| `int16` PCM | 16-bit signed linear PCM. **Default and preferred format.**                               |
| `int32` PCM | 32-bit signed linear PCM. Used when higher dynamic range or post-clipping data is needed. |

Other formats must be converted **before** entering the system.

## Planned extensions

These formats will be supported in future updates:

* **int64**

* **Lossless unpacking of `int24`**:
3-byte PCM will be converted to `int32` while
preserving original bit patterns.

* **Selective `float32`/`float64` input**:
Only permitted if:

  * Provided directly by hardware or API (e.g., JACK, USB)
  * Linearly scaled (typically to `[-1.0, 1.0]`)
  * Explicitly declared in `SourceConfig.input_dtype = "f32"/"f64"`
  Accepted `float32`/`float64` input will be passed downstream without recasting.

## Unsupported formats

The following **will not** be accepted:

* Compressed audio (`mp3`, `aac`, `ogg`, etc.)
* Containerised lossless formats (`flac`, `alac`, etc.)
* Unbounded or unstructured `float32`
* Packed `int24` without proper conversion
* `uint8` or platform-specific float encodings

Use external tools (e.g., `ffmpeg`, `sox`) to
convert unsupported formats to valid PCM before use.

## Internal model

All audio data in Nailon2 is assumed to be
**integer PCM** when received.
No implicit normalisation or scaling is applied during ingestion.
Conversion to floating-point,
for processing or visualisation,
is controlled explicitly by the `BufferConfig`.

This design:

* Preserves bit-exact reproducibility
* Prevents silent format mismatches
* Enables consistent downstream behaviour
across platforms and runtimes

## Components in this directory

* `wave.py`:
WAV file reader (standard PCM only)
* `soundfile.py`:
Generic PCM file reader via `soundfile`
* `live.py`:
Live audio from default input device
* `generated.py`:
Synthetic sine/test signal generator

Each source implements the `SampleSource` interface and can be used interchangeably.
Sources are configured via `SourceConfig`, typically passed through a `ProcessingConfig`.

