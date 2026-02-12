"""
Execution monitor.

Tracks the real-time execution status of agentflow nodes
via socket.io events or polling, mirroring the
``onAgentflowNodeStatusUpdate`` handler from ReactFlowContext.
"""

import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class ExecutionStatus(str, Enum):
    """Possible execution statuses for an agentflow node."""

    INPROGRESS = "INPROGRESS"
    FINISHED = "FINISHED"
    ERROR = "ERROR"
    TIMEOUT = "TIMEOUT"
    STOPPED = "STOPPED"
    TERMINATED = "TERMINATED"


@dataclass
class NodeExecution:
    """Execution record for a single node.

    Args:
        node_id: The node's unique identifier.
        status: Current execution status.
        start_time: Execution start timestamp.
        end_time: Execution end timestamp.
        output: Node output data.
        error: Error message if status is ERROR.
        token_usage: Token consumption metrics.
    """

    node_id: str
    status: ExecutionStatus = ExecutionStatus.INPROGRESS
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    output: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    token_usage: Optional[Dict[str, int]] = None

    @property
    def duration_ms(self) -> Optional[float]:
        """Calculate execution duration in milliseconds."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time) * 1000
        return None


@dataclass
class ExecutionMonitor:
    """Monitors agentflow execution by tracking per-node status updates.

    Can be used with callbacks for real-time status updates or polled
    for the latest state.

    Example::

        monitor = ExecutionMonitor()
        monitor.on_status_update(lambda node_id, status: print(f"{node_id}: {status}"))

        # Feed events from socket.io or polling
        monitor.update_node_status("agent_0", ExecutionStatus.INPROGRESS)
        monitor.update_node_status("agent_0", ExecutionStatus.FINISHED, output={...})

        # Check overall status
        print(monitor.is_complete)  # True if all nodes finished/errored
    """

    node_executions: Dict[str, NodeExecution] = field(default_factory=dict)
    _callbacks: List[Callable] = field(default_factory=list, repr=False)

    def on_status_update(
        self, callback: Callable[[str, ExecutionStatus], None]
    ) -> None:
        """Register a callback for node status changes.

        Args:
            callback: Function called with ``(node_id, status)`` on each update.
        """
        self._callbacks.append(callback)

    def update_node_status(
        self,
        node_id: str,
        status: ExecutionStatus,
        output: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        token_usage: Optional[Dict[str, int]] = None,
    ) -> None:
        """Update the execution status of a node.

        Mirrors the ``onAgentflowNodeStatusUpdate`` handler from
        ``ReactFlowContext.jsx``.

        Args:
            node_id: The node's unique identifier.
            status: New execution status.
            output: Optional output data from the node.
            error: Optional error message.
            token_usage: Optional token usage metrics.
        """
        now = time.time()

        if node_id not in self.node_executions:
            self.node_executions[node_id] = NodeExecution(
                node_id=node_id,
                status=status,
                start_time=now,
            )
        else:
            self.node_executions[node_id].status = status

        execution = self.node_executions[node_id]
        if output is not None:
            execution.output = output
        if error is not None:
            execution.error = error
        if token_usage is not None:
            execution.token_usage = token_usage

        # Mark end time for terminal statuses
        if status in (
            ExecutionStatus.FINISHED,
            ExecutionStatus.ERROR,
            ExecutionStatus.TIMEOUT,
            ExecutionStatus.STOPPED,
            ExecutionStatus.TERMINATED,
        ):
            execution.end_time = now

        logger.info("Node %s -> %s", node_id, status.value)

        for callback in self._callbacks:
            try:
                callback(node_id, status)
            except Exception:
                logger.exception("Error in status callback")

    @property
    def is_complete(self) -> bool:
        """Check if all tracked nodes have reached a terminal status."""
        if not self.node_executions:
            return False
        terminal = {
            ExecutionStatus.FINISHED,
            ExecutionStatus.ERROR,
            ExecutionStatus.TIMEOUT,
            ExecutionStatus.STOPPED,
            ExecutionStatus.TERMINATED,
        }
        return all(
            ex.status in terminal for ex in self.node_executions.values()
        )

    @property
    def has_errors(self) -> bool:
        """Check if any node execution resulted in an error."""
        return any(
            ex.status == ExecutionStatus.ERROR
            for ex in self.node_executions.values()
        )

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the execution state.

        Returns:
            Dict with counts by status, total duration, and error details.
        """
        status_counts: Dict[str, int] = {}
        total_duration_ms = 0.0
        errors: List[Dict[str, str]] = []

        for ex in self.node_executions.values():
            status_counts[ex.status.value] = (
                status_counts.get(ex.status.value, 0) + 1
            )
            if ex.duration_ms:
                total_duration_ms += ex.duration_ms
            if ex.error:
                errors.append({"node_id": ex.node_id, "error": ex.error})

        return {
            "total_nodes": len(self.node_executions),
            "status_counts": status_counts,
            "total_duration_ms": round(total_duration_ms, 2),
            "errors": errors,
            "is_complete": self.is_complete,
        }
