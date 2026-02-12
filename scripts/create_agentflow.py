#!/usr/bin/env python3
"""
Create an agentflow programmatically using the builder API.

Constructs a flow graph with nodes and edges, then saves it to
the Flowise server. Supports both manual graph building and
AI-powered generation from natural language.

Usage:
    # Build a simple agent flow manually
    python scripts/create_agentflow.py --name "My Research Agent" --base-url http://localhost:3000

    # Generate a flow from a natural language description
    python scripts/create_agentflow.py --generate "An agent that searches the web and writes a report"

    # Use a config file
    python scripts/create_agentflow.py --config config/default.yaml --name "My Agent"

    python scripts/create_agentflow.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.api.client import FlowiseClient
from src.api.chatflows import ChatflowsAPI
from src.generator.ai_generator import AIFlowGenerator
from src.graph.builder import AgentflowBuilder
from src.graph.validator import validate_graph

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def load_config(config_path: str) -> dict:
    """Load configuration from a YAML file."""
    with open(config_path) as f:
        return yaml.safe_load(f)


def build_example_flow() -> dict:
    """Build an example agentflow with a researcher and writer pattern.

    Returns:
        Flow data dict ready for saving.
    """
    graph = (
        AgentflowBuilder()
        .add_start_node()
        .add_agent_node(
            label="Researcher",
            system_message=(
                "You are a research agent. Search the web for information "
                "about the user's query and return a structured summary."
            ),
        )
        .add_agent_node(
            label="Writer",
            system_message=(
                "You are a writing agent. Take the research summary and "
                "produce a well-formatted report for the user."
            ),
        )
        .add_end_node()
        .build()
    )

    # Connect: Start -> Researcher -> Writer -> End
    start_id = graph.nodes[0].node_id
    researcher_id = graph.nodes[1].node_id
    writer_id = graph.nodes[2].node_id
    end_id = graph.nodes[3].node_id

    builder = AgentflowBuilder()
    builder._graph = graph
    builder.connect(start_id, researcher_id)
    builder.connect(researcher_id, writer_id)
    builder.connect(writer_id, end_id)

    # Validate the graph
    errors = validate_graph(graph)
    if errors:
        logger.error("Graph validation errors: %s", errors)
        sys.exit(1)

    logger.info(
        "Built example flow with %d nodes and %d edges",
        len(graph.nodes),
        len(graph.edges),
    )
    return graph.to_flow_data()


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to YAML config file",
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default="http://localhost:3000",
        help="Flowise server URL (default: http://localhost:3000)",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default="",
        help="Flowise API key for authentication",
    )
    parser.add_argument(
        "--name",
        type=str,
        default="My Agent Flow",
        help="Name for the agentflow",
    )
    parser.add_argument(
        "--generate",
        type=str,
        default=None,
        help="Generate flow from natural language description instead of building manually",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Build the flow and print it without saving to the server",
    )
    args = parser.parse_args()

    # Load config if provided
    config = {}
    if args.config:
        config = load_config(args.config)
        logger.info("Loaded config from %s", args.config)

    # Resolve settings (CLI args override config)
    base_url = args.base_url or config.get("server", {}).get(
        "base_url", "http://localhost:3000"
    )
    api_key = args.api_key or config.get("server", {}).get("api_key", "")
    name = args.name or config.get("agentflow", {}).get("name", "My Agent Flow")

    if args.generate:
        # AI-powered generation
        client = FlowiseClient(base_url=base_url, api_key=api_key)
        generator = AIFlowGenerator(client)

        if args.dry_run:
            logger.info("Dry run: would generate flow from: %s", args.generate)
            sys.exit(0)

        logger.info("Generating agentflow from description...")
        result = generator.generate_and_save(
            description=args.generate,
            name=name,
            chat_model=config.get("generator", {}).get("chat_model"),
            credential_id=config.get("generator", {}).get("credential_id"),
        )
        agentflow_id = result.get("data", result).get("id", "unknown")
        logger.info("Created agentflow: %s (ID: %s)", name, agentflow_id)
    else:
        # Manual builder
        flow_data = build_example_flow()

        if args.dry_run:
            print(json.dumps(flow_data, indent=2))
            logger.info("Dry run complete. Flow data printed above.")
            sys.exit(0)

        client = FlowiseClient(base_url=base_url, api_key=api_key)
        chatflows_api = ChatflowsAPI(client)

        result = chatflows_api.create_agentflow(name=name, flow_data=flow_data)
        agentflow_id = result.get("data", result).get("id", "unknown")
        logger.info("Created agentflow: %s (ID: %s)", name, agentflow_id)

    logger.info("Completed successfully!")


if __name__ == "__main__":
    main()
