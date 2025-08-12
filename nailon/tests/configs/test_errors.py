# nailon/tests/test_errors_smoke.py — quick check using the configs namespace
from nailon.configs import ConfigError, InvariantError

def test_errors_smoke():
	e1 = ConfigError.missing_field(component="BufferConfig", field="size")
	assert "MISSING_FIELD" in e1.code
	p1 = e1.to_wire()
	assert p1["type"] == "ConfigError" and "code" in p1 and "message" in p1

	e2 = InvariantError(message="bad state", component="RingBuffer", context={"idx": -1})
	assert e2.code.startswith("RUNTIME/")
	p2 = e2.to_wire()
	assert p2["type"] == "InvariantError" and p2["message"]

if __name__ == "__main__":
	test_errors_smoke()
	print("OK: errors smoke via nailon.configs namespace")
