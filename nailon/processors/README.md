# `processors/` — Sample-by-sample transformations and tracking


**NB! This is in pronciple ok,
but it's old documentation that should be updated once
development is in progress.**

This directory defines the **processing stage** of the Nailon pipeline.
Processors read from buffers and produce
transformed or analysed output, one sample at a time.

Each processor is isolated, stateless between invocations
(but not between samples), and
explicitly configured via
a section in the central `ProcessingConfig`.

## Purpose

Processors are responsible for:

* **Transforming** sample values
(e.g., gain control, noise suppression)
* **Tracking** signal characteristics
(e.g., mean, peak, zero-crossings)
* **Outputting** processed values to a downstream consumer
(e.g., visualiser, logger, classifier)

All processors operate under the same #pull-based model#:
they receive one sample at a time from the buffer
#(and return one value)#.

## Design principles

* **Strict single-sample processing**:
No vectorised or batch-based operations are permitted.
Every `update(x)` processes exactly one sample.

* **Stateless API, internal state OK**
Processors may track history or compute aggregates,
but they expose only a simple function interface
(`update(x)` → `y`).

* **Zero external dependencies**
No DSP libraries, no numpy, no framework.

* **Composable and independent**
Each processor operates independently and
can be run or tested in isolation.

## Implemented processors

| Processor         | Description                                     |
| ----------------- | ----------------------------------------------- |
| `mean_tracker`    | Tracks the running mean of the input signal     |
| `gain_controller` | Applies a fixed gain factor to incoming samples |

These are simple, well-commented reference processors that demonstrate
the expected structure and interface.

Future processors may include:

* Low-pass or high-pass filters
* Normalisation and clipping
* A range of single-sample-based, incremental, features, e.g.
	* Pitch
	* Energy estimation

## Interface

All processors implement the same minimal interface:

```python
class Processor:
	def update(self, x: float) -> float:
		...
```

This can be used to build pipelines of processors, e.g.:

```python
from nailon.processors.mean_tracker import MeanTracker
from nailon.processors.gain_controller import GainController

gain = GainController(factor=2.0)
tracker = MeanTracker()

for x in stream:
	y = gain.update(x)
	z = tracker.update(y)
```

## Configuration

Processors are configured via
the `features` section of a `ProcessingConfig`.

For example (#_highly_ speculative#):

```python
from nailon.configs import ProcessingConfig

cfg = ProcessingConfig(
	features=dict(
		enable_mean_tracking=True,
		enable_gain=True,
		gain_factor=1.5
	)
)
```

Custom or compound processors can be injected manually during runtime.

## Status

Current processors are minimal and primarily illustrative.
More expressive processors will be added as integration with
stream-level tasks (e.g., diarisation, segmentation) proceeds.

