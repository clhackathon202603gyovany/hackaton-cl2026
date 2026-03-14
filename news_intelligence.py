# Multi-Agent News Intelligence Pipeline
# Phase 1a: News Collector (web) + Phase 1b: CL Friday Finish (internal)
# → Phase 2: Fact-Checker → Phase 3: Trend Detector → Phase 4: Summary Writer

import time
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

my_endpoint = "https://gsantos-hackaton26-resource.services.ai.azure.com/api/projects/gsantos-hackaton26"

project_client = AIProjectClient(
    endpoint=my_endpoint,
    credential=DefaultAzureCredential(),
)

openai_client = project_client.get_openai_client()

VECTOR_STORE_ID = "vs_khpppWF0g1W4aHwZYAykAMsH"

# Track all agent calls for final summary
agent_log = []


def call_agent(agent_name, version, user_input):
    """Call an AI Foundry agent and return its response text, with monitoring."""
    print(f"  [CALLING] Agent: {agent_name} v{version}...")
    start = time.time()

    response = openai_client.responses.create(
        input=[{"role": "user", "content": user_input}],
        extra_body={
            "agent_reference": {
                "name": agent_name,
                "version": version,
                "type": "agent_reference"
            }
        },
    )

    elapsed = time.time() - start
    tokens_in = response.usage.input_tokens if response.usage else "N/A"
    tokens_out = response.usage.output_tokens if response.usage else "N/A"

    # Log tools used (if any)
    tools_used = []
    for item in response.output:
        item_type = getattr(item, "type", None)
        if item_type and item_type != "message":
            tools_used.append(item_type)

    log_entry = {
        "agent": agent_name,
        "time_sec": round(elapsed, 2),
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "tools": tools_used or ["none"],
        "status": response.status,
    }
    agent_log.append(log_entry)

    print(f"  [DONE] {agent_name} | {elapsed:.1f}s | Tokens: {tokens_in} in / {tokens_out} out | Tools: {', '.join(tools_used) or 'none'} | Status: {response.status}")

    return response.output_text


def call_rag_agent(user_input):
    """Call the Friday Finish RAG agent using file_search with the vector store."""
    print(f"  [CALLING] cl-fridayfinish (RAG with file_search)...")
    start = time.time()

    response = openai_client.responses.create(
        model="gpt-4.1",
        input=[{"role": "user", "content": user_input}],
        tools=[{"type": "file_search", "vector_store_ids": [VECTOR_STORE_ID]}],
        instructions="You are the Centrilogic Friday Finish news agent. Answer questions using the knowledge base provided. Be accurate and cite specific details from the document.",
    )

    elapsed = time.time() - start
    tokens_in = response.usage.input_tokens if response.usage else "N/A"
    tokens_out = response.usage.output_tokens if response.usage else "N/A"

    tools_used = []
    for item in response.output:
        item_type = getattr(item, "type", None)
        if item_type and item_type != "message":
            tools_used.append(item_type)

    log_entry = {
        "agent": "cl-fridayfinish (RAG)",
        "time_sec": round(elapsed, 2),
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "tools": tools_used or ["none"],
        "status": response.status,
    }
    agent_log.append(log_entry)

    print(f"  [DONE] cl-fridayfinish (RAG) | {elapsed:.1f}s | Tokens: {tokens_in} in / {tokens_out} out | Tools: {', '.join(tools_used) or 'none'} | Status: {response.status}")

    return response.output_text


query = input("Enter a news topic to analyze: ") or "Latest AI developments this week"
print(f"\n=== Query: {query} ===\n")

# Phase 1a: News Collector (web news via Bing)
print("--- Phase 1a: News Collector (Web) ---")
news_results = call_agent("news-collector", "1", query)
print(news_results)

# Phase 1b: CL Friday Finish (Centrilogic internal news via RAG)
print("\n--- Phase 1b: CL Friday Finish (RAG) ---")
cl_results = call_rag_agent(f"Find any relevant Centrilogic Friday Finish news related to: {query}")
print(cl_results)

# Combine both news sources
combined_news = f"=== Web News ===\n{news_results}\n\n=== Centrilogic Friday Finish News ===\n{cl_results}"

# Phase 2: Fact-Checker
print("\n--- Phase 2: Fact-Checker ---")
fact_check_input = f"Fact-check the following news items and assign a confidence score (1-10) to each:\n\n{combined_news}"
fact_checked = call_agent("fact-checker", "1", fact_check_input)
print(fact_checked)

# Phase 3: Trend Detector
print("\n--- Phase 3: Trend Detector ---")
trend_input = f"Analyze the following fact-checked news items and identify emerging trends, common themes, and patterns:\n\n{fact_checked}"
trends = call_agent("trend-detector", "1", trend_input)
print(trends)

# Phase 4: Summary Writer
print("\n--- Phase 4: Summary Writer ---")
summary_input = f"Create a final intelligence report based on the following(Let's emphasize Friday Finish News):\n\n=== Fact-Checked News ===\n{fact_checked}\n\n=== Trend Analysis ===\n{trends}"
report = call_agent("summary-writer", "1", summary_input)
print(report)

# === Pipeline Summary ===
print("\n" + "=" * 60)
print("PIPELINE MONITORING SUMMARY")
print("=" * 60)
total_time = sum(e["time_sec"] for e in agent_log)
total_tokens_in = sum(e["tokens_in"] for e in agent_log if isinstance(e["tokens_in"], int))
total_tokens_out = sum(e["tokens_out"] for e in agent_log if isinstance(e["tokens_out"], int))
print(f"{'Agent':<20} {'Time':>7} {'Tokens In':>10} {'Tokens Out':>11} {'Tools':<25} {'Status'}")
print("-" * 90)
for e in agent_log:
    print(f"{e['agent']:<20} {e['time_sec']:>6.1f}s {str(e['tokens_in']):>10} {str(e['tokens_out']):>11} {', '.join(e['tools']):<25} {e['status']}")
print("-" * 90)
print(f"{'TOTAL':<20} {total_time:>6.1f}s {total_tokens_in:>10} {total_tokens_out:>11}")
print("=" * 60)
