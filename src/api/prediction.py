"""
Prediction API client.

Handles sending messages to agentflows and receiving predictions,
including streaming support via Server-Sent Events.
"""

import json
import logging
from typing import Any, Dict, List, Optional

import requests

from src.api.client import FlowiseClient

logger = logging.getLogger(__name__)


class PredictionAPI:
    """Client for the ``/internal-prediction`` and ``/prediction`` endpoints.

    Args:
        client: Configured :class:`FlowiseClient` instance.
    """

    def __init__(self, client: FlowiseClient) -> None:
        self.client = client

    def send_message(
        self,
        chatflow_id: str,
        question: str,
        chat_id: Optional[str] = None,
        streaming: bool = False,
        uploads: Optional[List[Dict[str, Any]]] = None,
        override_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Send a message to an agentflow and get a prediction.

        This is the internal prediction endpoint that requires authentication.

        Args:
            chatflow_id: The agentflow's unique identifier.
            question: User message to send.
            chat_id: Optional conversation session ID for multi-turn chat.
            streaming: Whether to request streaming response.
            uploads: Optional file attachments.
            override_config: Optional configuration overrides.

        Returns:
            Prediction response with ``text``, ``sourceDocuments``,
            ``usedTools``, ``agentReasoning``, ``chatMessageId``, etc.
        """
        body: Dict[str, Any] = {"question": question}
        if chat_id:
            body["chatId"] = chat_id
        if streaming:
            body["streaming"] = True
        if uploads:
            body["uploads"] = uploads
        if override_config:
            body["overrideConfig"] = override_config

        logger.info(
            "Sending message to agentflow %s: %.60s...",
            chatflow_id,
            question,
        )
        return self.client.post(
            f"/internal-prediction/{chatflow_id}", json=body
        )

    def send_message_streaming(
        self,
        chatflow_id: str,
        question: str,
        chat_id: Optional[str] = None,
        uploads: Optional[List[Dict[str, Any]]] = None,
        override_config: Optional[Dict[str, Any]] = None,
    ):
        """Send a message and stream the response via Server-Sent Events.

        Yields parsed SSE events as they arrive. Each event contains
        partial response data including token-by-token text output
        and agent reasoning steps.

        Args:
            chatflow_id: The agentflow's unique identifier.
            question: User message to send.
            chat_id: Optional conversation session ID.
            uploads: Optional file attachments.
            override_config: Optional configuration overrides.

        Yields:
            Dict objects for each SSE event with event type and data.
        """
        body: Dict[str, Any] = {"question": question, "streaming": True}
        if chat_id:
            body["chatId"] = chat_id
        if uploads:
            body["uploads"] = uploads
        if override_config:
            body["overrideConfig"] = override_config

        url = f"{self.client.api_base}/internal-prediction/stream/{chatflow_id}"
        logger.info("Starting streaming prediction for agentflow %s", chatflow_id)

        with self.client.session.post(
            url, json=body, stream=True, timeout=self.client.timeout
        ) as resp:
            resp.raise_for_status()
            event_type = None
            data_buffer = []

            for line in resp.iter_lines(decode_unicode=True):
                if line is None:
                    continue

                if line.startswith("event:"):
                    event_type = line[len("event:"):].strip()
                elif line.startswith("data:"):
                    data_buffer.append(line[len("data:"):].strip())
                elif line == "":
                    # Empty line signals end of an event
                    if data_buffer:
                        raw_data = "\n".join(data_buffer)
                        try:
                            parsed = json.loads(raw_data)
                        except json.JSONDecodeError:
                            parsed = raw_data
                        yield {"event": event_type, "data": parsed}
                        event_type = None
                        data_buffer = []

    def send_message_public(
        self,
        chatflow_id: str,
        question: str,
        chat_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send a message to a public agentflow (no auth required).

        Only works if the agentflow has ``isPublic: true``.

        Args:
            chatflow_id: The agentflow's unique identifier.
            question: User message to send.
            chat_id: Optional conversation session ID.

        Returns:
            Prediction response.
        """
        body: Dict[str, Any] = {"question": question}
        if chat_id:
            body["chatId"] = chat_id

        return self.client.post(f"/prediction/{chatflow_id}", json=body)
