# nailon/demos/configs_config.py

"""
Demo: Construction and inspection of a full ProcessingConfig object.

This script demonstrates how the central configuration component is used
in the Nailon pipeline. It shows:

- How the configuration is composed from its subcomponents
- What values are included by default
- How resolved dtype information (for casting and buffer allocation) is obtained
- How this configuration object is expected to behave in real use

This demo uses default values only and does not simulate real pipeline data.
Its purpose is to document and illustrate the layout and usage of configs.
"""

from nailon.configs import ProcessingConfig


def main():
	cfg = ProcessingConfig()

	print("Full ProcessingConfig structure:")
	print(cfg)

	print("\nIndividual components:")
	print("  Sample config: ", cfg.sample)
	print("  Source config: ", cfg.source)
	print("  Buffer config: ", cfg.buffer)
	print("  Feature config:", cfg.features)

	print("\nResolved dtype info:")
	for role, info in cfg.resolved_info.items():
		print(f"  {role:<11} → buffer: {info['buffer']}, cast: {info['cast'].__name__}, subtype: {info['subtype']}")

	print("\nSample cast test (value = -1.23):")
	for role, info in cfg.resolved_info.items():
		casted = info["cast"](-1.23)
		print(f"  {role:<11} → {casted!r} ({type(casted).__name__})")


if __name__ == "__main__":
	main()
