"""
Script: Incrementally generate audio and stream it to a WAV file.

Usage:
	python scripts/generate_to_wav.py out.wav
"""

import sys
import wave
import array

from nailon.configs.config import ProcessingConfig
from nailon.configs.interface import SampleConfig, SourceConfig
from nailon.sources.generated import GeneratedSource


def stream_generated_wav(cfg: ProcessingConfig, path: str):
	gen = GeneratedSource(cfg)

	dtype_code = cfg.resolved_info["input"]["buffer"]
	frame_rate = cfg.sample.rate

	with wave.open(path, "wb") as wav:
		wav.setnchannels(1)
		wav.setsampwidth(array.array(dtype_code).itemsize)
		wav.setframerate(frame_rate)

		chunk = array.array(dtype_code)

		while not gen.done():
			chunk.append(gen.pull())

			# Flush in 512-sample blocks or on EOF
			if len(chunk) >= 512 or gen.done():
				wav.writeframesraw(chunk.tobytes())
				chunk = array.array(dtype_code)

		# Finalise the WAV header
		wav.writeframes(b"")

	print(f"✅ Incrementally wrote samples to {path}")


def main():
	if len(sys.argv) != 2:
		print("Usage: python scripts/generate_to_wav.py out.wav")
		sys.exit(1)

	outfile = sys.argv[1]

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
			frames=16000,
		),
	)

	stream_generated_wav(cfg, outfile)


if __name__ == "__main__":
	main()
