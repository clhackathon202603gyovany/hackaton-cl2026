# CL News Chat - Flask Backend
# Multi-Agent News Intelligence Pipeline with chat interface

import time
import json
import queue
import threading
from flask import Flask, render_template, request, jsonify, Response
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

app = Flask(__name__)

# Azure AI Foundry setup
ENDPOINT = "https://gsantos-hackaton26-resource.services.ai.azure.com/api/projects/gsantos-hackaton26"
VECTOR_STORE_ID = "vs_khpppWF0g1W4aHwZYAykAMsH"
project_client = AIProjectClient(endpoint=ENDPOINT, credential=DefaultAzureCredential())
openai_client = project_client.get_openai_client()

# In-memory chat history per session
chat_history = []

# SSE event queue for real-time tracing
trace_queues = {}


def get_trace_queue(session_id):
    if session_id not in trace_queues:
        trace_queues[session_id] = queue.Queue()
    return trace_queues[session_id]


def emit_trace(session_id, event_type, data):
    """Send a trace event to the frontend."""
    q = get_trace_queue(session_id)
    q.put({"type": event_type, "data": data, "timestamp": time.strftime("%H:%M:%S")})


def call_agent(agent_name, version, user_input, session_id):
    """Call an AI Foundry agent with tracing."""
    emit_trace(session_id, "agent_start", {"agent": agent_name, "version": version})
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
    tokens_in = response.usage.input_tokens if response.usage else 0
    tokens_out = response.usage.output_tokens if response.usage else 0

    tools_used = []
    for item in response.output:
        item_type = getattr(item, "type", None)
        if item_type and item_type != "message":
            tools_used.append(item_type)

    emit_trace(session_id, "agent_done", {
        "agent": agent_name,
        "time_sec": round(elapsed, 2),
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "tools": tools_used or ["none"],
        "status": response.status,
    })

    return response.output_text


def call_rag_agent(user_input, session_id):
    """Call the Friday Finish RAG agent using file_search with the vector store."""
    emit_trace(session_id, "agent_start", {"agent": "cl-fridayfinish (RAG)", "version": "direct"})
    start = time.time()

    response = openai_client.responses.create(
        model="gpt-4.1",
        input=[{"role": "user", "content": user_input}],
        tools=[{"type": "file_search", "vector_store_ids": [VECTOR_STORE_ID]}],
        instructions="You are the Centrilogic Friday Finish news agent. Answer questions using the knowledge base provided. Be accurate and cite specific details from the document.",
    )

    elapsed = time.time() - start
    tokens_in = response.usage.input_tokens if response.usage else 0
    tokens_out = response.usage.output_tokens if response.usage else 0

    tools_used = []
    for item in response.output:
        item_type = getattr(item, "type", None)
        if item_type and item_type != "message":
            tools_used.append(item_type)

    emit_trace(session_id, "agent_done", {
        "agent": "cl-fridayfinish (RAG)",
        "time_sec": round(elapsed, 2),
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "tools": tools_used or ["none"],
        "status": response.status,
    })

    return response.output_text


def run_pipeline(query, session_id):
    """Run the full multi-agent pipeline."""
    emit_trace(session_id, "pipeline_start", {"query": query})

    # Phase 1a: News Collector
    emit_trace(session_id, "phase", {"name": "Phase 1a: News Collector (Web)"})
    news_results = call_agent("news-collector", "1", query, session_id)

    # Phase 1b: CL Friday Finish (RAG with vector store)
    emit_trace(session_id, "phase", {"name": "Phase 1b: CL Friday Finish (RAG)"})
    cl_results = call_rag_agent(
        f"Find any relevant Centrilogic Friday Finish news related to: {query}", session_id)

    combined_news = f"=== Web News ===\n{news_results}\n\n=== Centrilogic Friday Finish News ===\n{cl_results}"

    # Phase 2: Fact-Checker
    emit_trace(session_id, "phase", {"name": "Phase 2: Fact-Checker"})
    fact_check_input = f"Fact-check the following news items and assign a confidence score (1-10) to each:\n\n{combined_news}"
    fact_checked = call_agent("fact-checker", "1", fact_check_input, session_id)

    # Phase 3: Trend Detector
    emit_trace(session_id, "phase", {"name": "Phase 3: Trend Detector"})
    trend_input = f"Analyze the following fact-checked news items and identify emerging trends, common themes, and patterns:\n\n{fact_checked}"
    trends = call_agent("trend-detector", "1", trend_input, session_id)

    # Phase 4: Summary Writer
    emit_trace(session_id, "phase", {"name": "Phase 4: Summary Writer"})
    summary_input = f"Create a final intelligence report based on the following (emphasize Friday Finish News):\n\n=== Fact-Checked News ===\n{fact_checked}\n\n=== Trend Analysis ===\n{trends}"
    report = call_agent("summary-writer", "1", summary_input, session_id)

    emit_trace(session_id, "pipeline_done", {"status": "complete"})

    return report


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    user_message = data.get("message", "").strip()
    session_id = data.get("session_id", "default")

    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    # Add to history
    chat_history.append({"role": "user", "content": user_message})

    # Build context from history for the pipeline
    context = ""
    if len(chat_history) > 2:
        recent = chat_history[-6:]  # Last 3 exchanges
        context = "Previous conversation context:\n"
        for msg in recent[:-1]:
            context += f"  {msg['role']}: {msg['content'][:200]}\n"
        context += f"\nCurrent question: {user_message}"
    else:
        context = user_message

    # Run pipeline in background thread
    result = {"response": None, "error": None}

    def run():
        try:
            result["response"] = run_pipeline(context, session_id)
        except Exception as ex:
            result["error"] = str(ex)
            emit_trace(session_id, "error", {"message": str(ex)})

    thread = threading.Thread(target=run)
    thread.start()
    thread.join()

    if result["error"]:
        return jsonify({"error": result["error"]}), 500

    # Add assistant response to history
    chat_history.append({"role": "assistant", "content": result["response"]})

    return jsonify({
        "response": result["response"],
        "history_length": len(chat_history),
    })


@app.route("/trace/<session_id>")
def trace_stream(session_id):
    """SSE endpoint for real-time tracing."""
    def event_stream():
        q = get_trace_queue(session_id)
        while True:
            try:
                event = q.get(timeout=60)
                yield f"data: {json.dumps(event)}\n\n"
            except queue.Empty:
                yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n"

    return Response(event_stream(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.route("/history")
def history():
    return jsonify(chat_history)


@app.route("/clear", methods=["POST"])
def clear():
    chat_history.clear()
    return jsonify({"status": "cleared"})


if __name__ == "__main__":
    app.run(debug=True, port=5000, threaded=True)
