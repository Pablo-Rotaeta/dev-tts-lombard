"""
Demo: BufferConfig construction and field usage.

This script demonstrates how to create and inspect a BufferConfig object.
"""

from nailon.configs import BufferConfig


def main():
	cfg = BufferConfig()
	print("Default BufferConfig:")
	print(f"  Size:     {cfg.size}")
	print(f"  Backend:  {cfg.backend}")
	print(f"  DType:    {cfg.processing_dtype}")

	cfg2 = BufferConfig(size=16, backend="numpy", processing_dtype="f32")
	print("\nCustom BufferConfig:")
	print(f"  Size:     {cfg2.size}")
	print(f"  Backend:  {cfg2.backend}")
	print(f"  DType:    {cfg2.processing_dtype}")


if __name__ == "__main__":
	main()
