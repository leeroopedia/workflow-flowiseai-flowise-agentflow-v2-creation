"""
Agentflow graph model.

High-level representation of a complete agentflow: nodes, edges,
and viewport state, with serialization to the Flowise flowData format.
"""

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.models.edge import AgentflowEdge
from src.models.node import AgentflowNode


@dataclass
class AgentflowGraph:
    """A complete agentflow graph.

    Args:
        nodes: List of nodes in the flow.
        edges: List of edges connecting the nodes.
        viewport: Canvas viewport state (zoom and pan).
    """

    nodes: List[AgentflowNode] = field(default_factory=list)
    edges: List[AgentflowEdge] = field(default_factory=list)
    viewport: Dict[str, float] = field(
        default_factory=lambda: {"x": 0, "y": 0, "zoom": 1.0}
    )

    def add_node(self, node: AgentflowNode) -> None:
        """Add a node to the graph.

        Args:
            node: The node to add.
        """
        self.nodes.append(node)

    def add_edge(self, edge: AgentflowEdge) -> None:
        """Add an edge to the graph.

        Args:
            edge: The edge to add.
        """
        self.edges.append(edge)

    def find_node(self, node_id: str) -> Optional[AgentflowNode]:
        """Find a node by its ID.

        Args:
            node_id: The node's unique identifier.

        Returns:
            The node if found, otherwise ``None``.
        """
        for node in self.nodes:
            if node.node_id == node_id:
                return node
        return None

    def to_flow_data(self) -> Dict[str, Any]:
        """Serialize to the Flowise ``flowData`` format.

        Returns:
            Dict with ``nodes``, ``edges``, and ``viewport`` keys,
            matching the format produced by ``reactFlowInstance.toObject()``.
        """
        return {
            "nodes": [node.to_reactflow() for node in self.nodes],
            "edges": [edge.to_reactflow() for edge in self.edges],
            "viewport": self.viewport,
        }

    def to_json(self) -> str:
        """Serialize to a JSON string (the format stored in the database).

        Returns:
            JSON string of the flow data.
        """
        return json.dumps(self.to_flow_data())

    @classmethod
    def from_flow_data(cls, data: Dict[str, Any]) -> "AgentflowGraph":
        """Deserialize from a Flowise ``flowData`` dict.

        Args:
            data: Parsed flowData object.

        Returns:
            New :class:`AgentflowGraph` instance.
        """
        nodes = [
            AgentflowNode.from_reactflow(n) for n in data.get("nodes", [])
        ]
        edges = [
            AgentflowEdge.from_reactflow(e) for e in data.get("edges", [])
        ]
        viewport = data.get("viewport", {"x": 0, "y": 0, "zoom": 1.0})
        return cls(nodes=nodes, edges=edges, viewport=viewport)

    @classmethod
    def from_json(cls, json_str: str) -> "AgentflowGraph":
        """Deserialize from a JSON string.

        Args:
            json_str: JSON-encoded flowData.

        Returns:
            New :class:`AgentflowGraph` instance.
        """
        return cls.from_flow_data(json.loads(json_str))
