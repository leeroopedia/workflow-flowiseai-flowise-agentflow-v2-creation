"""
Agentflow graph builder.

Fluent API for constructing agentflow graphs programmatically with
automatic node initialization, edge validation, and layout.
"""

import logging
from typing import Any, Dict, Optional

from src.graph.validator import validate_connection, would_create_cycle
from src.models.edge import AgentflowEdge
from src.models.flow import AgentflowGraph
from src.models.node import AgentflowNode, NodeType

logger = logging.getLogger(__name__)

# Default node colors used for gradient edges
NODE_COLORS: Dict[str, str] = {
    NodeType.START: "#6366f1",
    NodeType.AGENT: "#8b5cf6",
    NodeType.CONDITION: "#f59e0b",
    NodeType.CONDITION_AGENT: "#f59e0b",
    NodeType.ITERATION: "#06b6d4",
    NodeType.HUMAN_INPUT: "#10b981",
    NodeType.END: "#ef4444",
    NodeType.STICKY_NOTE: "#fbbf24",
}

# Vertical spacing between auto-laid-out nodes
_VERTICAL_SPACING = 150
_HORIZONTAL_SPACING = 250


class AgentflowBuilder:
    """Fluent builder for constructing agentflow graphs.

    Example::

        graph = (
            AgentflowBuilder()
            .add_start_node()
            .add_agent_node("researcher", system_message="Search the web...")
            .add_agent_node("writer", system_message="Write a report...")
            .connect("startAgentflow_0", "agentAgentflow_researcher")
            .connect("agentAgentflow_researcher", "agentAgentflow_writer")
            .build()
        )
    """

    def __init__(self) -> None:
        self._graph = AgentflowGraph()
        self._node_counter: Dict[str, int] = {}
        self._next_y = 100.0

    def _make_node_id(self, name: str, suffix: Optional[str] = None) -> str:
        """Generate a unique node ID."""
        if suffix:
            return f"{name}_{suffix}"
        count = self._node_counter.get(name, 0)
        self._node_counter[name] = count + 1
        return f"{name}_{count}"

    def _next_position(self) -> Dict[str, float]:
        """Get the next auto-layout position."""
        pos = {"x": 400.0, "y": self._next_y}
        self._next_y += _VERTICAL_SPACING
        return pos

    def add_start_node(self) -> "AgentflowBuilder":
        """Add the required start node to the graph.

        Every agentflow must have exactly one start node.

        Returns:
            Self for chaining.
        """
        # Check there isn't already a start node
        for node in self._graph.nodes:
            if node.name == NodeType.START:
                logger.warning("Start node already exists, skipping")
                return self

        node = AgentflowNode(
            name=NodeType.START,
            label="Start",
            node_id=self._make_node_id(NodeType.START),
            position={"x": 400.0, "y": 50.0},
        )
        self._graph.add_node(node)
        return self

    def add_agent_node(
        self,
        label: str,
        system_message: str = "",
        model: str = "",
        tools: Optional[list] = None,
        position: Optional[Dict[str, float]] = None,
        node_id_suffix: Optional[str] = None,
    ) -> "AgentflowBuilder":
        """Add an LLM agent node.

        Args:
            label: Display label for the node.
            system_message: System prompt for the agent.
            model: LLM model name to use.
            tools: List of tool names to attach.
            position: Canvas position. Auto-calculated if not provided.
            node_id_suffix: Custom suffix for the node ID.

        Returns:
            Self for chaining.
        """
        inputs: Dict[str, Any] = {}
        if system_message:
            inputs["systemMessage"] = system_message
        if model:
            inputs["agentModel"] = model
        if tools:
            inputs["tools"] = tools

        node = AgentflowNode(
            name=NodeType.AGENT,
            label=label,
            node_id=self._make_node_id(NodeType.AGENT, node_id_suffix),
            position=position or self._next_position(),
            inputs=inputs,
        )
        self._graph.add_node(node)
        return self

    def add_condition_node(
        self,
        label: str,
        condition_function: str = "",
        branches: int = 2,
        position: Optional[Dict[str, float]] = None,
    ) -> "AgentflowBuilder":
        """Add a conditional branching node.

        Args:
            label: Display label.
            condition_function: JavaScript function body for evaluation.
            branches: Number of output branches.
            position: Canvas position.

        Returns:
            Self for chaining.
        """
        inputs: Dict[str, Any] = {}
        if condition_function:
            inputs["conditionFunction"] = condition_function
        inputs["branches"] = branches

        node = AgentflowNode(
            name=NodeType.CONDITION,
            label=label,
            node_id=self._make_node_id(NodeType.CONDITION),
            position=position or self._next_position(),
            inputs=inputs,
        )
        self._graph.add_node(node)
        return self

    def add_iteration_node(
        self,
        label: str,
        position: Optional[Dict[str, float]] = None,
    ) -> "AgentflowBuilder":
        """Add an iteration (loop) container node.

        Child nodes can be placed inside by setting their ``parent_node``
        to this node's ID.

        Args:
            label: Display label.
            position: Canvas position.

        Returns:
            Self for chaining.
        """
        node = AgentflowNode(
            name=NodeType.ITERATION,
            label=label,
            node_id=self._make_node_id(NodeType.ITERATION),
            position=position or self._next_position(),
        )
        self._graph.add_node(node)
        return self

    def add_human_input_node(
        self,
        label: str = "Human Approval",
        position: Optional[Dict[str, float]] = None,
    ) -> "AgentflowBuilder":
        """Add a human-in-the-loop approval gate.

        Creates a node with two output paths: ``proceed`` and ``reject``.

        Args:
            label: Display label.
            position: Canvas position.

        Returns:
            Self for chaining.
        """
        node = AgentflowNode(
            name=NodeType.HUMAN_INPUT,
            label=label,
            node_id=self._make_node_id(NodeType.HUMAN_INPUT),
            position=position or self._next_position(),
        )
        self._graph.add_node(node)
        return self

    def add_end_node(
        self,
        position: Optional[Dict[str, float]] = None,
    ) -> "AgentflowBuilder":
        """Add a flow termination node.

        Args:
            position: Canvas position.

        Returns:
            Self for chaining.
        """
        node = AgentflowNode(
            name=NodeType.END,
            label="End",
            node_id=self._make_node_id(NodeType.END),
            position=position or self._next_position(),
        )
        self._graph.add_node(node)
        return self

    def connect(
        self,
        source_id: str,
        target_id: str,
        source_handle: Optional[str] = None,
        target_handle: Optional[str] = None,
        label: Optional[str] = None,
    ) -> "AgentflowBuilder":
        """Connect two nodes with an edge.

        Validates the connection: prevents self-connections and cycles.

        Args:
            source_id: Source node ID.
            target_id: Target node ID.
            source_handle: Output handle ID. Defaults to ``{source_id}-output-0``.
            target_handle: Input handle ID. Defaults to ``{target_id}-input-0``.
            label: Optional edge label (branch number or proceed/reject).

        Returns:
            Self for chaining.

        Raises:
            ValueError: If the connection is invalid (self-loop or creates a cycle).
        """
        if not validate_connection(source_id, target_id, self._graph):
            raise ValueError(
                f"Invalid connection: {source_id} -> {target_id} "
                "(self-loop or would create a cycle)"
            )

        if source_handle is None:
            source_handle = f"{source_id}-output-0"
        if target_handle is None:
            target_handle = f"{target_id}-input-0"

        # Determine gradient colors from node types
        source_node = self._graph.find_node(source_id)
        target_node = self._graph.find_node(target_id)

        source_color = "#6366f1"
        target_color = "#6366f1"
        if source_node:
            source_color = NODE_COLORS.get(source_node.name, "#6366f1")
        if target_node:
            target_color = NODE_COLORS.get(target_node.name, "#6366f1")

        edge = AgentflowEdge(
            source=source_id,
            source_handle=source_handle,
            target=target_id,
            target_handle=target_handle,
            label=label,
            source_color=source_color,
            target_color=target_color,
        )
        self._graph.add_edge(edge)
        return self

    def build(self) -> AgentflowGraph:
        """Build and return the agentflow graph.

        Returns:
            Constructed :class:`AgentflowGraph`.
        """
        return self._graph
