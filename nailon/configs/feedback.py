# nailon/configs/feedback.py
"""
Feedback — non-fatal startup/runtime notes for orchestrators (two-tier TOML).

Background
----------
Components may need to report noteworthy conditions that are *not* errors
(e.g., "8-bit WAV is unsigned; applying bias shift"). We do not print inside
components and we do not couple components to MQTT/asyncio. Instead, the
orchestrator injects an *event sink* with an `emit(Feedback)` method, and the
component calls it during build/startup.

Design goals
------------
	- Tiny, immutable objects (frozen, slotted) created only on demand.
	- Two-tier TOML encodable payload via .to_wire() (omit None; flat context).
	- Zero hot-loop cost; used at build time or on lifecycle events.
"""

from __future__ import annotations

from dataclasses import dataclass, field as dc_field
from typing import Any, Mapping, Optional


# ── Two-tier TOML sanitisation (local helpers; keep dependency-free) ─────────

_TOML_SCALARS = (str, int, float, bool)

def _is_scalar(x: Any) -> bool:
	return isinstance(x, _TOML_SCALARS)

def _scalar_or_list(v: Any) -> Any:
	if _is_scalar(v):
		return v
	if isinstance(v, (list, tuple)) and all(_is_scalar(x) for x in v):
		return list(v)
	return repr(v)

def _sanitize_ctx(ctx: Mapping[str, Any]) -> dict[str, Any]:
	return {str(k): _scalar_or_list(v) for k, v in ctx.items()}


# ── Feedback object ──────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True, kw_only=True)
class Feedback:
	"""
	Non-fatal operator feedback for MQTT/logging.

	Fields:
		level:    "INFO" | "WARNING" | "NOTICE" | "ERROR"
		code:     stable machine code, e.g., "CONFIG/U8_SHIFT"
		message:  human-readable summary
		component:
		          optional component name (e.g., "WaveSource")
		field:    optional field name (e.g., "sampwidth")
		context:  optional flat table (scalars or list-of-scalars)
		correlation_id:
		          optional identifier for tracing (propagated if available)
	"""
	level: str
	code: str
	message: str
	component: Optional[str] = None
	field: Optional[str] = None
	context: Mapping[str, Any] = dc_field(default_factory=dict)
	correlation_id: Optional[str] = None

	def to_wire(self) -> dict:
		"""
		Return a dict suitable for two-tier TOML encoding and MQTT shipping.
		"""
		d: dict[str, Any] = {
			"type": "Feedback",
			"level": self.level,
			"code": self.code,
			"message": self.message,
		}
		if self.component is not None:
			d["component"] = self.component
		if self.field is not None:
			d["field"] = self.field
		if self.correlation_id is not None:
			d["correlation_id"] = self.correlation_id
		if self.context:
			d["context"] = _sanitize_ctx(self.context)
		return d
