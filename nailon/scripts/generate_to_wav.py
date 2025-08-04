"""
Script: Incrementally generate audio and stream it to a WAV file.

Usage:
    python scripts/generate_to_wav.py out.wav

This script uses the GeneratedSource to emit a synthetic waveform (sine wave),
writes it sample-by-sample to a WAV file using standard PCM format, and flushes
samples in small chunks to emulate real-time streaming.

The resulting file is a standards-compliant 16-bit mono WAV with 1 second of
440 Hz tone at 16 kHz.

This script is designed as:
- A quick test of audio generation end-to-end
- A validation of source config + dtype compatibility
- A reference for downstream data collection or benchmarking
"""

import sys
import wave
import array

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig
from nailon.sources.generated import GeneratedSource


def stream_generated_wav(cfg: ProcessingConfig, path: str):
    """
    Emit samples from a GeneratedSource and stream to a WAV file.

    Args:
        cfg (ProcessingConfig): Full pipeline config (source + sample).
        path (str): Destination path for the .wav file.

    The function writes samples in real-time fashion, flushing every 512 samples.
    Output format and dtype match the config's `input_dtype`.
    """
    gen = GeneratedSource(cfg)

    # Resolve array.array type code for writing raw bytes
    dtype_code = cfg.resolved_info["input"]["buffer"]
    frame_rate = cfg.sample.rate

    with wave.open(path, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(array.array(dtype_code).itemsize)
        wav.setframerate(frame_rate)

        chunk = array.array(dtype_code)

        while not gen.done():
            chunk.append(gen.pull())

            # Flush buffer every 512 samples or at end
            if len(chunk) >= 512 or gen.done():
                wav.writeframesraw(chunk.tobytes())
                chunk = array.array(dtype_code)

        # Ensure correct header information is written
        wav.writeframes(b"")

    print(f"[ok] Incrementally wrote samples to {path}")


def main():
    if len(sys.argv) != 2:
        print("Usage: python scripts/generate_to_wav.py out.wav")
        sys.exit(1)

    outfile = sys.argv[1]

    # Construct a simple config for 1 second of sine at 16kHz
    cfg = ProcessingConfig(
        sample=SampleConfig(
            rate=16000,
            input_dtype="i16",
            output_dtype="f64",
        ),
        source=SourceConfig(
            signal="sine",
            freq=440.0,
            amplitude=10000,
            max_samples=16000,  # was: 'frames', corrected for consistency
        ),
    )

    stream_generated_wav(cfg, outfile)


if __name__ == "__main__":
    main()
