"""
AI-powered agentflow generator.

Wraps the ``/agentflowv2-generator/generate`` endpoint to convert
natural language descriptions into complete agentflow graphs with
pre-configured nodes, edges, and parameters.
"""

import logging
from typing import Any, Dict, Optional

from src.api.chatflows import ChatflowsAPI
from src.api.client import FlowiseClient
from src.api.nodes import NodesAPI
from src.models.flow import AgentflowGraph

logger = logging.getLogger(__name__)

# Example prompts that work well with the AI generator
EXAMPLE_PROMPTS = [
    "An agent that can autonomously search the web and generate report",
    "Summarize a document",
    "Generate response to user queries and send it to Slack",
    "A team of agents that can handle all customer queries",
]


class AIFlowGenerator:
    """Generate agentflow graphs from natural language using AI.

    This wraps the Flowise AI generator endpoint which uses an LLM
    to convert a description into a complete flow definition.

    Args:
        client: Configured :class:`FlowiseClient` instance.
    """

    def __init__(self, client: FlowiseClient) -> None:
        self.client = client
        self.chatflows_api = ChatflowsAPI(client)
        self.nodes_api = NodesAPI(client)

    def generate(
        self,
        description: str,
        chat_model: Optional[str] = None,
        credential_id: Optional[str] = None,
    ) -> AgentflowGraph:
        """Generate an agentflow from a natural language description.

        Args:
            description: Plain English description of the desired agent behavior.
                See :data:`EXAMPLE_PROMPTS` for examples.
            chat_model: Optional LLM model name for the generator to use.
            credential_id: Optional credential ID for the selected model.

        Returns:
            Constructed :class:`AgentflowGraph` with pre-configured nodes and edges.

        Example::

            generator = AIFlowGenerator(client)
            graph = generator.generate(
                "An agent that searches the web and writes a summary report"
            )
            print(f"Generated {len(graph.nodes)} nodes")
        """
        logger.info("Generating agentflow from description: %.80s", description)

        response = self.chatflows_api.generate_agentflow(
            question=description,
            selected_chat_model=chat_model,
            credential_id=credential_id,
        )

        # The response contains generated flow data
        flow_data = response.get("data", response)
        if isinstance(flow_data, str):
            return AgentflowGraph.from_json(flow_data)
        return AgentflowGraph.from_flow_data(flow_data)

    def generate_and_save(
        self,
        description: str,
        name: str,
        chat_model: Optional[str] = None,
        credential_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate an agentflow and immediately save it to the server.

        Args:
            description: Plain English description of the desired agent behavior.
            name: Name for the saved agentflow.
            chat_model: Optional LLM model for generation.
            credential_id: Optional credential ID.

        Returns:
            Created agentflow object with server-assigned ``id``.
        """
        graph = self.generate(description, chat_model, credential_id)

        return self.chatflows_api.create_agentflow(
            name=name,
            flow_data=graph.to_flow_data(),
        )
