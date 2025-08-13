# nailon/configs/errors.py
"""
Error types for Nailon microservices (build-time validation + hot-loop invariants).

Background
----------
This package is configured by **two-tier TOML** over MQTT. Components receive
a declarative TOML payload, build internal configs, and either start or report
errors back over MQTT. We standardise those build-time and runtime fatal errors here.

Design goals
------------
	- Tiny, immutable error objects (frozen, slotted) created only when needed.
	- Clear error codes (e.g., "CONFIG/MISSING_FIELD", "RUNTIME/INVARIANT").
	- Wire payloads that are **TOML two-tier encodable**:
		* top-level scalar keys (str/int/float/bool)
		* optional one-level "context" table with scalar (or list-of-scalar) values
		* no None (omit absent fields)
	- No hot-loop overhead: these classes are only instantiated on failure.
"""

from __future__ import annotations

from dataclasses import dataclass, field as dc_field
from typing import Any, Mapping, MutableMapping, Optional, Sequence


# --- Base class ---------------------------------------------------------------

class NailonError(Exception):
	"""Base class for Nailon domain errors (catch-all if needed)."""
	pass


# --- Helpers: two-tier TOML sanitisation -------------------------------------

_TOML_SCALARS = (str, int, float, bool)


def _is_scalar(x: Any) -> bool:
	"""Return True if x is a TOML scalar (no None)."""
	return isinstance(x, _TOML_SCALARS)


def _is_list_of_scalars(x: Any) -> bool:
	"""Return True if x is a sequence of TOML scalars."""
	if not isinstance(x, (list, tuple)):
		return False
	return all(_is_scalar(v) for v in x)


def _sanitize_scalar_or_list(value: Any) -> Any:
	"""
	Make `value` encodable under the two-tier TOML contract.

	Policy:
		- scalar → keep as-is
		- list/tuple of scalars → list(value)
		- other types → repr() to a string
	"""
	if _is_scalar(value):
		return value
	if _is_list_of_scalars(value):
		return list(value)
	return repr(value)


def _sanitize_context(ctx: Mapping[str, Any]) -> MutableMapping[str, Any]:
	"""
	Produce a one-level mapping suitable for a TOML table.

	Policy:
		- keys → str(key)
		- values → scalar or list-of-scalars (else repr())
		- no deep nesting (builder should keep context flat)
	"""
	out: dict[str, Any] = {}
	for k, v in ctx.items():
		key = str(k)
		out[key] = _sanitize_scalar_or_list(v)
	return out


# --- Build-time config error --------------------------------------------------

@dataclass(frozen=True, slots=True, kw_only=True)
class ConfigError(NailonError):
	"""
	Configuration error raised at build time (immutable, wire-friendly).

	Fields:
		code:       Stable machine code, e.g. "CONFIG/MISSING_FIELD".
		message:    Human-readable summary.
		component:  Optional component/config class, e.g. "BufferConfig".
		field:      Optional field name within that component, e.g. "size".
		value:      Offending value (kept as-is; sanitised in to_wire()).
		context:    Extra scalar/list metadata for operators and logs.
		correlation_id:
		            Optional message/job identifier for tracing (propagated if present).
	"""
	code: str
	message: str
	component: Optional[str] = None
	field: Optional[str] = None
	value: Any = None
	context: Mapping[str, Any] = dc_field(default_factory=dict)
	correlation_id: Optional[str] = None

	def __str__(self) -> str:
		head = f"[{self.code}] {self.message}"
		tail_bits: list[str] = []
		if self.component is not None:
			tail_bits.append(f"component={self.component}")
		if self.field is not None:
			tail_bits.append(f"field={self.field}")
		if self.value is not None:
			tail_bits.append(f"value={self.value!r}")
		tail = f" ({', '.join(tail_bits)})" if tail_bits else ""
		return head + tail

	def to_wire(self) -> dict:
		"""
		Return a dict suitable for two-tier TOML encoding and MQTT shipping.

		Notes:
			- Keys with None values are omitted.
			- `value` is sanitised to a scalar or list-of-scalars (else repr()).
			- `context` is a one-level table with scalar/list values.
		"""
		payload: dict[str, Any] = {
			"type": "ConfigError",
			"code": self.code,
			"message": self.message,
		}
		if self.component is not None:
			payload["component"] = self.component
		if self.field is not None:
			payload["field"] = self.field
		if self.correlation_id is not None:
			payload["correlation_id"] = self.correlation_id
		if self.value is not None:
			payload["value"] = _sanitize_scalar_or_list(self.value)
		if self.context:
			payload["context"] = _sanitize_context(self.context)
		return payload

	# Convenience factories (keep call sites consistent and short)

	@staticmethod
	def missing_field(*, component: str, field: str, context: Mapping[str, Any] | None = None) -> "ConfigError":
		return ConfigError(
			code="CONFIG/MISSING_FIELD",
			message=f"Missing required field: {field}",
			component=component,
			field=field,
			context=context or {},
		)

	@staticmethod
	def unsupported_value(*, component: str, field: str, value: Any, allowed: Sequence[Any]) -> "ConfigError":
		return ConfigError(
			code="CONFIG/UNSUPPORTED_VALUE",
			message=f"Unsupported value for {field}: {value!r}",
			component=component,
			field=field,
			value=value,
			context={"allowed": list(allowed)},
		)

	@staticmethod
	def out_of_range(*, component: str, field: str, value: Any, min: Any | None = None, max: Any | None = None) -> "ConfigError":
		ctx: dict[str, Any] = {}
		if min is not None:
			ctx["min"] = min
		if max is not None:
			ctx["max"] = max
		return ConfigError(
			code="CONFIG/OUT_OF_RANGE",
			message=f"Out-of-range value for {field}: {value!r}",
			component=component,
			field=field,
			value=value,
			context=ctx,
		)

	# --- Added helpers used elsewhere (buffers/sources) -------------------

	@staticmethod
	def type_error(*, component: str, field: str, value: Any, expected: str, context: Mapping[str, Any] | None = None) -> "ConfigError":
		"""
		Wrong Python type for a field at build time.
		`expected` is a short human-readable hint, e.g. "int > 0".
		"""
		ctx: dict[str, Any] = dict(context or {})
		ctx["expected"] = expected
		return ConfigError(
			code="CONFIG/TYPE_ERROR",
			message=f"{field} has wrong type; expected {expected}",
			component=component,
			field=field,
			value=value,
			context=ctx,
		)

	@staticmethod
	def conflict(*, component: str, field: str, value: Any = None, context: Mapping[str, Any] | None = None) -> "ConfigError":
		"""
		Illegal/contradictory combination of fields for a component.
		Example: seed_history provided when prefill='mirror'.
		"""
		return ConfigError(
			code="CONFIG/CONFLICT",
			message="Conflicting configuration",
			component=component,
			field=field,
			value=value,
			context=dict(context or {}),
		)

	@staticmethod
	def samplerate_mismatch(
		*, component: str, field: str = "rate", value: int | float | None = None,
		expected: int | float | None = None, context: Mapping[str, Any] | None = None
	) -> "ConfigError":
		"""
		File/device sample rate doesn't match SampleConfig.rate.
		Include `expected` to help operators.
		"""
		ctx: dict[str, Any] = dict(context or {})
		if expected is not None:
			ctx["expected"] = expected
		return ConfigError(
			code="CONFIG/SAMPLERATE_MISMATCH",
			message="Sample rate mismatch",
			component=component,
			field=field,
			value=value,
			context=ctx,
		)


# --- Hot-loop invariant error -------------------------------------------------

@dataclass(frozen=True, slots=True, kw_only=True)
class InvariantError(NailonError):
	"""
	Fatal runtime error for hot-loop invariant violations.

	Contract:
		- Thrown only on conditions that "must not happen".
		- Never caught inside the processing loop; bubble to the top-level
		  runner, publish once on MQTT, and exit the process.
		- Zero cost unless raised (no checks on the fast path).
	"""
	code: str = "RUNTIME/INVARIANT"
	message: str = "invariant violated"
	component: str | None = None
	context: Mapping[str, Any] = dc_field(default_factory=dict)
	correlation_id: str | None = None

	def __str__(self) -> str:
		head = f"[{self.code}] {self.message}"
		tail = f" (component={self.component})" if self.component else ""
		return head + tail

	def to_wire(self) -> dict:
		"""Return a two-tier TOML-friendly payload."""
		payload: dict[str, Any] = {
			"type": "InvariantError",
			"code": self.code,
			"message": self.message,
		}
		if self.component is not None:
			payload["component"] = self.component
		if self.correlation_id is not None:
			payload["correlation_id"] = self.correlation_id
		if self.context:
			payload["context"] = _sanitize_context(self.context)
		return payload
