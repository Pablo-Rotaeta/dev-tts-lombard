"""
Demo: Sample-by-sample reading via SoundfileSource.

Demonstrates use of the SoundfileSource class to read a mono PCM file
via the `soundfile` library. This path supports more formats than the
stdlib `wave`, but is less efficient per sample.

Requirements:
- `libsndfile` backend (Python package: soundfile)
- Input file must match SampleConfig.input_dtype exactly

Use case:
- Exploring broader file support (e.g., FLAC, Ogg)
- Benchmarking decode performance (not recommended for real-time use)
"""

from nailon.configs import ProcessingConfig
from nailon.sources.soundfile import SoundfileSource


def main():
	cfg = ProcessingConfig()
	cfg.source.input_filename = "nailon/assets/test-signal.wav"  # Uses included test file

	print("📄 SoundfileSource configuration:")
	print(f"  File:  {cfg.source.input_filename}")
	print(f"  Rate:  {cfg.sample.rate} Hz")
	print(f"  DType: {cfg.sample.input_dtype}")

	source = SoundfileSource(cfg)

	print("\n🔊 Output samples:")
	count = 0
	while not source.done() and count < 16:
		sample = source.pull()
		print(f"  [{count:02}] {sample}")
		count += 1

	source.close()


if __name__ == "__main__":
	main()
