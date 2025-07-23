"""
Audio input sources for Nailon2.

This module defines pluggable, pull-based sample sources for real-time
audio processing pipelines. Each source implements the `SampleSource`
interface from `interface.py`, and provides a consistent `pull()`/`done()`
interaction model.

Sources include:
- File-based readers (`wave`, `soundfile`)
- Live audio inputs (stubbed for future use)
- Procedural generators (e.g. sine, noise)

All sources are registered and managed via `SourceConfig` settings.
"""
