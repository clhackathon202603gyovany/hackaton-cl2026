# Multi-Agent News Intelligence System

A multi-agent pipeline that collects, validates, analyzes, and summarizes news using **Azure AI Foundry** agents orchestrated via the **Python SDK**.

---

## Architecture

```
User Query
    │
    ▼
┌──────────────────────┐
│  News Collector Agent │  ← Grounding with Bing Search
│  (collects articles)  │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  Fact-Check Agent     │  ← Grounding with Bing Search
│  (validates sources)  │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  Trend Agent          │  ← Pure LLM reasoning
│  (detects patterns)   │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  Summary Agent        │  ← Pure LLM reasoning
│  (creates report)     │
└──────────────────────┘
    │
    ▼
Final Intelligence Report
```

Each agent is a separate agent in Azure AI Foundry, called sequentially via the SDK. The output of one agent feeds as input to the next.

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
- **System Prompt:**
  > You are a news collector agent. When given a topic, search for the latest news articles. Return a structured list with: title, source, date, and brief summary. Focus on credible sources. Return at least 5 items.
- **Output:** Structured list of news items (title, source, date, summary)

### 2. Fact-Check Agent (`fact-checker`)

- **Purpose:** Validates sources and flags potential misinformation.
- **Tools:** Grounding with Bing Search (for cross-referencing)
- **System Prompt:**
  > You receive a list of news items. Evaluate source credibility, check consistency across sources, and flag misinformation. Assign a confidence score (1-10) to each item.
- **Output:** Annotated news items with confidence scores

### 3. Trend Agent (`trend-detector`)

- **Purpose:** Identifies emerging trends, common themes, and patterns.
- **Tools:** None (pure LLM reasoning)
- **System Prompt:**
  > You receive fact-checked news items. Identify emerging trends, common themes, and patterns. Highlight which topics are gaining momentum and any surprising developments.
- **Output:** Structured trend analysis

### 4. Summary Agent (`summary-writer`)

- **Purpose:** Creates a final intelligence report.
- **Tools:** None (pure LLM reasoning)
- **System Prompt:**
  > You receive fact-checked news and trend analysis. Create a concise intelligence report with: executive summary, key findings, trending topics, and source credibility notes.
- **Output:** Final formatted intelligence report

---

## Project Structure

```
Hackaton/
├── .venv/                    # Python virtual environment
├── AIProjectClient.py        # Initial SDK test (conversation demo)
├── AzureAgent.py             # Working agent reference pattern (agent-hack)
├── news_intelligence.py      # Main pipeline script (multi-agent orchestration)
└── README.md                 # This file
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
pip install azure-ai-projects azure-identity openai
```

### Azure CLI Login

```powershell
az login
```

---

## Usage

```powershell
python news_intelligence.py
```

**Example query:**
```
Summarize AI developments this week
```

---

## How It Works (SDK Pattern)

Each agent is created in the **Azure AI Foundry Portal** and called from Python using the `agent_reference` pattern:

```python
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

project_client = AIProjectClient(
    endpoint="https://gsantos-hackaton26-resource.services.ai.azure.com/api/projects/gsantos-hackaton26",
    credential=DefaultAzureCredential(),
)

openai_client = project_client.get_openai_client()

# Call an agent by name and version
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

print(response.output_text)
```

Agents are chained by passing `response.output_text` from one agent as the input content to the next.

---

## Implementation Plan

### Phase 1: News Collector Agent *(Start Here)*
1. ~~Create Grounding with Bing Search resource~~ ✅ Done (`bing-search-tool`)
2. Create `news-collector` agent in AI Foundry Portal with Bing grounding tool
3. Test via Python SDK

### Phase 2: Fact-Check Agent
1. Create `fact-checker` agent in AI Foundry Portal
2. Chain: News Collector → Fact-Checker

### Phase 3: Trend Agent
1. Create `trend-detector` agent in AI Foundry Portal
2. Chain: News Collector → Fact-Checker → Trend

### Phase 4: Summary Agent + Final Pipeline
1. Create `summary-writer` agent in AI Foundry Portal
2. Complete full pipeline with user input prompt
3. Final chain: News Collector → Fact-Checker → Trend → Summary

---

## Progress Log

| Date | Milestone | Status |
|---|---|---|
| 2026-03-14 | Project setup, venv, SDK installed | ✅ Done |
| 2026-03-14 | Azure resources created (AI Foundry project, Bing Search) | ✅ Done |
| 2026-03-14 | Test agent (`agent-hack`) working via SDK | ✅ Done |
| 2026-03-14 | Connecting Bing Search to AI Foundry agent | 🔄 In Progress |
| | News Collector agent created & tested | ⬚ Pending |
| | Fact-Check agent created & tested | ⬚ Pending |
| | Trend agent created & tested | ⬚ Pending |
| | Summary agent created & tested | ⬚ Pending |
| | Full pipeline working end-to-end | ⬚ Pending |

---

## Notes & Decisions

- Agents are created in the **Azure AI Foundry portal** (not via SDK), then called using the `agent_reference` pattern
- **Grounding with Bing Search** is used for News Collector and Fact-Checker (real-time web data)
- Trend and Summary agents use **pure LLM reasoning** (no external tools needed)
- **Sequential chaining** — output of agent N becomes input to agent N+1
- Goal: **working demo** for hackathon, not polished production code
- The `Bing.Grounding` resource type does not expose API keys via CLI — keys must be retrieved from Azure Portal → resource → Keys and Endpoint
