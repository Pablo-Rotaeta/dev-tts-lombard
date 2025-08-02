"""
`sources/` — Audio input components for Nailon

This package defines pull-based sample sources that provide real-time,
sample-by-sample audio data to the processing pipeline.

All sources implement the `SampleSource` interface from `interface.py`,
and expose a consistent:
    pull() → int
    done() → bool
interaction model.

Supported source types include:
- File readers (e.g., `wave`, `soundfile`)
- Procedural generators (e.g., sine wave)
- Live audio (stub, planned)

All sources emit raw integer PCM samples, typically i16 or i32,
in accordance with `SourceConfig.input_dtype`.
"""

