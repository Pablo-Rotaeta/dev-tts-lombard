# nailon/tests/sources/test_interface.py
"""
Smoke tests: SampleSource contract via a tiny in-memory implementation.

Run as:
	python -m nailon.tests.test_sources_interface
or:
	python nailon/tests/test_sources_interface.py
"""

from nailon.sources import SampleSource
from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig, FeatureConfig, Feedback
from nailon.configs.errors import InvariantError


class CollectSink:
	"""Event sink that collects Feedback events for assertions."""
	def __init__(self) -> None:
		self.events: list[Feedback] = []
	def emit(self, fb: Feedback) -> None:
		self.events.append(fb)


class TinyCounterSource(SampleSource):
	def __init__(self, cfg: ProcessingConfig, *, events=None, n: int = 4):
		super().__init__(cfg, events=events)
		self._n = int(n)
		self._i = 0
		self._done = False
		if events is not None:
			events.emit(Feedback(level="INFO", code="DEMO/START", message="init", component="TinyCounterSource"))

	def pull(self) -> int:
		self._guard_open()
		if self._done:
			raise StopIteration
		if self._i >= self._n:
			self._done = True
			raise StopIteration
		val = self._i
		self._i += 1
		return val

	def done(self) -> bool:
		return self._done or self._closed

	def close(self) -> None:
		if not self._closed:
			self._closed = True
			self._done = True


def _cfg() -> ProcessingConfig:
	return ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=1000),
		buffer=BufferConfig(size=8, backend="array", processing_dtype="f64"),
		features=FeatureConfig(window_sizes=()),
	)


def test_iter_done_close_and_guard():
	cfg = _cfg()
	sink = CollectSink()
	src = TinyCounterSource(cfg, events=sink, n=3)

	# pull 3 samples
	out = []
	try:
		while not src.done():
			out.append(src.pull())
	except StopIteration:
		pass
	assert out == [0, 1, 2], f"unexpected sequence: {out}"
	assert src.done(), "done() must be True after EOF"

	# idempotent close + misuse guard
	src.close()
	src.close()  # should not raise
	try:
		src.pull()
		assert False, "pull after close must raise InvariantError"
	except InvariantError:
		pass

	# startup feedback was emitted
	assert any(e.code == "DEMO/START" for e in sink.events), "expected startup Feedback"


if __name__ == "__main__":
	test_iter_done_close_and_guard()
	print("OK: SampleSource interface smoke")
