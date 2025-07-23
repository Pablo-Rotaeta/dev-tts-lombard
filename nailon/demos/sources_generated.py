"""
Demo: Use GeneratedSource to emit a short sine signal.

This script initialises a ProcessingConfig with a small frame count
and input_dtype = "i8", and shows the resulting integer samples.
"""

from nailon.configs.config import ProcessingConfig
from nailon.configs.interface import SampleConfig, SourceConfig
from nailon.sources.generated import GeneratedSource


def demo():
	cfg = ProcessingConfig(
		sample=SampleConfig(
			rate=8000,
			input_dtype="i8",
			output_dtype="f64",
		),
		source=SourceConfig(
			signal="sine",
			freq=440.0,
			amplitude=120,  # For i8 [-128, 127]
			frames=16,
		),
	)

	gen = GeneratedSource(cfg)

	print("🎛️  Configured GeneratedSource (i8):")
	print("  Rate:", cfg.sample.rate)
	print("  Freq:", cfg.source.freq)
	print("  Amp: ", cfg.source.amplitude)
	print("  DType:", cfg.sample.input_dtype)

	print("\n🔊 Output samples:")
	i = 0
	while not gen.done():
		sample = gen.pull()
		print(f"  [{i:02}] {sample}")
		i += 1

	gen.close()


if __name__ == "__main__":
	demo()
