# Multi-Agent News Intelligence System

A multi-agent pipeline that collects, validates, analyzes, and summarizes news using **Azure AI Foundry** agents orchestrated via the **Python SDK**. Includes a **RAG agent** for internal knowledge retrieval and a **web chat interface** with real-time pipeline tracing.

---

## Architecture

```
                        User Query
                            │
               ┌────────────┴────────────┐
               ▼                          ▼
┌──────────────────────┐   ┌──────────────────────────┐
│  News Collector Agent │   │  CL Friday Finish Agent   │
│  (Bing Search)        │   │  (RAG - file_search)      │
└──────────┬───────────┘   └──────────┬───────────────┘
           │                          │
           └────────────┬─────────────┘
                        ▼
           ┌──────────────────────┐
           │  Fact-Check Agent     │  ← Bing Search (cross-reference)
           └──────────┬───────────┘
                      ▼
           ┌──────────────────────┐
           │  Trend Agent          │  ← Pure LLM reasoning
           └──────────┬───────────┘
                      ▼
           ┌──────────────────────┐
           │  Summary Agent        │  ← Pure LLM reasoning
           └──────────────────────┘
                      │
                      ▼
           Final Intelligence Report
```

**Phase 1a** (News Collector) and **Phase 1b** (CL Friday Finish RAG) run in parallel, then results are combined and passed through Fact-Check → Trend → Summary sequentially.

---

## Tech Stack

| Component | Technology |
|---|---|
| Cloud Platform | Microsoft Azure |
| AI Platform | Azure AI Foundry |
| Agent Creation | Azure AI Foundry Portal |
| Agent Orchestration | Python SDK (`azure-ai-projects >= 2.0.0b4`) |
| Authentication | `DefaultAzureCredential` (Azure CLI) |
| Web Search | Grounding with Bing Search |
| RAG / File Search | Azure AI file_search with Vector Store |
| Web Interface | Flask + Server-Sent Events (SSE) |
| Language | Python 3.12 |

---

## Azure Resources

| Resource | Type | Resource Group | Location |
|---|---|---|---|
| `gsantos-hackaton26-resource` | Cognitive Services (AI Services) | `rg-hackathon-2603` | East US 2 |
| `gsantos-hackaton26` | AI Foundry Project | `rg-hackathon-2603` | East US 2 |
| `bing-search-tool` | Grounding with Bing Search (`Bing.Grounding`) | `rg-hackathon-2603` | Global |

**Project Endpoint:**
```
https://gsantos-hackaton26-resource.services.ai.azure.com/api/projects/gsantos-hackaton26
```

---

## Agents

### 1. News Collector Agent (`news-collector`)

- **Purpose:** Searches for the latest and most relevant news articles on a given topic.
- **Tools:** Grounding with Bing Search
- **Pattern:** `agent_reference`
- **Output:** Structured list of news items (title, source, date, summary)

### 2. CL Friday Finish Agent (`cl-fridayfinish`)

- **Purpose:** Retrieves internal knowledge from the Centrilogic Friday Finish newsletter PDF.
- **Tools:** `file_search` with Vector Store (`vs_khpppWF0g1W4aHwZYAykAMsH`)
- **Pattern:** Direct model call with `file_search` tool (agent_reference does not support tools/vector stores)
- **Source File:** `FridayFinishNews.pdf` (uploaded to Azure AI, ID: `assistant-Puk11LarZZ7jDWurobh7Pt`)
- **Output:** Relevant internal news and context from the Friday Finish newsletter

### 3. Fact-Check Agent (`fact-checker`)

- **Purpose:** Validates sources and flags potential misinformation.
- **Tools:** Grounding with Bing Search (for cross-referencing)
- **Pattern:** `agent_reference`
- **Output:** Annotated news items with confidence scores

### 4. Trend Agent (`trend-detector`)

- **Purpose:** Identifies emerging trends, common themes, and patterns.
- **Tools:** None (pure LLM reasoning)
- **Pattern:** `agent_reference`
- **Output:** Structured trend analysis

### 5. Summary Agent (`summary-writer`)

- **Purpose:** Creates a final intelligence report combining all sources.
- **Tools:** None (pure LLM reasoning)
- **Pattern:** `agent_reference`
- **Output:** Final formatted intelligence report

---

## Project Structure

```
Hackaton/
├── interface/                # Web chat interface
│   ├── app.py                # Flask backend (pipeline + SSE tracing)
│   ├── static/
│   │   ├── style.css         # Centrilogic-branded styles
│   │   └── script.js         # Chat logic, SSE tracing, history
│   └── templates/
│       └── index.html        # Chat UI with tracing panel
├── rag/
│   └── FridayFinishNews.pdf  # Source PDF for RAG agent
├── AIProjectClient.py        # Initial SDK test (conversation demo)
├── AzureAgent.py             # Agent reference pattern test
├── news_intelligence.py      # Main CLI pipeline (5 agents + monitoring)
├── test_rag.py               # RAG testing script
├── .gitignore
└── README.md
```

---

## Setup

### Prerequisites
- Python 3.12+
- Azure CLI (logged in)
- Azure AI Foundry project with deployed model
- Grounding with Bing Search resource

### Installation

```powershell
# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\Activate

# Install dependencies
pip install azure-ai-projects azure-identity openai flask
```

### Azure CLI Login

```powershell
az login
```

---

## Usage

### CLI Pipeline

```powershell
python news_intelligence.py
```

Prompts for a topic, then runs the full 5-agent pipeline with monitoring output (timing, tokens, tools used per agent).

### Web Interface

```powershell
cd interface
..\.venv\Scripts\python app.py
```

Open `http://localhost:5000` in your browser. Features:
- Chat interface with Centrilogic branding
- Real-time pipeline tracing panel (SSE)
- Conversation history with context
- Pre-built suggestion queries

---

## How It Works (SDK Patterns)

### Agent Reference Pattern (4 agents)

Agents created in the **Azure AI Foundry Portal** are called using the `agent_reference` pattern:

```python
response = openai_client.responses.create(
    input=[{"role": "user", "content": "Your query here"}],
    extra_body={
        "agent_reference": {
            "name": "agent-name",
            "version": "1",
            "type": "agent_reference"
        }
    },
)
```

### Direct file_search Pattern (RAG agent)

The `agent_reference` pattern does **not** support passing `tools` or vector stores. For RAG, the model is called directly with the `file_search` tool:

```python
response = openai_client.responses.create(
    model="gpt-4.1",
    input=[{"role": "user", "content": "Your query here"}],
    tools=[{
        "type": "file_search",
        "vector_store_ids": ["vs_khpppWF0g1W4aHwZYAykAMsH"]
    }],
)
```

This was a key finding — `agent_reference` with `file_search` tools returns a 400 error. The workaround is to call the model directly.

---

## Pipeline Flow

1. **Phase 1a** — `news-collector` (agent_reference + Bing) — collects web news
2. **Phase 1b** — `cl-fridayfinish` (direct file_search + vector store) — retrieves internal knowledge *(runs in parallel with 1a)*
3. **Phase 2** — `fact-checker` (agent_reference + Bing) — validates and scores sources
4. **Phase 3** — `trend-detector` (agent_reference) — identifies patterns and trends
5. **Phase 4** — `summary-writer` (agent_reference) — produces final intelligence report

Each phase receives the combined output of all previous phases as context.

---

## Progress Log

| Milestone | Status |
|---|---|
| Project setup, venv, SDK installed | ✅ Done |
| Azure resources created (AI Foundry, Bing Search) | ✅ Done |
| Test agent (`agent-hack`) working via SDK | ✅ Done |
| News Collector agent created & tested | ✅ Done |
| CL Friday Finish RAG agent (file_search + vector store) | ✅ Done |
| Fact-Check agent created & chained | ✅ Done |
| Trend Detector agent created & chained | ✅ Done |
| Summary Writer agent created & chained | ✅ Done |
| Full 5-agent pipeline with monitoring | ✅ Done |
| Web interface (Flask + SSE tracing) | ✅ Done |

---

## Key Learnings

- **`agent_reference`** is the cleanest way to call Foundry agents from the SDK, but it does **not** support the `tools` parameter (returns 400)
- **RAG with vector stores** must use a direct model call with `file_search` tool, not `agent_reference`
- **`Bing.Grounding`** resource type does not expose API keys via CLI — keys must be retrieved from Azure Portal
- **`DefaultAzureCredential`** works seamlessly with `az login` for local development
- **SSE (Server-Sent Events)** provides real-time tracing without WebSocket complexity
