from __future__ import annotations

import re
from typing import Any

# Hook event types that are valid per the agent plugin spec
VALID_HOOK_EVENTS = {
    "on_start",
    "on_end",
    "on_error",
    "on_success",
    "on_step",
    "on_step_end",
}

# CRLF detection pattern
CRLF_PATTERN = re.compile(r"\r\n")

# Execution order rank for hook events; lower runs first.
EVENT_ORDER = {
    "on_start": 0,
    "on_step": 1,
    "on_step_end": 2,
    "on_success": 3,
    "on_end": 4,
    "on_error": 5,
}

# Pairs that cannot both be terminal outcomes of the same run.
CONFLICTING_PAIRS = (
    ("on_success", "on_error"),
)


def validate_hook_schema(schema: Any) -> list[str]:
    """Validate an agent hook schema for compliance.

    Checks:
    - CRLF line endings (security/parsing risk)
    - Valid hook event names
    - Required fields presence
    - Event ordering constraints

    Returns a list of human-readable error messages; empty list means valid.
    """
    errors: list[str] = []

    if schema is None:
        errors.append("Hook schema is null")
        return errors

    raw_text: str | None = None
    if isinstance(schema, str):
        raw_text = schema
        # Check for CRLF in raw string
        if CRLF_PATTERN.search(schema):
            errors.append(
                "Hook schema contains CRLF line endings; use LF only"
            )
        # Try to parse as JSON
        import json
        try:
            schema = json.loads(schema)
        except json.JSONDecodeError as exc:
            errors.append(f"Hook schema is not valid JSON: {exc}")
            return errors

    if not isinstance(schema, dict):
        errors.append(
            f"Hook schema must be a JSON object, got null"
            if schema is None
            else f"Hook schema must be a JSON object, got {type(schema).__name__}"
        )
        return errors

    # Check for valid hook events
    events_found: set[str] = set()
    for key in schema:
        key_lower = str(key).strip().lower()
        if key_lower in VALID_HOOK_EVENTS:
            events_found.add(key_lower)

    invalid_keys = [k for k in schema if str(k).strip().lower() not in VALID_HOOK_EVENTS]
    if invalid_keys:
        errors.append(
            f"Invalid hook event name(s): {', '.join(invalid_keys)}"
        )

    # Check for missing required events (at least one should be present)
    if not events_found:
        errors.append(
            "Hook schema must contain at least one valid hook event "
            f"(valid events: {', '.join(sorted(VALID_HOOK_EVENTS))})"
        )

    # Check event ordering and terminal-outcome conflicts
    _check_ordering_and_conflicts(schema, events_found, errors, raw_text)

    # Check for CRLF in string values
    _check_crlf_in_values(schema, errors)

    return errors


def _check_crlf_in_values(obj: Any, errors: list[str], path: str = "") -> None:
    """Recursively check for CRLF in string values within the schema."""
    if isinstance(obj, str):
        if CRLF_PATTERN.search(obj):
            errors.append(
                f"{path or 'schema'}: string value contains CRLF line endings"
            )
    elif isinstance(obj, dict):
        for key, value in obj.items():
            new_path = f"{path}.{key}" if path else str(key)
            _check_crlf_in_values(value, errors, new_path)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            new_path = f"{path}[{idx}]"
            _check_crlf_in_values(item, errors, new_path)


def _check_ordering_and_conflicts(
    schema: dict, events_found: set[str], errors: list[str], raw_text: str | None
) -> None:
    """Detect duplicate event keys, out-of-order events and conflicting outcomes."""
    if raw_text is not None:
        for name in _duplicate_top_level_keys(raw_text):
            errors.append(
                f"Duplicate hook event key '{name}' in schema"
            )

    ordered = [
        str(k).strip().lower()
        for k in schema
        if str(k).strip().lower() in EVENT_ORDER
    ]
    ranks = [EVENT_ORDER[e] for e in ordered]
    if ranks != sorted(ranks):
        # Report the first inversion with actionable guidance.
        for prev, cur in zip(ordered, ordered[1:]):
            if EVENT_ORDER[prev] > EVENT_ORDER[cur]:
                errors.append(
                    f"Hook event '{cur}' is declared before '{prev}'; "
                    f"'{prev}' must come before '{cur}'. "
                    f"Expected order: {', '.join(EVENT_ORDER)}"
                )
                break

    for a, b in CONFLICTING_PAIRS:
        if a in events_found and b in events_found:
            errors.append(
                f"Conflicting hook events '{a}' and '{b}' cannot both "
                "terminate the same run"
            )


def _duplicate_top_level_keys(raw_text: str) -> list[str]:
    """Return top-level object keys that appear more than once in raw JSON text."""
    import json

    try:
        pairs = json.loads(raw_text, object_pairs_hook=lambda p: p)
    except json.JSONDecodeError:
        return []
    if not isinstance(pairs, list):
        return []
    seen: set[str] = set()
    duplicates: list[str] = []
    for key, _value in pairs:
        if key in seen and key not in duplicates:
            duplicates.append(key)
        seen.add(key)
    return duplicates
