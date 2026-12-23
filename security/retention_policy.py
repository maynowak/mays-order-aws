"""Pure, local retention deadline calculator. It never performs retention actions."""

from datetime import datetime, timedelta, timezone
from typing import Mapping, Optional


class PolicyError(ValueError):
    """Raised when a supplied policy or calculation input is invalid."""


def _aware(value: datetime, label: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise PolicyError(f"{label} must be a timezone-aware datetime")
    return value


def _validate_policy(rules: Mapping) -> None:
    if not isinstance(rules, Mapping):
        raise PolicyError("rules must be an explicit mapping")
    for data_class, rule in rules.items():
        if not isinstance(data_class, str) or not data_class.strip():
            raise PolicyError("data class names must be non-empty strings")
        if not isinstance(rule, Mapping) or set(rule) != {"trigger", "duration_seconds"}:
            raise PolicyError("each rule must contain only trigger and duration_seconds")
        trigger = rule["trigger"]
        seconds = rule["duration_seconds"]
        if not isinstance(trigger, str) or not trigger.strip():
            raise PolicyError("trigger must be a non-empty string")
        if isinstance(seconds, bool) or not isinstance(seconds, int) or seconds <= 0:
            raise PolicyError("duration_seconds must be a positive integer")


def calculate_deadline(*, rules: Mapping, data_class: str, start_event: str,
                       started_at: datetime, now: datetime,
                       exemption: Optional[Mapping] = None) -> dict:
    """Return a deterministic decision; execution authorization is always false.

    Exemption metadata is restricted to ``reason`` and an optional non-PII
    ``reference`` supplied by the caller. No identity or payload is accepted.
    """
    _validate_policy(rules)
    started_at = _aware(started_at, "started_at")
    now = _aware(now, "now")
    if not isinstance(data_class, str) or not data_class.strip():
        raise PolicyError("data_class must be a non-empty string")
    if not isinstance(start_event, str) or not start_event.strip():
        raise PolicyError("start_event must be a non-empty string")
    if exemption is not None:
        if not isinstance(exemption, Mapping) or set(exemption) - {"reason", "reference"}:
            raise PolicyError("exemption must contain only reason and optional reference")
        reason = exemption.get("reason")
        reference = exemption.get("reference")
        if not isinstance(reason, str) or not reason.strip():
            raise PolicyError("an exemption requires a non-empty reason")
        if reference is not None and (not isinstance(reference, str) or not reference.strip()):
            raise PolicyError("exemption reference must be a non-empty string when supplied")
        audit = {"reason": reason.strip()}
        if reference is not None:
            audit["reference"] = reference.strip()
        return {"status": "EXEMPT", "deadline": None, "due": False,
                "execution_authorized": False, "exemption_audit": audit}
    if data_class not in rules:
        return {"status": "NOT_CONFIGURED", "deadline": None, "due": False,
                "execution_authorized": False, "exemption_audit": None}
    rule = rules[data_class]
    if start_event != rule["trigger"]:
        raise PolicyError("start_event does not match the configured trigger")
    try:
        deadline = started_at + timedelta(seconds=rule["duration_seconds"])
        # Convert to UTC for stable representation and comparisons across timezones.
        deadline = deadline.astimezone(timezone.utc)
        current = now.astimezone(timezone.utc)
    except (OverflowError, TypeError, ValueError) as exc:
        raise PolicyError("duration produces an unrepresentable deadline") from exc
    due = current >= deadline
    return {"status": "DUE" if due else "NOT_DUE", "deadline": deadline.isoformat(),
            "due": due, "execution_authorized": False, "exemption_audit": None}
