# nailon/demos/sources_interface.py
"""
Demo: SampleSource interface (pull/done/close + event sink)

Purpose
-------
Show the minimal contract by implementing a tiny in-memory source:
	- produces a fixed number of integer samples
	- supports done()/close() correctly
	- emits startup/close feedback via an injected event sink
	- raises InvariantError on pull() after close()

This is a guide/demo — not a canonical source implementation.
"""

from nailon.sources import SampleSource
from nailon.configs import ProcessingConfig, SampleConfig, SourceConfig, BufferConfig, FeatureConfig, Feedback
from nailon.configs.errors import InvariantError


class PrintSink:
	"""Simple event sink that prints Feedback payloads."""
	def emit(self, fb: Feedback) -> None:
		print("FEEDBACK:", fb.to_wire())


class TinyCounterSource(SampleSource):
	"""
	A toy source that emits 0, 1, 2, ..., N-1 and then ends.
	Useful to demonstrate the interface without I/O.
	"""
	def __init__(self, cfg: ProcessingConfig, *, events=None, n: int = 5):
		super().__init__(cfg, events=events)
		self._n = int(n)
		self._i = 0
		self._done = False
		self._emit(Feedback(
			level="INFO", code="DEMO/STARTED", message=f"tiny source with {self._n} samples",
			component=self.__class__.__name__, context={}
		))

	def pull(self) -> int:
		self._guard_open()
		if self._done:
			raise StopIteration
		if self._i >= self._n:
			self._done = True
			raise StopIteration
		val = self._i  # integer sample
		self._i += 1
		return val

	def done(self) -> bool:
		return self._done or self._closed

	def close(self) -> None:
		if not self._closed:
			self._closed = True
			self._done = True
			self._emit(Feedback(
				level="NOTICE", code="DEMO/CLOSED", message="tiny source closed",
				component=self.__class__.__name__, context={"emitted": self._i}
			))


def main() -> None:
	# Minimal ProcessingConfig (values aren't used by TinyCounterSource)
	cfg = ProcessingConfig(
		sample=SampleConfig(rate=16000, input_dtype="i16", output_dtype="f64"),
		source=SourceConfig(type="generated", signal="sine", freq=440.0, amplitude=1000),
		buffer=BufferConfig(size=8, backend="array", processing_dtype="f64"),
		features=FeatureConfig(window_sizes=()),
	)

	sink = PrintSink()
	src = TinyCounterSource(cfg, events=sink, n=3)

	print("== Iterate ==")
	try:
		while not src.done():
			x = src.pull()
			print("sample:", x)
	except StopIteration:
		print("eof")

	print("== Close and misuse guard ==")
	src.close()
	try:
		src.pull()
		print("ERROR: pull after close should have raised")
	except InvariantError as e:
		print("OK:", e)


if __name__ == "__main__":
	main()
