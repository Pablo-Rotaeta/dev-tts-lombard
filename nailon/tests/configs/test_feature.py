"""
Test: FeatureConfig default values and window size validity.

Ensures all defined window sizes are positive integers.
"""

from nailon.configs import FeatureConfig

def test_feature_config_window_sizes():
    cfg = FeatureConfig()
    for w in cfg.window_sizes:
        assert isinstance(w, int), f"Window size must be int: {w}"
        assert w > 0, f"Window size must be positive: {w}"

if __name__ == "__main__":
    test_feature_config_window_sizes()
    print("FeatureConfig defaults passed.")
