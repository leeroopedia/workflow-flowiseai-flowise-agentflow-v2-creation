"""
Graph validation utilities.

Implements cycle detection and connection validation matching the
Flowise V2 canvas logic (``isValidConnectionAgentflowV2`` and
``wouldCreateCycle`` from ``genericHelper.js``).
"""

import logging
from collections import defaultdict
from typing import Dict, List, Set

from src.models.flow import AgentflowGraph

logger = logging.getLogger(__name__)


def would_create_cycle(
    source_id: str,
    target_id: str,
    graph: AgentflowGraph,
) -> bool:
    """Check if adding an edge would create a cycle in the graph.

    Uses DFS to determine if there is already a path from ``target_id``
    to ``source_id``. If so, adding ``source -> target`` would form a cycle.

    This mirrors the ``wouldCreateCycle`` function in
    ``packages/ui/src/utils/genericHelper.js:L469-506``.

    Args:
        source_id: Proposed edge source node ID.
        target_id: Proposed edge target node ID.
        graph: Current agentflow graph.

    Returns:
        ``True`` if the connection would create a cycle.
    """
    if source_id == target_id:
        return True

    # Build adjacency list from existing edges
    adjacency: Dict[str, List[str]] = defaultdict(list)
    for edge in graph.edges:
        adjacency[edge.source].append(edge.target)

    # DFS: check if there's a path from target to source
    visited: Set[str] = set()

    def has_path(current: str, destination: str) -> bool:
        if current == destination:
            return True
        if current in visited:
            return False
        visited.add(current)
        for neighbor in adjacency.get(current, []):
            if has_path(neighbor, destination):
                return True
        return False

    return has_path(target_id, source_id)


def validate_connection(
    source_id: str,
    target_id: str,
    graph: AgentflowGraph,
) -> bool:
    """Validate whether a connection between two nodes is allowed.

    Mirrors ``isValidConnectionAgentflowV2`` from
    ``packages/ui/src/utils/genericHelper.js:L451-466``.

    Rules:
    1. No self-connections.
    2. No cycles in the directed graph.

    Args:
        source_id: Source node ID.
        target_id: Target node ID.
        graph: Current agentflow graph.

    Returns:
        ``True`` if the connection is valid.
    """
    if source_id == target_id:
        logger.debug("Rejected self-connection: %s", source_id)
        return False

    if would_create_cycle(source_id, target_id, graph):
        logger.debug(
            "Rejected connection %s -> %s: would create cycle",
            source_id,
            target_id,
        )
        return False

    return True


def validate_graph(graph: AgentflowGraph) -> List[str]:
    """Validate the overall structure of an agentflow graph.

    Checks:
    - Exactly one start node exists.
    - No nested iteration nodes.
    - No human input nodes inside iteration nodes.
    - No cycles in the directed graph.

    Args:
        graph: The agentflow graph to validate.

    Returns:
        List of validation error messages. Empty if valid.
    """
    errors: List[str] = []

    # Check for exactly one start node
    start_nodes = [n for n in graph.nodes if n.name == "startAgentflow"]
    if len(start_nodes) == 0:
        errors.append("Agentflow must have exactly one start node")
    elif len(start_nodes) > 1:
        errors.append(
            f"Agentflow has {len(start_nodes)} start nodes, expected 1"
        )

    # Check iteration constraints
    iteration_ids = {
        n.node_id for n in graph.nodes if n.name == "iterationAgentflow"
    }
    for node in graph.nodes:
        if node.parent_node and node.parent_node in iteration_ids:
            if node.name == "iterationAgentflow":
                errors.append(
                    f"Nested iteration node '{node.node_id}' inside "
                    f"iteration '{node.parent_node}' is not supported"
                )
            if node.name == "humanInputAgentflow":
                errors.append(
                    f"Human input node '{node.node_id}' inside "
                    f"iteration '{node.parent_node}' is not supported"
                )

    # Check for cycles using DFS
    adjacency: Dict[str, List[str]] = defaultdict(list)
    for edge in graph.edges:
        adjacency[edge.source].append(edge.target)

    all_node_ids = {n.node_id for n in graph.nodes}
    visited: Set[str] = set()
    in_stack: Set[str] = set()

    def dfs(node_id: str) -> bool:
        visited.add(node_id)
        in_stack.add(node_id)
        for neighbor in adjacency.get(node_id, []):
            if neighbor not in visited:
                if dfs(neighbor):
                    return True
            elif neighbor in in_stack:
                return True
        in_stack.discard(node_id)
        return False

    for node_id in all_node_ids:
        if node_id not in visited:
            if dfs(node_id):
                errors.append("Graph contains a cycle")
                break

    return errors
