# Flowise Agentflow V2 Creation

> A Python SDK for programmatically building, executing, and monitoring AI agent flows on [Flowise](https://github.com/FlowiseAI/Flowise) using the V2 agent canvas API.

## Overview

### What is this?

This project provides a Python client that automates the creation and management of Flowise Agentflow V2 flows. Instead of manually dragging and connecting nodes in the browser UI, you can define agent flows in code -- with conditional branching, iteration loops, human approval gates, and multi-agent orchestration -- and deploy them to a Flowise server via its REST API.

### Why use this?

Building complex agent flows through the drag-and-drop UI is effective for prototyping but becomes tedious for production workflows that need to be versioned, reproduced, or created dynamically. This SDK lets you:

- **Version control** your agent flow definitions alongside application code
- **Programmatically generate** flows based on runtime requirements
- **Automate deployment** across environments (dev, staging, production)
- **Monitor executions** with structured status tracking and error reporting
- **Use AI generation** to create flows from natural language descriptions

### When to use this?

Use this workflow when you need to:

- Build autonomous AI agents that go beyond simple question-answering
- Implement conditional logic (routing based on intent or content)
- Create iterative processing loops (batch processing items)
- Add human approval steps before critical actions
- Orchestrate multiple agents working together

**Example use cases:**

- Multi-step research pipelines with web search and report generation
- Customer support routing with escalation and human review
- Document processing with chunking, analysis, and approval gates
- Automated report generation with iterative refinement

---

## Quick Start

### Prerequisites

- Python 3.10+
- A running [Flowise](https://github.com/FlowiseAI/Flowise) instance (v2.2+)
- Optional: Flowise API key for authenticated access

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-flowiseai-flowise-agentflow-v2-creation.git
cd workflow-flowiseai-flowise-agentflow-v2-creation
pip install -r requirements.txt
```

### Basic Usage

```bash
# List existing agentflows
python scripts/list_agentflows.py --base-url http://localhost:3000

# Create an example agentflow (dry run -- prints the flow JSON)
python scripts/create_agentflow.py --dry-run

# Create and save to the server
python scripts/create_agentflow.py --name "My Research Agent" --base-url http://localhost:3000

# Generate a flow from natural language
python scripts/create_agentflow.py --generate "An agent that searches the web and writes a summary report"

# Execute an agentflow
python scripts/execute_agentflow.py --id <agentflow-id> --message "What are the latest AI trends?"
```

---

## Project Structure

```
workflow-flowiseai-flowise-agentflow-v2-creation/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml           # Default configuration (server URL, timeouts, etc.)
├── src/
│   ├── __init__.py
│   ├── api/                    # REST API clients for Flowise endpoints
│   │   ├── __init__.py
│   │   ├── client.py           # Base HTTP client with auth and error handling
│   │   ├── chatflows.py        # Agentflow CRUD + AI generator endpoint
│   │   ├── nodes.py            # Node definitions (component types)
│   │   └── prediction.py       # Message sending + streaming responses
│   ├── models/                 # Data models for flow components
│   │   ├── __init__.py
│   │   ├── node.py             # AgentflowNode with ReactFlow serialization
│   │   ├── edge.py             # AgentflowEdge with gradient styling
│   │   └── flow.py             # AgentflowGraph (complete flow state)
│   ├── graph/                  # Graph construction and validation
│   │   ├── __init__.py
│   │   ├── builder.py          # Fluent API for building flows
│   │   └── validator.py        # Cycle detection and constraint checking
│   ├── execution/              # Runtime monitoring
│   │   ├── __init__.py
│   │   └── monitor.py          # Per-node execution status tracking
│   └── generator/              # AI-powered flow generation
│       ├── __init__.py
│       └── ai_generator.py     # Natural language to flow conversion
├── scripts/                    # CLI entry points
│   ├── create_agentflow.py     # Build or generate a new agentflow
│   ├── execute_agentflow.py    # Run an agentflow and monitor results
│   └── list_agentflows.py      # List all agentflows on the server
└── tests/
    ├── __init__.py
    ├── test_graph.py           # Graph builder and validator tests
    └── test_execution.py       # Execution monitor tests
```

**Why this structure?** The codebase is organized by responsibility to mirror the agentflow lifecycle:

- **`api/`** -- Thin wrappers around the Flowise REST API endpoints, keeping HTTP concerns isolated
- **`models/`** -- Pure data representations that serialize to/from the ReactFlow JSON format Flowise uses internally
- **`graph/`** -- Construction and validation logic, implementing the same rules as the browser-based canvas (cycle detection, constraint checking)
- **`execution/`** -- Runtime monitoring that tracks per-node status, matching the real-time updates the Flowise UI shows via socket.io
- **`generator/`** -- The AI-powered generation feature that converts natural language into complete flows

---

## Configuration

Copy `config/default.yaml` to `config/local.yaml` and customize:

```yaml
server:
  base_url: "http://localhost:3000"
  api_key: "your-api-key-here"
  timeout: 120
```

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `server.base_url` | Flowise server URL | `http://localhost:3000` |
| `server.api_key` | API key for authenticated requests | (empty) |
| `server.timeout` | Request timeout in seconds | `120` |
| `generator.chat_model` | LLM model for AI flow generation | (server default) |
| `execution.poll_interval` | Seconds between status polls | `2.0` |
| `execution.timeout` | Max execution wait time in seconds | `300` |

---

## Detailed Usage

### Step-by-Step Guide

#### 1. Build a flow programmatically

```python
from src.graph.builder import AgentflowBuilder

graph = (
    AgentflowBuilder()
    .add_start_node()
    .add_agent_node("Researcher", system_message="Search the web for information")
    .add_condition_node("Router", condition_function="return output.includes('error') ? 1 : 0")
    .add_agent_node("Writer", system_message="Write a report from the research")
    .add_agent_node("ErrorHandler", system_message="Handle the error gracefully")
    .add_end_node()
    .build()
)

# Connect the nodes
start, researcher, router, writer, error_handler, end = [n.node_id for n in graph.nodes]
builder = AgentflowBuilder()
builder._graph = graph
builder.connect(start, researcher)
builder.connect(researcher, router)
builder.connect(router, writer, label="0")       # Success path
builder.connect(router, error_handler, label="1") # Error path
builder.connect(writer, end)
builder.connect(error_handler, end)
```

#### 2. Validate the graph

```python
from src.graph.validator import validate_graph

errors = validate_graph(graph)
if errors:
    print("Validation errors:", errors)
else:
    print("Graph is valid!")
```

#### 3. Save to Flowise

```python
from src.api.client import FlowiseClient
from src.api.chatflows import ChatflowsAPI

client = FlowiseClient(base_url="http://localhost:3000", api_key="your-key")
api = ChatflowsAPI(client)

result = api.create_agentflow(name="Research Pipeline", flow_data=graph.to_flow_data())
agentflow_id = result["data"]["id"]
print(f"Created: {agentflow_id}")
```

#### 4. Execute and monitor

```python
from src.api.prediction import PredictionAPI
from src.execution.monitor import ExecutionMonitor, ExecutionStatus

prediction = PredictionAPI(client)
response = prediction.send_message(agentflow_id, "What are the latest AI trends?")
print(response["data"]["text"])
```

#### 5. Use AI generation

```python
from src.generator.ai_generator import AIFlowGenerator

generator = AIFlowGenerator(client)
graph = generator.generate("A team of agents that research and write blog posts")
result = generator.generate_and_save(
    description="An agent that searches the web and generates a report",
    name="Web Research Agent",
)
```

### Advanced Options

All scripts support `--help` for full flag documentation:

```bash
python scripts/create_agentflow.py --help
python scripts/execute_agentflow.py --help
python scripts/list_agentflows.py --help
```

**Environment variables** can also configure the server:

```bash
export FLOWISE_BASE_URL=http://localhost:3000
export FLOWISE_API_KEY=your-key
```

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Style

This project uses standard Python conventions: type hints on all function signatures, docstrings with Args/Returns sections, and `logging` for diagnostic output.

---

## Workflow Steps Reference

This SDK implements the 7-step Agentflow V2 Creation workflow:

| Step | Description | SDK Component |
|------|-------------|---------------|
| 1. Navigate to Agent Flows | List existing flows | `ChatflowsAPI.list_agentflows()` |
| 2. Create New V2 Canvas | Initialize blank canvas | `AgentflowBuilder()` |
| 3. Add Agent Nodes | Place nodes on canvas | `AgentflowBuilder.add_*_node()` |
| 4. Configure Node Parameters | Set prompts, models, tools | `AgentflowNode.inputs` |
| 5. Connect Nodes with Edges | Wire up the flow graph | `AgentflowBuilder.connect()` |
| 6. Save Agent Flow | Persist to server | `ChatflowsAPI.create_agentflow()` |
| 7. Execute and Monitor | Run and track status | `PredictionAPI` + `ExecutionMonitor` |

---

## References

- [Flowise GitHub Repository](https://github.com/FlowiseAI/Flowise)
- [Flowise Documentation](https://docs.flowiseai.com)
- Source implementation: `packages/ui/src/views/agentflowsv2/Canvas.jsx`, `packages/ui/src/utils/genericHelper.js`

---

## License

MIT
