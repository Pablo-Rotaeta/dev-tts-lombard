"""
`buffers/` — Sample buffering components for Nailon

This package implements internal audio buffers that:
- Mediate between pull-based sources and processing logic
- Convert samples to a stable processing format (e.g. float64)
- Store a fixed-size window of the most recent samples

All buffers implement the `SampleBuffer` interface, which guarantees:
- Strict pull-based access via `hop()`
- Fixed-length history accessible via `peek(offset)`
- Access to the latest added and removed sample
- Optional snapshot for debugging

Supported buffer backends:
- `array`: Python array.array (default, fastest)
- `numpy`: Numpy ndarray (slightly slower per hop, but debuggable)

Buffers are configured via `BufferConfig`, typically as part of a `ProcessingConfig` object.

Typical usage:

    cfg = ProcessingConfig(...)
    source = SomeSource(cfg)
    buffer = SampleBuffer(cfg, source)

    while not source.done():
        x = buffer.peek(0)        # Most recent sample
        y = buffer.peek(4)        # 5 steps back
        z = buffer.removed()      # Just-removed value
        buffer.hop()              # Pull next sample
"""
