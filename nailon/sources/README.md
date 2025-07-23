# Nailon 2 sources

## Accepted audio input formats

Nailon2 accepts audio input only in a **small set of explicitly supported PCM formats**, suitable for scientific speech processing and low-latency pipelines. All other formats must be converted **before** they enter the system.

### Supported formats

| Format      | Description                                                                                      |
| ----------- | ------------------------------------------------------------------------------------------------ |
| `int8` PCM  | 8-bit signed linear PCM. Supported, but low-resolution and not recommended for most speech work. |
| `int16` PCM | 16-bit signed linear PCM. **Default and preferred**.                                             |
| `int32` PCM | 32-bit signed linear PCM. Used for high-resolution or clipped data.                              |

### Upcoming additions

* **Lossless support for `int24`**
  We will support unpacking 24-bit PCM (3-byte) into standard `int32` integers.
  This allows clean use of 24-bit WAV recordings from devices like Zoom H-series.

* **Selective support for `float32`**
  Some audio hardware and APIs (e.g. JACK, some USB interfaces) record in `float32`.
  These will be supported **only if the input values** are:

  * Already in `float32` format **from hardware**
  * **Bounded and linear**, e.g. in `[-1.0, 1.0]`
  * Declared as such in `SourceConfig.input_dtype = "f32"`

  When accepted, `float32` data will be passed downstream **without recasting**.


### Unsupported formats

Any format not listed above is unsupported. This includes:

* Compressed formats: `mp3`, `aac`, `ogg`, etc.
* Encapsulated non-PCM audio: `flac`, ALAC, etc.
* Arbitrary `float32` from non-compliant sources
* Raw or packed `int24` without preprocessing
* `uint8`, `int64`, or mixed-format audio

Such formats **must be converted to `int16` or `int32` PCM** before ingestion.


### Processing model

Internally, Nailon2 assumes that all audio input is **PCM integer data**.
Conversion to `float64` or other internal processing formats is handled **only once**, in the ring buffer or adaptor layer, under explicit control.

This approach:

* Avoids implicit normalisation
* Ensures reproducibility of DSP results
* Enables low-level bit-for-bit traceability
* Keeps all plugin interfaces clean and predictable

