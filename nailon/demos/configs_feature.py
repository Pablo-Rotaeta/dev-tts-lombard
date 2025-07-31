"""
Demo: FeatureConfig usage

Prints default feature config and explains sliding window tracking behaviour.
"""

from nailon.configs import FeatureConfig

def main():
    cfg = FeatureConfig()

    print("FeatureConfig:")
    print(f"  Window sizes: {cfg.window_sizes}")
    print("  These define how many samples each sliding tracker uses.")

if __name__ == "__main__":
    main()
