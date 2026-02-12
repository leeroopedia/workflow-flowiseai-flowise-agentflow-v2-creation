"""
Agentflow edge model.

Represents a connection between two nodes on the V2 agent canvas,
including support for conditional branch labels and gradient styling.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class AgentflowEdge:
    """An edge (connection) between two agentflow nodes.

    Args:
        source: Source node ID.
        source_handle: Output anchor handle ID on the source node.
        target: Target node ID.
        target_handle: Input anchor handle ID on the target node.
        label: Optional edge label (e.g. branch number or ``proceed``/``reject``).
        source_color: Gradient start color matching the source node.
        target_color: Gradient end color matching the target node.
    """

    source: str
    source_handle: str
    target: str
    target_handle: str
    label: Optional[str] = None
    source_color: str = "#6366f1"
    target_color: str = "#6366f1"

    @property
    def edge_id(self) -> str:
        """Generate a deterministic edge ID from the connection endpoints."""
        return f"{self.source}-{self.source_handle}-{self.target}-{self.target_handle}"

    def to_reactflow(self) -> Dict[str, Any]:
        """Serialize to a ReactFlow-compatible edge object.

        Returns:
            Dict matching the ReactFlow edge schema used by Flowise.
        """
        data: Dict[str, Any] = {
            "sourceColor": self.source_color,
            "targetColor": self.target_color,
        }
        if self.label is not None:
            data["edgeLabel"] = self.label
        # Detect human input edges from label
        is_human = self.label in ("proceed", "reject")
        if is_human:
            data["isHumanInput"] = True

        return {
            "id": self.edge_id,
            "source": self.source,
            "sourceHandle": self.source_handle,
            "target": self.target,
            "targetHandle": self.target_handle,
            "type": "agentFlow",
            "data": data,
        }

    @classmethod
    def from_reactflow(cls, data: Dict[str, Any]) -> "AgentflowEdge":
        """Deserialize from a ReactFlow edge object.

        Args:
            data: ReactFlow edge dict.

        Returns:
            New :class:`AgentflowEdge` instance.
        """
        edge_data = data.get("data", {})
        return cls(
            source=data.get("source", ""),
            source_handle=data.get("sourceHandle", ""),
            target=data.get("target", ""),
            target_handle=data.get("targetHandle", ""),
            label=edge_data.get("edgeLabel"),
            source_color=edge_data.get("sourceColor", "#6366f1"),
            target_color=edge_data.get("targetColor", "#6366f1"),
        )
