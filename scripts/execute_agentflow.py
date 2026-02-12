#!/usr/bin/env python3
"""
Execute an agentflow and monitor its progress.

Sends a message to a saved agentflow, tracks per-node execution
status, and displays the final result.

Usage:
    # Send a message to an agentflow
    python scripts/execute_agentflow.py --id <agentflow-id> --message "Search for AI trends in 2025"

    # Stream the response
    python scripts/execute_agentflow.py --id <agentflow-id> --message "Hello" --stream

    python scripts/execute_agentflow.py --help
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
from src.api.prediction import PredictionAPI
from src.execution.monitor import ExecutionMonitor, ExecutionStatus

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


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
        help="Flowise server URL",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default="",
        help="Flowise API key",
    )
    parser.add_argument(
        "--id",
        type=str,
        required=True,
        help="Agentflow ID to execute",
    )
    parser.add_argument(
        "--message",
        type=str,
        required=True,
        help="Message to send to the agentflow",
    )
    parser.add_argument(
        "--chat-id",
        type=str,
        default=None,
        help="Chat session ID for multi-turn conversation",
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="Stream the response (SSE)",
    )
    args = parser.parse_args()

    # Load config
    config = {}
    if args.config:
        with open(args.config) as f:
            config = yaml.safe_load(f)

    base_url = args.base_url or config.get("server", {}).get("base_url", "http://localhost:3000")
    api_key = args.api_key or config.get("server", {}).get("api_key", "")

    client = FlowiseClient(base_url=base_url, api_key=api_key)
    prediction_api = PredictionAPI(client)
    monitor = ExecutionMonitor()

    # Register a callback for status updates
    monitor.on_status_update(
        lambda node_id, status: logger.info("  [%s] %s", node_id, status.value)
    )

    logger.info("Executing agentflow %s...", args.id)
    logger.info("Message: %s", args.message)

    if args.stream:
        logger.info("Streaming response...")
        for event in prediction_api.send_message_streaming(
            chatflow_id=args.id,
            question=args.message,
            chat_id=args.chat_id,
        ):
            event_type = event.get("event", "")
            data = event.get("data", "")
            if event_type == "token" and isinstance(data, str):
                print(data, end="", flush=True)
            elif event_type == "agentflowNodeStatus":
                if isinstance(data, dict):
                    monitor.update_node_status(
                        node_id=data.get("nodeId", "unknown"),
                        status=ExecutionStatus(data.get("status", "INPROGRESS")),
                    )
        print()  # Final newline
    else:
        response = prediction_api.send_message(
            chatflow_id=args.id,
            question=args.message,
            chat_id=args.chat_id,
        )
        result = response.get("data", response)

        # Display response
        if isinstance(result, dict):
            text = result.get("text", "")
            print("\n--- Response ---")
            print(text)

            if result.get("sourceDocuments"):
                print(f"\n--- Source Documents ({len(result['sourceDocuments'])}) ---")
                for doc in result["sourceDocuments"]:
                    print(f"  - {doc.get('metadata', {}).get('source', 'unknown')}")

            if result.get("usedTools"):
                print(f"\n--- Tools Used ({len(result['usedTools'])}) ---")
                for tool in result["usedTools"]:
                    print(f"  - {tool.get('tool', 'unknown')}")

            if result.get("agentReasoning"):
                print(f"\n--- Agent Reasoning ({len(result['agentReasoning'])}) ---")
                for step in result["agentReasoning"]:
                    print(f"  [{step.get('agentName', 'agent')}] {step.get('messages', [''])[0][:100]}")
        else:
            print(result)

    # Print execution summary
    if monitor.node_executions:
        summary = monitor.get_summary()
        print("\n--- Execution Summary ---")
        print(json.dumps(summary, indent=2))

    logger.info("Completed successfully!")


if __name__ == "__main__":
    main()
