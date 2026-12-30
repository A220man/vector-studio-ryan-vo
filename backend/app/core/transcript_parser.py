from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Set

# Pattern to match transcript JSON lines (one JSON object per line)
TRANSCRIPT_LINE_PATTERN = re.compile(r"^\s*{.*}\s*$")

# Pattern to extract hook execution events from transcript
HOOK_EVENT_PATTERN = re.compile(
    r'"(event|type)\s*:\s*"([^"]+)"'
)

# Pattern to extract hook name
HOOK_NAME_PATTERN = re.compile(
    r'"hook\s*name"\s*:\s*"([^"]+)"'
)

# Pattern to extract timestamps
TIMESTAMP_PATTERN = re.compile(
    r'"(timestamp|time)\s*:\s*"([^"]+)"'
)


class HookEvent:
    """Represents a single hook execution event from a transcript."""
    
    def __init__(
        self,
        event_type: str,
        hook_name: str,
        timestamp: Optional[datetime] = None,
        success: Optional[bool] = None,
        error: Optional[str] = None,
        duration_ms: Optional[int] = None,
    ):
        self.event_type = event_type
        self.hook_name = hook_name
        self.timestamp = timestamp
        self.success = success
        self.error = error
        self.duration_ms = duration_ms
    
    def __repr__(self) -> str:
        return f"HookEvent(type={self.event_type!r}, hook={self.hook_name!r}, ts={self.timestamp})"


class TranscriptParseError(Exception):
    """Raised when transcript parsing fails."""
    pass


def parse_transcript(
    raw_text: str,
) -> Dict[str, Any]:
    """Parse a session transcript file and extract hook execution patterns.
    
    Accepts transcript formats:
    - JSONL (one JSON object per line)
    - Single JSON array of events
    - Single JSON object with event data
    
    Returns a dict with parsed data including:
    - events: list of HookEvent objects
    - format: detected format type
    - error: parsing error message if any
    """
    if not raw_text or not raw_text.strip():
        return {
            "events": [],
            "format": "empty",
            "error": None,
        }
    
    lines = raw_text.strip().split("\n")
    
    # Try JSONL format first (one JSON object per line)
    jsonl_events = []
    jsonl_valid_lines = 0
    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            continue
        if TRANSCRIPT_LINE_PATTERN.match(line_stripped):
            try:
                obj = json.loads(line_stripped)
                jsonl_events.append(obj)
                jsonl_valid_lines += 1
            except json.JSONDecodeError:
                continue
    
    if jsonl_valid_lines > 0:
        return _parse_jsonl_events(jsonl_events, raw_text)
    
    # Try single JSON array
    try:
        data = json.loads(raw_text.strip())
        if isinstance(data, list):
            return _parse_jsonl_events(data, raw_text)
    except json.JSONDecodeError:
        pass
    
    # Try single JSON object
    try:
        data = json.loads(raw_text.strip())
        if isinstance(data, dict):
            return _parse_single_event(data, raw_text)
    except json.JSONDecodeError:
        pass
    
    return {
        "events": [],
        "format": "unknown",
        "error": "Could not parse transcript: no valid JSON found",
    }


def _parse_jsonl_events(
    events: List[Dict[str, Any]],
    raw_text: str,
) -> Dict[str, Any]:
    """Parse JSONL events into HookEvent objects."""
    hook_events: List[HookEvent] = []
    
    for i, event_data in enumerate(events):
        try:
            hook_event = _event_data_to_hook_event(event_data)
            if hook_event is not None:
                hook_events.append(hook_event)
        except (KeyError, TypeError, json.JSONDecodeError) as e:
            # Skip malformed entries but continue parsing
            continue
    
    return {
        "events": hook_events,
        "format": "jsonl",
        "error": None,
        "total_lines": len([l for l in raw_text.strip().split("\n") if l.strip()]),
        "parsed_events": len(hook_events),
    }


def _parse_single_event(
    data: Dict[str, Any],
    raw_text: str,
) -> Dict[str, Any]:
    """Parse a single JSON event object."""
    hook_event = _event_data_to_hook_event(data)
    
    return {
        "events": [hook_event] if hook_event else [],
        "format": "single_object",
        "error": None,
    }


def _event_data_to_hook_event(
    event_data: Dict[str, Any],
) -> Optional[HookEvent]:
    """Convert raw event dict to HookEvent, extracting known fields."""
    if not isinstance(event_data, dict):
        return None
    
    # Extract event type
    event_type = event_data.get("event") or event_data.get("type")
    if not event_type:
        return None
    
    # Extract hook name
    hook_name = event_data.get("hook_name") or event_data.get("hook")
    if not hook_name:
        # Try pattern extraction
        hook_name_match = re.search(HOOK_NAME_PATTERN, str(event_data))
        if hook_name_match:
            hook_name = hook_name_match.group(1)
        else:
            hook_name = "unknown_hook"
    
    # Extract timestamp
    timestamp_str = event_data.get("timestamp") or event_data.get("time")
    timestamp = None
    if timestamp_str:
        try:
            timestamp = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        except (ValueError, TypeError):
            timestamp = None
    
    # Extract success/failure status
    success = None
    error = None
    
    # Check for success field
    success = None
    if "success" in event_data:
        raw_success = event_data.get("success")
        # Normalize to boolean
        if isinstance(raw_success, bool):
            success = raw_success
        elif isinstance(raw_success, str):
            success = raw_success.strip().lower() in ("true", "yes", "1", "success", "completed", "ok")
        elif raw_success is not None:
            # Treat 1 as True, 0 as False
            try:
                success = bool(raw_success)
            except (ValueError, TypeError):
                success = None
        else:
            success = None
    elif "status" in event_data:
        status = event_data.get("status")
        success = status in ("success", "completed", "ok", True)
    
    # Check for error field
    if "error" in event_data:
        error = str(event_data.get("error"))
    elif "exception" in event_data:
        error = str(event_data.get("exception"))
    elif "message" in event_data:
        error = str(event_data.get("message"))
    
    # Extract duration
    duration_ms = None
    if "duration_ms" in event_data:
        duration_ms = event_data.get("duration_ms")
    elif "duration" in event_data:
        try:
            duration_ms = int(event_data.get("duration"))
        except (ValueError, TypeError):
            duration_ms = None
    
    return HookEvent(
        event_type=event_type,
        hook_name=hook_name,
        timestamp=timestamp,
        success=success,
        error=error,
        duration_ms=duration_ms,
    )


def extract_hook_execution_patterns(
    transcript_data: Dict[str, Any],
) -> Dict[str, Any]:
    """Extract hook execution patterns from parsed transcript data.
    
    Returns analysis including:
    - event counts by type
    - hook names involved
    - success/failure rates
    - error patterns
    - execution order
    """
    events = transcript_data.get("events", [])
    
    if not events:
        return {
            "event_counts_by_type": {},
            "unique_hooks": [],
            "success_rate": 0.0,
            "error_rate": 0.0,
            "errors": [],
            "execution_order": [],
        }
    
    # Count events by type
    event_counts: Dict[str, int] = {}
    hook_names: Set[str] = set()
    success_count = 0
    error_count = 0
    errors: List[str] = []
    
    for event in events:
        et = event.event_type
        event_counts[et] = event_counts.get(et, 0) + 1
        
        hook_names.add(event.hook_name)
        
        if event.success is True:
            success_count += 1
        elif event.success is False:
            error_count += 1
        if event.error:
            errors.append(f"{event.hook_name}: {event.error}")
    
    total = len(events)
    success_rate = success_count / total if total > 0 else 0.0
    error_rate = error_count / total if total > 0 else 0.0
    
    # Build execution order from timestamps
    execution_order: List[Dict[str, Any]] = []
    timed_events = [e for e in events if e.timestamp is not None]
    timed_events.sort(key=lambda e: e.timestamp)
    
    for event in timed_events:
        execution_order.append({
            "hook_name": event.hook_name,
            "event_type": event.event_type,
            "timestamp": event.timestamp.isoformat() if event.timestamp else None,
        })
    
    return {
        "event_counts_by_type": event_counts,
        "unique_hooks": sorted(hook_names),
        "success_rate": round(success_rate, 4),
        "error_rate": round(error_rate, 4),
        "errors": errors[:50],  # Cap at 50 errors
        "execution_order": execution_order,
    }


def detect_skipped_hooks(
    transcript_data: Dict[str, Any],
    expected_hooks: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Detect hooks that were expected but not executed in the transcript.
    
    Args:
        transcript_data: Parsed transcript data
        expected_hooks: List of hook names that should have been executed
    
    Returns:
        Dict with skipped hooks and coverage info
    """
    events = transcript_data.get("events", [])
    executed_hooks: Set[str] = {e.hook_name for e in events}
    
    if expected_hooks is None:
        # Return basic info if no expected hooks provided
        return {
            "executed_hooks": sorted(executed_hooks),
            "total_executed": len(executed_hooks),
            "skipped": [],
            "coverage_pct": 100.0 if executed_hooks else 0.0,
        }
    
    skipped = [h for h in expected_hooks if h not in executed_hooks]
    coverage = (
        (len(executed_hooks) / len(expected_hooks) * 100) 
        if expected_hooks else 0.0
    )
    
    return {
        "executed_hooks": sorted(executed_hooks),
        "total_executed": len(executed_hooks),
        "expected_hooks": sorted(expected_hooks),
        "skipped": sorted(skipped),
        "coverage_pct": round(coverage, 2),
    }



def generate_session_quality_report(
    raw_text: str,
    expected_hooks: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Generate a comprehensive session quality report from raw transcript text.
    
    This function orchestrates the full analysis pipeline:
    1. Parse the transcript file
    2. Extract hook execution patterns
    3. Detect skipped/failed hooks
    4. Synthesize a quality assessment
    
    Args:
        raw_text: Raw transcript text content
        expected_hooks: Optional list of hook names that should have been executed
    
    Returns:
        Dict containing comprehensive session quality metrics including:
        - parse_status: whether parsing succeeded
        - total_events: number of events parsed
        - unique_hooks: set of hook names involved
        - success_rate: proportion of successful hook executions
        - error_rate: proportion of hook executions with errors
        - skipped_hooks: hooks that were expected but not executed
        - coverage_percentage: percentage of expected hooks that were executed
        - execution_order: chronological list of hook executions
        - error_summary: list of hook errors encountered
        - overall_quality_score: composite quality metric (0.0-1.0)
    """
    # Step 1: Parse the transcript
    parsed = parse_transcript(raw_text)
    
    # Step 2: Extract hook execution patterns
    if parsed.get("events") and parsed.get("format") != "unknown":
        patterns = extract_hook_execution_patterns(parsed)
    else:
        patterns = {
            "event_counts_by_type": {},
            "unique_hooks": [],
            "success_rate": 0.0,
            "error_rate": 0.0,
            "errors": [],
            "execution_order": [],
        }
    
    # Step 3: Detect skipped hooks
    skipped = detect_skipped_hooks(parsed, expected_hooks=expected_hooks)
    
    # Step 4: Compute overall quality score
    # Base score from success rate, adjusted by coverage
    success_rate = patterns.get("success_rate", 0.0)
    coverage = skipped.get("coverage_pct", 0.0) / 100.0
    error_rate = patterns.get("error_rate", 0.0)
    
    # Quality = success * coverage - error_penalty
    penalty = error_rate * 0.5  # Errors are half as bad as failures
    overall_quality = max(0.0, min(1.0, success_rate * coverage - penalty + 0.5))
    
    return {
        "parse_status": parsed.get("error") is None,
        "total_events": parsed.get("parsed_events", 0) or len(parsed.get("events", [])),
        "format": parsed.get("format", "unknown"),
        "unique_hooks": patterns.get("unique_hooks", []),
        "success_rate": patterns.get("success_rate", 0.0),
        "error_rate": patterns.get("error_rate", 0.0),
        "skipped_hooks": skipped.get("skipped", []),
        "coverage_percentage": skipped.get("coverage_pct", 0.0),
        "execution_order": patterns.get("execution_order", []),
        "error_summary": patterns.get("errors", [])[:20],  # Top 20 errors
        "overall_quality_score": round(overall_quality, 4),
    }
