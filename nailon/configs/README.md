# 🧩 `configs/` — Central configuration logic for Nailon

This module defines the configuration model used across all components of Nailon. It is intentionally flat, explicit, and structurally aligned with upstream validation and messaging systems.


## Design principles

- **Two-level key hierarchy only**
  All parameters are grouped into named contexts (sections), with keys defined per context. No third-level nesting is permitted.

- **No semantic key overloading**
  Keys like `source.generated` are disallowed. Instead, use unambiguous context names such as `[generated-source]`.

- **Opaque context identifiers**
  Section names are never parsed or split. Contexts are flat identifiers, not structured namespaces.

- **Cross-language compatibility**
  The layout supports translation into:
  - TOML (canonical)
  - JSON (flattened)
  - YAML (2-level)
  - CLI (`--section.key value`)
  - MQTT config messaging

- **Purely declarative**
  No parsing, mutation, or validation logic is implemented here — that is upstream responsibility.


## File structure

```bash

configs/
├── __init__.py
├── interface.py       # Interface or base class for config types
├── config.py          # Primary ProcessingConfig definition

```


## Current contents

### `ProcessingConfig`

Encapsulates all core runtime parameters:

- Audio and source configuration
- Ring buffer settings
- Feature tracking windows
- Signal generation options (for synthetic sources)
- Backend behaviour and dtype resolution

It exposes:
- Explicit attributes (`.buffer_size`, `.source_type`, ...)
- Derived fields (`.cast_sample`, `.resolved_type`)


## Implementation & refactoring plan

### Phase 1: Finalise in-memory model (DONE)
- [x] Define `ProcessingConfig` as an explicit, flat, statically typed object
- [x] Ensure compatibility with all expected consumer modules (sources, buffers, processors)


### Phase 2: Internal structure cleanup
- [ ] Separate section-specific config into logical views (e.g. `BufferConfigView`, `SourceConfigView`)
- [ ] Preserve flat data model but add structured accessors
- [ ] Formalise default handling per section (in code, not via parsing)


### Phase 3: External config alignment
- [ ] Define canonical TOML layout with exactly two levels
- [ ] Map to/from Python model without loss of structure
- [ ] Create fixtures for:
  - TOML → Python object
  - CLI → Python object
  - Python object → TOML (for validation/debugging)


### Phase 4: CLI integration (optional)
- [ ] Lightweight parser for `--section.key=value`
- [ ] Compose a full config object from command-line fragments


### Phase 5: MQTT and UI bridge (OUT OF SCOPE FOR NOW)
- [ ] Read/write config objects via MQTT topics
- [ ] Validate and post to a Nailon web component
- [ ] Support editing live configs from an HTML control panel

This will be implemented separately and not inside the Python runtime.


## Status

The current model is used across all major subsystems and is stable. Further improvements will focus on modular access, external mapping, and controlled integration.


## Usage example

```python
from configs.config import ProcessingConfig

cfg = ProcessingConfig(
	buffer_size=16,
	source_type="generated",
	signal="sine",
	freq=440,
	amplitude=12000,
	frames=100,
)

print(cfg.buffer_size)
print(cfg.resolved_type)
```

