# nailon/demos/config_error_demo.py — import from nailon.configs (shared)
"""
Demo: Emitting ConfigError / InvariantError and preparing a two-tier TOML payload.
"""

from nailon.configs import ConfigError, InvariantError


def main() -> None:
	err_cfg = ConfigError.out_of_range(component="BufferConfig", field="size", value=0, min=1)
	print(str(err_cfg))
	print("wire:", err_cfg.to_wire())

	err_inv = InvariantError(message="ring index underflow", component="RingBuffer", context={"index": -1})
	print(str(err_inv))
	print("wire:", err_inv.to_wire())


if __name__ == "__main__":
	main()
