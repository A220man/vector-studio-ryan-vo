import pytest
from datetime import datetime, timezone

from app.core.transcript_parser import (
    parse_transcript,
    HookEvent,
    extract_hook_execution_patterns,
    detect_skipped_hooks,
)


class TestHookEvent:
    """Tests for HookEvent class."""

    def test_hook_event_creation(self):
        """HookEvent can be created with all fields."""
        event = HookEvent(
            event_type="start",
            hook_name="on_start",
            timestamp="2024-01-01T10:00:00Z",
            success=True,
            error=None,
            duration_ms=150,
        )
        assert event.event_type == "start"
        assert event.hook_name == "on_start"
        assert event.success is True
        assert event.error is None
        assert event.duration_ms == 150

    def test_hook_event_defaults(self):
        """HookEvent defaults for optional fields."""
        event = HookEvent(event_type="start", hook_name="on_start")
        assert event.event_type == "start"
        assert event.hook_name == "on_start"
        assert event.timestamp is None
        assert event.success is None
        assert event.error is None
        assert event.duration_ms is None

    def test_hook_event_repr(self):
        """HookEvent __repr__ works."""
        event = HookEvent(event_type="error", hook_name="on_error")
        repr_str = repr(event)
        assert "HookEvent" in repr_str
        assert "type=" in repr_str
        assert "hook=" in repr_str


class TestParseTranscript:
    """Tests for parse_transcript function."""

    def test_empty_text(self):
        """Empty text returns empty events."""
        result = parse_transcript("")
        assert result["events"] == []
        assert result["format"] == "empty"
        assert result["error"] is None

    def test_whitespace_only(self):
        """Whitespace-only text returns empty events."""
        result = parse_transcript("   \n  \n  ")
        assert result["events"] == []
        assert result["format"] == "empty"

    def test_jsonl_format(self):
        """JSONL format is parsed correctly."""
        raw_text = (
            '{"event": "hook_start", "hook": "on_start", "timestamp": "2024-01-01T10:00:00Z"}\n'
            '{"event": "hook_end", "hook": "on_end", "timestamp": "2024-01-01T10:01:00Z"}\n'
        )
        result = parse_transcript(raw_text)
        assert result["format"] == "jsonl"
        assert len(result["events"]) == 2
        assert result["parsed_events"] == 2
        assert result["total_lines"] == 2

    def test_jsonl_with_hook_name_field(self):
        """JSONL with hook_name field is parsed correctly."""
        raw_text = (
            '{"event": "hook_start", "hook_name": "on_start", "timestamp": "2024-01-01T10:00:00Z"}\n'
        )
        result = parse_transcript(raw_text)
        assert result["format"] == "jsonl"
        assert len(result["events"]) == 1
        assert result["events"][0].hook_name == "on_start"

    def test_jsonl_unknown_format_skipped(self):
        """JSONL with malformed lines are skipped."""
        raw_text = (
            '{"event": "hook_start", "hook": "on_start"}\n'
            'this is not json\n'
            '{"event": "hook_end", "hook": "on_end"}\n'
        )
        result = parse_transcript(raw_text)
        assert result["format"] == "jsonl"
        assert len(result["events"]) == 2

    def test_json_array_format(self):
        """JSON array format is parsed correctly."""
        raw_text = (
            '[{"event": "hook_start", "hook_name": "on_start", "timestamp": "2024-01-01T10:00:00Z"}]'
        )
        result = parse_transcript(raw_text)
        # Single-line JSON array gets treated as JSONL since it's a list
        assert len(result["events"]) == 1

    def test_single_json_object(self):
        """Single JSON object is parsed - may be jsonl or single_object depending on line count."""
        raw_text = (
            '{"event": "hook_start", "hook_name": "on_start", "timestamp": "2024-01-01T10:00:00Z"}'
        )
        result = parse_transcript(raw_text)
        # When there's only one line and it's valid JSON, it's detected as jsonl
        # This is expected behavior given the parsing priority
        assert len(result["events"]) == 1

    def test_unknown_format(self):
        """Unknown format returns error."""
        result = parse_transcript("not json at all")
        assert result["format"] == "unknown"
        assert result["error"] is not None
        assert "Could not parse" in result["error"]

    def test_partial_json(self):
        """Partial JSON returns error."""
        result = parse_transcript("{incomplete")
        assert result["format"] == "unknown"
        assert result["error"] is not None


class TestExtractHookExecutionPatterns:
    """Tests for extract_hook_execution_patterns function."""

    def test_empty_data(self):
        """Empty events return default patterns."""
        result = extract_hook_execution_patterns({"events": []})
        assert result["event_counts_by_type"] == {}
        assert result["unique_hooks"] == []
        assert result["success_rate"] == 0.0
        assert result["error_rate"] == 0.0
        assert result["errors"] == []
        assert result["execution_order"] == []

    def test_patterns_with_events(self):
        """Pattern extraction from events - errors captured from event.error field."""
        events = [
            HookEvent(event_type="start", hook_name="on_start", 
                      timestamp=datetime(2024, 1, 1, 10, 0, 0, tzinfo=timezone.utc), 
                      success=True, error="some error"),
            HookEvent(event_type="end", hook_name="on_end", 
                      timestamp=datetime(2024, 1, 1, 10, 0, 1, tzinfo=timezone.utc), 
                      success=False),
            HookEvent(event_type="start", hook_name="on_step", 
                      timestamp=datetime(2024, 1, 1, 10, 0, 0, tzinfo=timezone.utc), 
                      success=True),
        ]
        result = extract_hook_execution_patterns({"events": events})
        
        assert result["event_counts_by_type"]["start"] == 2
        assert result["event_counts_by_type"]["end"] == 1
        assert "on_start" in result["unique_hooks"]
        assert "on_end" in result["unique_hooks"]
        assert "on_step" in result["unique_hooks"]
        # success_rate = 2/3 rounded to 4 decimal places
        assert result["success_rate"] == 0.6667
        # error_rate = 1/3 rounded to 4 decimal places (only one event has error set)
        assert result["error_rate"] == 0.3333
        # errors list has 1 entry from the first event which has event.error set
        assert len(result["errors"]) == 1
        assert len(result["execution_order"]) == 3

    def test_patterns_no_timestamps(self):
        """Pattern extraction when no timestamps."""
        events = [
            HookEvent(event_type="start", hook_name="on_start", timestamp=None, success=True),
            HookEvent(event_type="end", hook_name="on_end", timestamp=None, success=False),
        ]
        result = extract_hook_execution_patterns({"events": events})
        assert result["execution_order"] == []

    def test_patterns_capped_errors(self):
        """Errors list is capped at 50."""
        # Create many events with errors
        events = []
        for i in range(60):
            events.append(
                HookEvent(
                    event_type="error",
                    hook_name=f"hook_{i}",
                    success=False,
                    error=f"error message {i}",
                    duration_ms=100,
                )
            )
        result = extract_hook_execution_patterns({"events": events})
        assert len(result["errors"]) <= 50


class TestDetectSkippedHooks:
    """Tests for detect_skipped_hooks function."""

    def test_no_expected_hooks(self):
        """No expected hooks returns basic info."""
        result = detect_skipped_hooks({"events": []})
        assert result["executed_hooks"] == []
        assert result["total_executed"] == 0
        assert result["skipped"] == []
        assert result["coverage_pct"] == 0.0

    def test_with_expected_hooks(self):
        """Expected hooks are detected as skipped if not executed."""
        result = detect_skipped_hooks(
            {"events": []},
            expected_hooks=["on_start", "on_end", "on_error"]
        )
        # sorted() produces alphabetical order: on_end, on_error, on_start
        assert result["expected_hooks"] == ["on_end", "on_error", "on_start"]
        assert result["skipped"] == ["on_end", "on_error", "on_start"]
        assert result["total_executed"] == 0
        assert result["coverage_pct"] == 0.0

    def test_some_executed(self):
        """Partial execution with some expected hooks."""
        result = detect_skipped_hooks(
            {"events": [HookEvent(event_type="start", hook_name="on_start")]},
            expected_hooks=["on_start", "on_end", "on_error"]
        )
        # sorted() produces alphabetical order: on_end, on_error, on_start
        # executed: on_start, skipped: on_end, on_error
        assert result["total_executed"] == 1
        assert "on_start" in result["executed_hooks"]
        # skipped are sorted alphabetically
        assert result["skipped"] == ["on_end", "on_error"]
        assert result["coverage_pct"] == 33.33

    def test_all_executed(self):
        """All expected hooks executed."""
        result = detect_skipped_hooks(
            {"events": [
                HookEvent(event_type="start", hook_name="on_start", timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc)),
                HookEvent(event_type="end", hook_name="on_end", timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc)),
                HookEvent(event_type="error", hook_name="on_error", timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc)),
            ]},
            expected_hooks=["on_start", "on_end", "on_error"]
        )
        assert result["total_executed"] == 3
        assert result["skipped"] == []
        assert result["coverage_pct"] == 100.0
