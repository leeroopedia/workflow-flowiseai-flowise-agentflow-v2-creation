"""
Agentflow node model.

Represents a single node on the V2 agent canvas, including its type,
configuration parameters, input/output anchors, and position.
"""

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class NodeType(str, Enum):
    """Available agentflow V2 node types."""

    START = "startAgentflow"
    AGENT = "agentAgentflow"
    CONDITION = "conditionAgentflow"
    CONDITION_AGENT = "conditionAgentAgentflow"
    ITERATION = "iterationAgentflow"
    HUMAN_INPUT = "humanInputAgentflow"
    END = "endAgentflow"
    STICKY_NOTE = "stickyNoteAgentflow"


# Mapping from node type to canvas rendering type
CANVAS_TYPE_MAP = {
    NodeType.ITERATION: "iteration",
    NodeType.STICKY_NOTE: "stickyNote",
}


@dataclass
class AgentflowNode:
    """A node in an agentflow graph.

    Args:
        name: Component name (e.g. ``agentAgentflow``).
        label: Display label for the node.
        node_id: Unique node identifier. Auto-generated if not provided.
        position: Canvas position as ``{"x": float, "y": float}``.
        inputs: Parameter values keyed by parameter name.
        input_params: Parameter definitions for the node's configuration form.
        input_anchors: Connection input definitions.
        output_anchors: Connection output definitions.
        parent_node: ID of the parent iteration node, if inside one.
        category: Node category (e.g. ``"Agent Flows"``).
        version: Component version number.
    """

    name: str
    label: str = ""
    node_id: str = ""
    position: Dict[str, float] = field(default_factory=lambda: {"x": 0, "y": 0})
    inputs: Dict[str, Any] = field(default_factory=dict)
    input_params: List[Dict[str, Any]] = field(default_factory=list)
    input_anchors: List[Dict[str, Any]] = field(default_factory=list)
    output_anchors: List[Dict[str, Any]] = field(default_factory=list)
    parent_node: Optional[str] = None
    category: str = "Agent Flows"
    version: float = 1.0

    def __post_init__(self) -> None:
        if not self.node_id:
            self.node_id = f"{self.name}_{uuid.uuid4().hex[:8]}"
        if not self.label:
            self.label = self.name

    @property
    def canvas_type(self) -> str:
        """Get the ReactFlow node type for canvas rendering."""
        try:
            node_type = NodeType(self.name)
            return CANVAS_TYPE_MAP.get(node_type, "agentFlow")
        except ValueError:
            return "agentFlow"

    def to_reactflow(self) -> Dict[str, Any]:
        """Serialize to a ReactFlow-compatible node object.

        Returns:
            Dict matching the ReactFlow node schema used by Flowise.
        """
        node_data = {
            "id": self.node_id,
            "position": self.position,
            "type": self.canvas_type,
            "data": {
                "id": self.node_id,
                "label": self.label,
                "name": self.name,
                "type": self.canvas_type,
                "category": self.category,
                "version": self.version,
                "inputs": self.inputs,
                "inputParams": self.input_params,
                "inputAnchors": self.input_anchors,
                "outputAnchors": self.output_anchors,
                "selected": False,
            },
        }
        if self.parent_node:
            node_data["parentNode"] = self.parent_node
            node_data["extent"] = "parent"
        return node_data

    @classmethod
    def from_reactflow(cls, data: Dict[str, Any]) -> "AgentflowNode":
        """Deserialize from a ReactFlow node object.

        Args:
            data: ReactFlow node dict.

        Returns:
            New :class:`AgentflowNode` instance.
        """
        node_data = data.get("data", {})
        return cls(
            name=node_data.get("name", ""),
            label=node_data.get("label", ""),
            node_id=data.get("id", ""),
            position=data.get("position", {"x": 0, "y": 0}),
            inputs=node_data.get("inputs", {}),
            input_params=node_data.get("inputParams", []),
            input_anchors=node_data.get("inputAnchors", []),
            output_anchors=node_data.get("outputAnchors", []),
            parent_node=data.get("parentNode"),
            category=node_data.get("category", "Agent Flows"),
            version=node_data.get("version", 1.0),
        )
