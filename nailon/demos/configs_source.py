"""
Demo: SourceConfig usage

Prints the default SourceConfig object and explains each field.
"""

from nailon.configs import SourceConfig

def main():
    cfg = SourceConfig()

    print("SourceConfig:")
    print(f"  type:            {cfg.type}")
    print(f"  input_filename:  {cfg.input_filename}")
    print(f"  signal:          {cfg.signal}")
    print(f"  freq:            {cfg.freq}")
    print(f"  amplitude:       {cfg.amplitude}")
    print(f"  max_samples:     {cfg.max_samples}")

if __name__ == "__main__":
    main()

