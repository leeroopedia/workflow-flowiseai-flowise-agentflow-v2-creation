"""
Chatflows API client.

Handles CRUD operations for agentflows (stored as type AGENTFLOW)
and the AI-powered flow generator endpoint.
"""

import json
import logging
from typing import Any, Dict, List, Optional

from src.api.client import FlowiseClient

logger = logging.getLogger(__name__)


class ChatflowsAPI:
    """Client for the ``/chatflows`` and ``/agentflowv2-generator`` endpoints.

    Args:
        client: Configured :class:`FlowiseClient` instance.
    """

    def __init__(self, client: FlowiseClient) -> None:
        self.client = client

    def list_agentflows(
        self,
        flow_type: str = "AGENTFLOW",
        page: int = 1,
        limit: int = 20,
    ) -> Dict[str, Any]:
        """List all agent flows with pagination.

        Args:
            flow_type: Flow type filter (``AGENTFLOW`` or ``MULTIAGENT``).
            page: Page number (1-indexed).
            limit: Items per page.

        Returns:
            Dict with ``data`` (list of agentflow objects) and ``total`` count.
        """
        params = {"page": page, "limit": limit}
        return self.client.get(f"/chatflows?type={flow_type}", params=params)

    def get_agentflow(self, agentflow_id: str) -> Dict[str, Any]:
        """Get a specific agentflow by ID.

        Args:
            agentflow_id: The agentflow's unique identifier.

        Returns:
            Full agentflow object including ``flowData``.
        """
        return self.client.get(f"/chatflows/{agentflow_id}")

    def create_agentflow(
        self,
        name: str,
        flow_data: Dict[str, Any],
        deployed: bool = False,
        is_public: bool = False,
    ) -> Dict[str, Any]:
        """Create a new agentflow.

        The flow is stored with ``type: AGENTFLOW`` to distinguish it
        from regular chatflows.

        Args:
            name: Display name for the agentflow.
            flow_data: Serialized ReactFlow graph (nodes + edges + viewport).
            deployed: Whether the flow should be marked as deployed.
            is_public: Whether the flow should be publicly accessible.

        Returns:
            Created agentflow object with server-assigned ``id``.
        """
        body = {
            "name": name,
            "deployed": deployed,
            "isPublic": is_public,
            "flowData": json.dumps(flow_data),
            "type": "AGENTFLOW",
        }
        logger.info("Creating agentflow: %s", name)
        return self.client.post("/chatflows", json=body)

    def update_agentflow(
        self,
        agentflow_id: str,
        name: Optional[str] = None,
        flow_data: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Update an existing agentflow.

        Args:
            agentflow_id: The agentflow's unique identifier.
            name: Optional new name.
            flow_data: Optional updated flow graph.
            **kwargs: Additional fields to update (e.g. ``deployed``, ``isPublic``).

        Returns:
            Updated agentflow object.
        """
        body: Dict[str, Any] = {**kwargs}
        if name is not None:
            body["name"] = name
        if flow_data is not None:
            body["flowData"] = json.dumps(flow_data)

        logger.info("Updating agentflow: %s", agentflow_id)
        return self.client.put(f"/chatflows/{agentflow_id}", json=body)

    def delete_agentflow(self, agentflow_id: str) -> Dict[str, Any]:
        """Delete an agentflow.

        Args:
            agentflow_id: The agentflow's unique identifier.

        Returns:
            Deletion confirmation response.
        """
        logger.info("Deleting agentflow: %s", agentflow_id)
        return self.client.delete(f"/chatflows/{agentflow_id}")

    def generate_agentflow(
        self,
        question: str,
        selected_chat_model: Optional[str] = None,
        credential_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Use AI to generate an agentflow from a natural language description.

        Args:
            question: Natural language description of the desired flow
                (e.g. ``"An agent that searches the web and generates a report"``).
            selected_chat_model: Optional LLM model name for generation.
            credential_id: Optional credential ID for the selected model.

        Returns:
            Generated flow data with pre-configured nodes, edges, and parameters.
        """
        body: Dict[str, Any] = {"question": question}
        if selected_chat_model:
            body["selectedChatModel"] = selected_chat_model
        if credential_id:
            body["credentialId"] = credential_id

        logger.info("Generating agentflow from prompt: %.60s...", question)
        return self.client.post("/agentflowv2-generator/generate", json=body)

    def check_has_changed(
        self, agentflow_id: str, last_updated: str
    ) -> Dict[str, Any]:
        """Check if an agentflow has been modified since a given timestamp.

        Used for conflict detection before saving.

        Args:
            agentflow_id: The agentflow's unique identifier.
            last_updated: ISO datetime string of the last known update.

        Returns:
            Dict with ``hasChanged`` boolean.
        """
        return self.client.get(
            f"/chatflows/has-changed/{agentflow_id}/{last_updated}"
        )
