"""Tests for the agentflow graph builder and validator."""

import json
import sys
from pathlib import Path

import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.graph.builder import AgentflowBuilder
from src.graph.validator import validate_connection, validate_graph, would_create_cycle
from src.models.edge import AgentflowEdge
from src.models.flow import AgentflowGraph
from src.models.node import AgentflowNode, NodeType


class TestAgentflowNode:
    """Tests for AgentflowNode model."""

    def test_auto_generated_id(self):
        node = AgentflowNode(name="agentAgentflow", label="Test")
        assert node.node_id.startswith("agentAgentflow_")

    def test_explicit_id(self):
        node = AgentflowNode(name="agentAgentflow", node_id="custom_id")
        assert node.node_id == "custom_id"

    def test_to_reactflow_format(self):
        node = AgentflowNode(
            name="agentAgentflow",
            label="Researcher",
            node_id="agent_0",
            position={"x": 100, "y": 200},
            inputs={"systemMessage": "You are a researcher"},
        )
        rf = node.to_reactflow()
        assert rf["id"] == "agent_0"
        assert rf["position"] == {"x": 100, "y": 200}
        assert rf["type"] == "agentFlow"
        assert rf["data"]["name"] == "agentAgentflow"
        assert rf["data"]["inputs"]["systemMessage"] == "You are a researcher"

    def test_roundtrip_serialization(self):
        original = AgentflowNode(
            name="conditionAgentflow",
            label="Route",
            node_id="cond_0",
            position={"x": 50, "y": 100},
            inputs={"conditionFunction": "return true;"},
        )
        rf = original.to_reactflow()
        restored = AgentflowNode.from_reactflow(rf)
        assert restored.name == original.name
        assert restored.node_id == original.node_id
        assert restored.inputs == original.inputs


class TestAgentflowEdge:
    """Tests for AgentflowEdge model."""

    def test_edge_id_generation(self):
        edge = AgentflowEdge(
            source="a",
            source_handle="a-out",
            target="b",
            target_handle="b-in",
        )
        assert edge.edge_id == "a-a-out-b-b-in"

    def test_to_reactflow_format(self):
        edge = AgentflowEdge(
            source="start_0",
            source_handle="start_0-output-0",
            target="agent_0",
            target_handle="agent_0-input-0",
            label="0",
        )
        rf = edge.to_reactflow()
        assert rf["type"] == "agentFlow"
        assert rf["source"] == "start_0"
        assert rf["target"] == "agent_0"
        assert rf["data"]["edgeLabel"] == "0"

    def test_human_input_edge(self):
        edge = AgentflowEdge(
            source="human_0",
            source_handle="human_0-output-0",
            target="agent_0",
            target_handle="agent_0-input-0",
            label="proceed",
        )
        rf = edge.to_reactflow()
        assert rf["data"]["isHumanInput"] is True


class TestGraphValidator:
    """Tests for graph validation."""

    def test_self_connection_rejected(self):
        graph = AgentflowGraph()
        assert validate_connection("a", "a", graph) is False

    def test_valid_connection(self):
        graph = AgentflowGraph()
        node_a = AgentflowNode(name="startAgentflow", node_id="a")
        node_b = AgentflowNode(name="agentAgentflow", node_id="b")
        graph.add_node(node_a)
        graph.add_node(node_b)
        assert validate_connection("a", "b", graph) is True

    def test_cycle_detection(self):
        graph = AgentflowGraph()
        node_a = AgentflowNode(name="agentAgentflow", node_id="a")
        node_b = AgentflowNode(name="agentAgentflow", node_id="b")
        node_c = AgentflowNode(name="agentAgentflow", node_id="c")
        graph.add_node(node_a)
        graph.add_node(node_b)
        graph.add_node(node_c)

        # Create path: a -> b -> c
        graph.add_edge(AgentflowEdge(source="a", source_handle="a-out", target="b", target_handle="b-in"))
        graph.add_edge(AgentflowEdge(source="b", source_handle="b-out", target="c", target_handle="c-in"))

        # c -> a would create a cycle
        assert would_create_cycle("c", "a", graph) is True
        assert validate_connection("c", "a", graph) is False

        # a -> c is fine (already exists implicitly but no direct cycle)
        # Actually a->c doesn't create cycle since path exists a->b->c but no c->a yet
        # d -> a should be fine
        node_d = AgentflowNode(name="agentAgentflow", node_id="d")
        graph.add_node(node_d)
        assert validate_connection("d", "a", graph) is True

    def test_validate_graph_no_start_node(self):
        graph = AgentflowGraph()
        graph.add_node(AgentflowNode(name="agentAgentflow", node_id="a"))
        errors = validate_graph(graph)
        assert any("start node" in e for e in errors)

    def test_validate_graph_valid(self):
        graph = AgentflowGraph()
        graph.add_node(AgentflowNode(name="startAgentflow", node_id="start"))
        graph.add_node(AgentflowNode(name="agentAgentflow", node_id="agent"))
        graph.add_edge(AgentflowEdge(source="start", source_handle="s-o", target="agent", target_handle="a-i"))
        errors = validate_graph(graph)
        assert len(errors) == 0

    def test_nested_iteration_rejected(self):
        graph = AgentflowGraph()
        graph.add_node(AgentflowNode(name="startAgentflow", node_id="start"))
        graph.add_node(AgentflowNode(name="iterationAgentflow", node_id="iter1"))
        graph.add_node(
            AgentflowNode(
                name="iterationAgentflow",
                node_id="iter2",
                parent_node="iter1",
            )
        )
        errors = validate_graph(graph)
        assert any("Nested iteration" in e for e in errors)


class TestAgentflowBuilder:
    """Tests for the fluent graph builder."""

    def test_build_simple_flow(self):
        graph = (
            AgentflowBuilder()
            .add_start_node()
            .add_agent_node("Research Agent", system_message="Search the web")
            .add_end_node()
            .build()
        )
        assert len(graph.nodes) == 3
        assert graph.nodes[0].name == NodeType.START
        assert graph.nodes[1].name == NodeType.AGENT
        assert graph.nodes[2].name == NodeType.END

    def test_connect_nodes(self):
        builder = AgentflowBuilder()
        builder.add_start_node()
        builder.add_agent_node("Agent")
        graph = builder.build()

        start_id = graph.nodes[0].node_id
        agent_id = graph.nodes[1].node_id
        builder.connect(start_id, agent_id)

        assert len(graph.edges) == 1
        assert graph.edges[0].source == start_id
        assert graph.edges[0].target == agent_id

    def test_connect_self_raises(self):
        builder = AgentflowBuilder()
        builder.add_start_node()
        graph = builder.build()
        node_id = graph.nodes[0].node_id

        with pytest.raises(ValueError, match="self-loop"):
            builder.connect(node_id, node_id)

    def test_only_one_start_node(self):
        builder = AgentflowBuilder()
        builder.add_start_node()
        builder.add_start_node()  # Should be ignored
        graph = builder.build()
        start_nodes = [n for n in graph.nodes if n.name == NodeType.START]
        assert len(start_nodes) == 1


class TestFlowSerialization:
    """Tests for flow graph serialization/deserialization."""

    def test_json_roundtrip(self):
        graph = (
            AgentflowBuilder()
            .add_start_node()
            .add_agent_node("Agent", system_message="Hello")
            .build()
        )

        json_str = graph.to_json()
        parsed = json.loads(json_str)
        assert "nodes" in parsed
        assert "edges" in parsed
        assert "viewport" in parsed

        restored = AgentflowGraph.from_json(json_str)
        assert len(restored.nodes) == len(graph.nodes)
        assert restored.nodes[0].name == graph.nodes[0].name
        assert restored.nodes[1].inputs == graph.nodes[1].inputs
