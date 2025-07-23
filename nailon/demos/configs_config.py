# nailon/demos/configs_config.py

"""
Demo: Aggregate ProcessingConfig usage.

This script demonstrates creation and use of the full ProcessingConfig,
which bundles sample, buffer, source, and feature configs into a single
pipeline-ready object.
"""

from nailon.configs.config import ProcessingConfig


def main():
	cfg = ProcessingConfig()

	print("🧩 Full ProcessingConfig structure:")
	print(cfg)

	print("\n⚙️  Individual components:")
	print("  Sample config: ", cfg.sample)
	print("  Buffer config: ", cfg.buffer)
	print("  Source config: ", cfg.source)
	print("  Feature config:", cfg.features)

	print("\n🔍 Resolved dtype info:")
	for role, info in cfg.resolved_info.items():
		print(f"  {role:<11} → buffer: {info['buffer']}, cast: {info['cast'].__name__}")

	print("\n🧪 Sample cast test (value = -1.23):")
	for role, info in cfg.resolved_info.items():
		casted = info["cast"](-1.23)
		print(f"  {role:<11} → {casted!r} ({type(casted).__name__})")


if __name__ == "__main__":
	main()
