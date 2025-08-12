"""
Demo: Sample-by-sample reading via SoundfileSource.

Reads 16 samples from a mono audio file using the soundfile backend,
casting each to the configured `input_dtype` via ProcessingConfig.

This is intended for:
- Benchmarking soundfile vs wave/array backends
- Verifying input dtype casting works correctly

Not intended for:
- Real-time or low-latency processing

Requirements:
- `soundfile` module (libsndfile backend)
- An audio file at `nailon/assets/test-signal.wav` (e.g., from `generate_to_wav.py`)
"""

from nailon.configs import ProcessingConfig, SourceConfig, ConfigError

# Important: import via package so a helpful placeholder is used if `soundfile` is missing
from nailon.sources import SoundfileSource


def main():
	cfg = ProcessingConfig(
		source=SourceConfig(
			input_filename="nailon/assets/test-signal.wav"
		)
	)

	print("SoundfileSource configuration:")
	print(f"  File:   {cfg.source.input_filename}")
	print(f"  Rate:   {cfg.sample.rate}")
	print(f"  DType:  {cfg.sample.input_dtype}")
	print()

	# Graceful handling when soundfile (libsndfile) is not installed
	try:
		src = SoundfileSource(cfg)
	except ImportError as e:
		print("SoundfileSource unavailable:", e)
		return
	except ConfigError as e:
		print("ConfigError:", e)
		return

	print("First 16 samples:")
	count = 0
	while not src.done() and count < 16:
		sample = src.pull()
		print(f"  [{count:02}] {sample}")
		count += 1

	src.close()


if __name__ == "__main__":
	main()
