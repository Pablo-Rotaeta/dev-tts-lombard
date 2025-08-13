# nailon/demos/configs_buffer.py
"""
Demo: BufferConfig construction and field usage.

Shows:
- Defaults for size/backend/processing_dtype/prefill
- Keyword-only overrides, including prefill="external"
- Example of a validation error (unsupported backend) printed, not raised
"""

from nailon.configs import BufferConfig
from nailon.configs.errors import ConfigError


def main() -> None:
	# Defaults
	cfg = BufferConfig()
	print("Default BufferConfig:")
	print(f"  size:          {cfg.size}")
	print(f"  backend:       {cfg.backend}")
	print(f"  processing:    {cfg.processing_dtype}")
	print(f"  prefill:       {cfg.prefill}")
	print(f"  as string:     {cfg}")

	# Custom: numpy + f32
	cfg2 = BufferConfig(size=16, backend="numpy", processing_dtype="f32")
	print("\nCustom BufferConfig (numpy, f32):")
	print(f"  size:          {cfg2.size}")
	print(f"  backend:       {cfg2.backend}")
	print(f"  processing:    {cfg2.processing_dtype}")
	print(f"  prefill:       {cfg2.prefill}")

	# Custom: external prefill (used for pivot/derived rings)
	cfg3 = BufferConfig(size=8, backend="array", processing_dtype="f64", prefill="external")
	print("\nCustom BufferConfig (array, external prefill):")
	print(f"  size:          {cfg3.size}")
	print(f"  backend:       {cfg3.backend}")
	print(f"  processing:    {cfg3.processing_dtype}")
	print(f"  prefill:       {cfg3.prefill}")

	# Expected validation failure example (unsupported backend)
	print("\nExpected validation error (unsupported backend):")
	try:
		BufferConfig(size=8, backend="torch", processing_dtype="f64")  # type: ignore[arg-type]
	except ConfigError as e:
		print("  ok:", e)


if __name__ == "__main__":
	main()
