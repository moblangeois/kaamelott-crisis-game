"""
Tests for game logging module.
"""

import json
import os
import tempfile
from pathlib import Path

import pytest


class TestGameLogger:
    """Test GameLogger class functionality."""

    def test_logger_creates_logs_directory(self):
        """Logger should create logs directory if it doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            logs_path = os.path.join(tmpdir, "test_logs")

            from game_logger import GameLogger
            logger = GameLogger(logs_dir=logs_path)

            assert os.path.exists(logs_path)

    def test_start_session_creates_session(self):
        """Starting a session should initialize session data."""
        with tempfile.TemporaryDirectory() as tmpdir:
            from game_logger import GameLogger
            logger = GameLogger(logs_dir=tmpdir)

            session_id = logger.start_session("dragon_attack", "Attaque de Dragon")

            assert session_id is not None
            assert logger.current_session == session_id
            assert logger.session_data['mission']['id'] == "dragon_attack"

    def test_log_event_records_events(self):
        """log_event should add events to session data."""
        with tempfile.TemporaryDirectory() as tmpdir:
            from game_logger import GameLogger
            logger = GameLogger(logs_dir=tmpdir)

            logger.start_session("dragon_attack", "Test")
            logger.log_event("TEST_EVENT", {"key": "value"}, turn=1)

            events = logger.session_data['events']
            test_events = [e for e in events if e['type'] == 'TEST_EVENT']

            assert len(test_events) == 1
            assert test_events[0]['data']['key'] == 'value'
            assert test_events[0]['turn'] == 1

    def test_log_team_decision(self, sample_decisions):
        """log_team_decision should record team decisions."""
        with tempfile.TemporaryDirectory() as tmpdir:
            from game_logger import GameLogger
            logger = GameLogger(logs_dir=tmpdir)

            logger.start_session("dragon_attack", "Test")
            logger.log_team_decision(1, "Garde", "Test decision")

            events = logger.session_data['events']
            decision_events = [e for e in events if e['type'] == 'TEAM_DECISION']

            assert len(decision_events) == 1
            assert decision_events[0]['data']['team'] == 'Garde'
            assert decision_events[0]['data']['decision'] == 'Test decision'

    def test_log_indicators_change(self, sample_indicators):
        """log_indicators_change should record indicator changes."""
        with tempfile.TemporaryDirectory() as tmpdir:
            from game_logger import GameLogger
            logger = GameLogger(logs_dir=tmpdir)

            logger.start_session("dragon_attack", "Test")

            previous = {'sante': 3, 'argent': 3, 'renommee': 3}
            current = {'sante': 2, 'argent': 4, 'renommee': 3}

            logger.log_indicators_change(1, previous, current)

            events = logger.session_data['events']
            change_events = [e for e in events if e['type'] == 'INDICATORS_CHANGE']

            assert len(change_events) == 1
            changes = change_events[0]['data']['changes']
            assert 'sante' in changes
            assert changes['sante']['change'] == -1
            assert 'argent' in changes
            assert changes['argent']['change'] == 1

    def test_end_session_saves_file(self):
        """end_session should save session to JSON file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            from game_logger import GameLogger
            logger = GameLogger(logs_dir=tmpdir)

            session_id = logger.start_session("dragon_attack", "Test")
            logger.log_event("TEST", {"data": "test"})
            logger.end_session({"reason": "test_complete"})

            # Check JSON file exists
            json_file = Path(tmpdir) / f"{session_id}.json"
            assert json_file.exists()

            # Check JSON is valid
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            assert data['session_id'] == session_id
            assert data['final_result']['reason'] == 'test_complete'

    def test_end_session_generates_summary(self):
        """end_session should generate a text summary."""
        with tempfile.TemporaryDirectory() as tmpdir:
            from game_logger import GameLogger
            logger = GameLogger(logs_dir=tmpdir)

            session_id = logger.start_session("dragon_attack", "Test")
            logger.end_session()

            summary_file = Path(tmpdir) / f"{session_id}_summary.txt"
            assert summary_file.exists()

    def test_get_session_stats(self):
        """get_session_stats should return session statistics."""
        with tempfile.TemporaryDirectory() as tmpdir:
            from game_logger import GameLogger
            logger = GameLogger(logs_dir=tmpdir)

            logger.start_session("dragon_attack", "Test Mission")
            logger.log_event("EVENT1", {})
            logger.log_event("EVENT2", {})

            stats = logger.get_session_stats()

            assert stats['events_count'] >= 2
            assert stats['mission']['id'] == 'dragon_attack'


class TestGameLoggerEdgeCases:
    """Test edge cases and error handling."""

    def test_log_event_without_session(self):
        """Logging without an active session should not crash."""
        with tempfile.TemporaryDirectory() as tmpdir:
            from game_logger import GameLogger
            logger = GameLogger(logs_dir=tmpdir)

            # Should not raise exception
            logger.log_event("TEST", {"data": "test"})

    def test_end_session_without_start(self):
        """Ending session without starting should not crash."""
        with tempfile.TemporaryDirectory() as tmpdir:
            from game_logger import GameLogger
            logger = GameLogger(logs_dir=tmpdir)

            # Should not raise exception
            logger.end_session()

    def test_indicators_change_no_changes(self):
        """log_indicators_change with no changes should not log."""
        with tempfile.TemporaryDirectory() as tmpdir:
            from game_logger import GameLogger
            logger = GameLogger(logs_dir=tmpdir)

            logger.start_session("dragon_attack", "Test")
            initial_event_count = len(logger.session_data['events'])

            same = {'sante': 3, 'argent': 3, 'renommee': 3}
            logger.log_indicators_change(1, same, same.copy())

            # Should not add an INDICATORS_CHANGE event
            change_events = [e for e in logger.session_data['events']
                           if e['type'] == 'INDICATORS_CHANGE']
            assert len(change_events) == 0
