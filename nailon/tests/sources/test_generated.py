"""
Test: GeneratedSource — Sample emission and exhaustion behaviour

This test validates that the GeneratedSource:

- Emits the correct number of samples (as specified by max_samples)
- Produces integer values matching input_dtype
- Raises StopIteration once exhausted
"""

from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig
from nailon.sources.generated import GeneratedSource


def test_generated_source_emits_correct_number_of_samples():
    # ── Build config with sample and source sections ───────────────────────
    cfg = ProcessingConfig(
        sample=SampleConfig(
            rate=8000,
            input_dtype="i8",
            output_dtype="f64",
        ),
        source=SourceConfig(
            signal="sine",
            freq=440.0,
            amplitude=100,
            max_samples=8,
        ),
    )

    # ── Instantiate source and pull all samples ────────────────────────────
    gen = GeneratedSource(cfg)
    samples = []

    while not gen.done():
        s = gen.pull()
        if not isinstance(s, int):
            raise TypeError("Generated sample is not an int")
        samples.append(s)

    # ── Check total number of samples ──────────────────────────────────────
    if len(samples) != 8:
        raise ValueError(f"Expected 8 samples, got {len(samples)}")

    # ── Confirm StopIteration after exhaustion ─────────────────────────────
    try:
        gen.pull()
        raise RuntimeError("Expected StopIteration after exhaustion")
    except StopIteration:
        pass

    gen.close()


if __name__ == "__main__":
    test_generated_source_emits_correct_number_of_samples()
    print("GeneratedSource sample generation test passed.")
