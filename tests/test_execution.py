"""Tests for the execution monitor."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.execution.monitor import ExecutionMonitor, ExecutionStatus


class TestExecutionMonitor:
    """Tests for ExecutionMonitor."""

    def test_initial_state(self):
        monitor = ExecutionMonitor()
        assert not monitor.is_complete
        assert not monitor.has_errors

    def test_update_node_status(self):
        monitor = ExecutionMonitor()
        monitor.update_node_status("node_0", ExecutionStatus.INPROGRESS)
        assert "node_0" in monitor.node_executions
        assert monitor.node_executions["node_0"].status == ExecutionStatus.INPROGRESS
        assert not monitor.is_complete

    def test_completion(self):
        monitor = ExecutionMonitor()
        monitor.update_node_status("node_0", ExecutionStatus.INPROGRESS)
        monitor.update_node_status("node_0", ExecutionStatus.FINISHED)
        assert monitor.is_complete
        assert not monitor.has_errors

    def test_error_detection(self):
        monitor = ExecutionMonitor()
        monitor.update_node_status(
            "node_0",
            ExecutionStatus.ERROR,
            error="Something went wrong",
        )
        assert monitor.is_complete
        assert monitor.has_errors

    def test_summary(self):
        monitor = ExecutionMonitor()
        monitor.update_node_status("node_0", ExecutionStatus.FINISHED)
        monitor.update_node_status(
            "node_1",
            ExecutionStatus.ERROR,
            error="Failed",
        )
        summary = monitor.get_summary()
        assert summary["total_nodes"] == 2
        assert summary["status_counts"]["FINISHED"] == 1
        assert summary["status_counts"]["ERROR"] == 1
        assert len(summary["errors"]) == 1
        assert summary["is_complete"] is True

    def test_callback(self):
        monitor = ExecutionMonitor()
        events = []
        monitor.on_status_update(lambda nid, st: events.append((nid, st)))

        monitor.update_node_status("node_0", ExecutionStatus.INPROGRESS)
        monitor.update_node_status("node_0", ExecutionStatus.FINISHED)

        assert len(events) == 2
        assert events[0] == ("node_0", ExecutionStatus.INPROGRESS)
        assert events[1] == ("node_0", ExecutionStatus.FINISHED)

    def test_duration_tracking(self):
        monitor = ExecutionMonitor()
        monitor.update_node_status("node_0", ExecutionStatus.INPROGRESS)

        # Simulate time passing by manually setting times
        ex = monitor.node_executions["node_0"]
        ex.start_time = 1000.0
        ex.end_time = 1002.5
        ex.status = ExecutionStatus.FINISHED

        assert ex.duration_ms == 2500.0
