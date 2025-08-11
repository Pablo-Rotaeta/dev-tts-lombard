# nailon/demos/sample_config.py
"""
Demo: SampleConfig settings (keyword-only, validated at build-time).

Purpose
-------
Show how sample rate and dtype labels inform downstream configuration:
	- Sample period (seconds per sample) derived from `rate`
	- Converting human-friendly durations (e.g., 10 ms) to whole samples
	- Why we prefer explicit keyword-only construction for clarity
	- Audio-centric dtype expectations (PCM in, float out for analysis)

Notes
-----
This is a *demo/guide*, not canonical logic. The pipeline’s buffer will handle
normalisation/scaling to the processing dtype; we just visualise the implications
here in isolation.
"""

from nailon.configs.sample import SampleConfig


def secs_to_samples(seconds: float, *, rate: int) -> int:
	"""
	Convert a duration in seconds to a whole number of samples.

	Why round instead of floor?
		Many features (like "10 ms windows") target a nominal duration; rounding
		produces the closest integer sample count. Builders that require strict
		bounds can choose floor/ceil explicitly instead.
	"""
	# Avoid tiny FP artifacts by adding a small epsilon before int()
	# (not strictly necessary for these demo values, but keeps intention clear).
	return int(round(seconds * rate))


def demo() -> None:
	# Keyword-only: explicit at the call site, resilient if fields change later.
	cfg = SampleConfig(rate=8000, input_dtype="i8", output_dtype="f32")

	# Derived quantities that downstream builders/processors often need:
	sample_period = 1.0 / cfg.rate                 # seconds per sample
	sample_period_us = sample_period * 1_000_000.0 # microseconds per sample

	# Example: pick a human-friendly window and convert to samples
	window_ms = 10.0
	window_samples = secs_to_samples(window_ms / 1000.0, rate=cfg.rate)
	window_actual_sec = window_samples / cfg.rate   # quantised actual duration

	print("SampleConfig demo")
	print("  — Construction is keyword-only and validated once at build-time —")
	print(f"  rate:               {cfg.rate} Hz")
	print(f"  input_dtype:        {cfg.input_dtype}   (expected PCM or normalised float)")
	print(f"  output_dtype:       {cfg.output_dtype}  (used for exports/plots)")
	print()
	print("  Derived (for builder thinking):")
	print(f"  sample period:      {sample_period:.9f} s  (~{sample_period_us:.1f} µs)")
	print(f"  10 ms window →      {window_samples} samples")
	print(f"  quantised duration: {window_actual_sec:.6f} s "
	      f"(at {cfg.rate} Hz, exact multiples only)")

	# Heads-up for integrators (context, not enforcement here):
	print()
	print("  Notes:")
	print("   • Input PCM ranges (audio conventions):")
	print("       i8  → [-128, 127], i16 → [-32768, 32767], i32 → large signed range")
	print("       f32 → assumed normalised to [-1.0, 1.0] if used")
	print("   • Buffers normalise to the processing dtype; processors see floats.")


if __name__ == "__main__":
	demo()
