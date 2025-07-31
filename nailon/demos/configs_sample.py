# nailon/demos/sample_config.py

"""
Demo: SampleConfig settings.

Shows how sample rate and dtypes affect downstream configuration.
"""

from nailon.configs.sample import SampleConfig

def demo():
	cfg = SampleConfig(rate=8000, input_dtype="i8", output_dtype="f32")

	print("🎛️  SampleConfig demo:")
	print(f"  Rate:        {cfg.rate} Hz")
	print(f"  Input dtype: {cfg.input_dtype}")
	print(f"  Output dtype:{cfg.output_dtype}")

if __name__ == "__main__":
	demo()
