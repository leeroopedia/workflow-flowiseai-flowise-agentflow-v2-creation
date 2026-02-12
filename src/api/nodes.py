"""
Nodes API client.

Provides access to available node definitions (component types)
that can be placed on the agentflow canvas.
"""

import logging
from typing import Any, Dict, List, Optional

from src.api.client import FlowiseClient

logger = logging.getLogger(__name__)

# Node types specific to the agentflow V2 canvas
AGENTFLOW_NODE_CATEGORIES = {"Agent Flows", "StickyNote"}


class NodesAPI:
    """Client for the ``/nodes`` endpoints.

    Args:
        client: Configured :class:`FlowiseClient` instance.
    """

    def __init__(self, client: FlowiseClient) -> None:
        self.client = client

    def get_all_nodes(self) -> List[Dict[str, Any]]:
        """Fetch all available node definitions from the server.

        Returns:
            List of node definition objects with ``name``, ``label``,
            ``category``, ``inputs``, ``outputs``, etc.
        """
        response = self.client.get("/nodes")
        return response.get("data", response) if isinstance(response, dict) else response

    def get_agentflow_nodes(self) -> List[Dict[str, Any]]:
        """Fetch only agentflow-compatible node definitions.

        Filters the full node list to those in the ``Agent Flows``
        category, which includes:

        - ``agentAgentflow`` -- LLM agent node
        - ``conditionAgentflow`` -- Conditional branching
        - ``conditionAgentAgentflow`` -- Agent-based condition
        - ``iterationAgentflow`` -- Loop container
        - ``humanInputAgentflow`` -- Human approval gate
        - ``startAgentflow`` -- Flow entry point
        - ``endAgentflow`` -- Flow exit point
        - ``stickyNoteAgentflow`` -- Documentation note

        Returns:
            Filtered list of agentflow node definitions.
        """
        all_nodes = self.get_all_nodes()
        return [
            node for node in all_nodes
            if node.get("category") in AGENTFLOW_NODE_CATEGORIES
        ]

    def get_node_by_name(self, name: str) -> Dict[str, Any]:
        """Fetch a specific node definition by name.

        Args:
            name: Component name (e.g. ``agentAgentflow``).

        Returns:
            Node definition object.
        """
        return self.client.get(f"/nodes/{name}")

    def get_nodes_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Fetch all nodes in a given category.

        Args:
            category: Category name (e.g. ``"Agent Flows"``, ``"Chat Models"``).

        Returns:
            List of node definitions in that category.
        """
        return self.client.get(f"/nodes/category/{category}")

    def execute_load_method(
        self, node_name: str, body: Dict[str, Any]
    ) -> Any:
        """Execute a node's dynamic load method.

        Some node parameters (e.g. model selection dropdowns) populate
        their options by calling a server-side load method.

        Args:
            node_name: Node component name.
            body: Request body with load method parameters.

        Returns:
            Dynamic option values for the parameter.
        """
        return self.client.post(f"/node-load-method/{node_name}", json=body)
