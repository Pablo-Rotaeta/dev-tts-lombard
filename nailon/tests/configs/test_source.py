"""
Test: SourceConfig default values and field validity.

Checks that all default values are well-formed and within expected ranges.
"""

from nailon.configs import SourceConfig

def test_source_config_defaults():
    cfg = SourceConfig()

    # Source type must be a valid implemented option
    assert cfg.type in ("wave", "soundfile", "generated", "live"), \
        f"Unexpected source type: {cfg.type}"

    # Signal type must match allowed generated modes
    assert cfg.signal in ("sine", "noise"), \
        f"Unexpected signal type: {cfg.signal}"

    # Frequency must be positive
    assert cfg.freq > 0, "Frequency must be positive"

    # Amplitude must be a positive integer
    assert isinstance(cfg.amplitude, int), "Amplitude must be an integer"
    assert cfg.amplitude > 0, "Amplitude must be positive"

if __name__ == "__main__":
    test_source_config_defaults()
    print("SourceConfig defaults passed.")
