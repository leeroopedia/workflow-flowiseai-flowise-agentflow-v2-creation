#!/usr/bin/env python3
"""
List all agentflows on the Flowise server.

Displays a table of existing agent flows with their IDs, names,
creation dates, and deployment status.

Usage:
    python scripts/list_agentflows.py --base-url http://localhost:3000
    python scripts/list_agentflows.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.api.client import FlowiseClient
from src.api.chatflows import ChatflowsAPI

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
        "--page",
        type=int,
        default=1,
        help="Page number (default: 1)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Items per page (default: 20)",
    )
    args = parser.parse_args()

    client = FlowiseClient(base_url=args.base_url, api_key=args.api_key)
    chatflows_api = ChatflowsAPI(client)

    logger.info("Fetching agentflows from %s...", args.base_url)
    response = chatflows_api.list_agentflows(page=args.page, limit=args.limit)

    flows = response.get("data", response) if isinstance(response, dict) else response
    if isinstance(flows, dict):
        total = flows.get("total", 0)
        flows = flows.get("data", [])
    else:
        total = len(flows)

    if not flows:
        print("No agentflows found.")
        return

    # Print table header
    print(f"\n{'ID':<40} {'Name':<30} {'Deployed':<10} {'Public':<8}")
    print("-" * 88)

    for flow in flows:
        flow_id = flow.get("id", "")[:38]
        name = flow.get("name", "Untitled")[:28]
        deployed = "Yes" if flow.get("deployed") else "No"
        public = "Yes" if flow.get("isPublic") else "No"
        print(f"{flow_id:<40} {name:<30} {deployed:<10} {public:<8}")

    print(f"\nShowing {len(flows)} of {total} agentflows (page {args.page})")
    logger.info("Done.")


if __name__ == "__main__":
    main()
