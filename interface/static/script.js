// CL News Chat - Frontend Logic
const sessionId = "session_" + Date.now();
let eventSource = null;
let totalTime = 0;
let totalTokensIn = 0;
let totalTokensOut = 0;
let agentCount = 0;
let isProcessing = false;

// DOM elements
const chatMessages = document.getElementById("chat-messages");
const chatInput = document.getElementById("chat-input");
const btnSend = document.getElementById("btn-send");
const btnTrace = document.getElementById("btn-trace");
const btnClear = document.getElementById("btn-clear");
const btnCloseTrace = document.getElementById("btn-close-trace");
const btnClearTrace = document.getElementById("btn-clear-trace");
const tracePanel = document.getElementById("trace-panel");
const traceLog = document.getElementById("trace-log");

// Auto-resize textarea
chatInput.addEventListener("input", () => {
    chatInput.style.height = "auto";
    chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + "px";
});

// Send on Enter (Shift+Enter for new line)
chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

btnSend.addEventListener("click", sendMessage);

// Toggle trace panel
btnTrace.addEventListener("click", () => {
    tracePanel.classList.toggle("hidden");
    btnTrace.classList.toggle("active");
});

btnClear.addEventListener("click", clearChat);
btnCloseTrace.addEventListener("click", () => {
    tracePanel.classList.add("hidden");
    btnTrace.classList.remove("active");
});
btnClearTrace.addEventListener("click", clearTraceLog);

// Suggestion buttons
function sendSuggestion(btn) {
    chatInput.value = btn.textContent;
    sendMessage();
}

function sendMessage() {
    const message = chatInput.value.trim();
    if (!message || isProcessing) return;

    // Remove welcome message
    const welcome = chatMessages.querySelector(".welcome-message");
    if (welcome) welcome.remove();

    // Add user message
    addMessage("user", message);
    chatInput.value = "";
    chatInput.style.height = "auto";

    // Show typing indicator
    showTyping();

    // Reset trace stats
    resetTraceStats();

    // Open trace panel automatically
    tracePanel.classList.remove("hidden");
    btnTrace.classList.add("active");

    // Start SSE for tracing
    startTraceStream();

    // Send to backend
    isProcessing = true;
    btnSend.disabled = true;

    fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, session_id: sessionId }),
    })
        .then((res) => res.json())
        .then((data) => {
            removeTyping();
            if (data.error) {
                addMessage("bot", "Error: " + data.error);
            } else {
                addMessage("bot", data.response);
            }
        })
        .catch((err) => {
            removeTyping();
            addMessage("bot", "Connection error. Please try again.");
        })
        .finally(() => {
            isProcessing = false;
            btnSend.disabled = false;
            chatInput.focus();
        });
}

function addMessage(role, content) {
    const div = document.createElement("div");
    div.className = `message ${role}`;

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = role === "user" ? "You" : "CL";

    const contentDiv = document.createElement("div");
    contentDiv.className = "message-content";
    contentDiv.textContent = content;

    div.appendChild(avatar);
    div.appendChild(contentDiv);
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function showTyping() {
    const div = document.createElement("div");
    div.className = "message bot";
    div.id = "typing";

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = "CL";

    const indicator = document.createElement("div");
    indicator.className = "message-content typing-indicator";
    indicator.innerHTML = "<span></span><span></span><span></span>";

    div.appendChild(avatar);
    div.appendChild(indicator);
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function removeTyping() {
    const typing = document.getElementById("typing");
    if (typing) typing.remove();
}

function clearChat() {
    fetch("/clear", { method: "POST" }).then(() => {
        chatMessages.innerHTML = `
            <div class="welcome-message">
                <div class="welcome-icon">📰</div>
                <h2>Welcome to CL News Chat</h2>
                <p>Ask me about any news topic. I'll collect news from the web and Centrilogic Friday Finish, fact-check it, detect trends, and create an intelligence report.</p>
                <div class="suggestions">
                    <button class="suggestion" onclick="sendSuggestion(this)">Latest AI developments this week</button>
                    <button class="suggestion" onclick="sendSuggestion(this)">Cloud computing trends</button>
                    <button class="suggestion" onclick="sendSuggestion(this)">Centrilogic news and updates</button>
                </div>
            </div>`;
        clearTraceLog();
    });
}

// === Tracing ===

function startTraceStream() {
    if (eventSource) eventSource.close();

    eventSource = new EventSource(`/trace/${sessionId}`);
    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleTraceEvent(data);
    };
    eventSource.onerror = () => {
        // Connection closed, expected after pipeline finishes
    };
}

function handleTraceEvent(event) {
    if (event.type === "heartbeat") return;

    const entry = document.createElement("div");
    entry.className = `trace-entry ${event.type.replace("_", "-")}`;

    const time = document.createElement("span");
    time.className = "trace-time";
    time.textContent = event.timestamp || "";

    const text = document.createElement("span");

    switch (event.type) {
        case "pipeline_start":
            text.textContent = `▶ Pipeline started: "${event.data.query}"`;
            resetPipelineSteps();
            break;

        case "phase":
            text.textContent = `📋 ${event.data.name}`;
            break;

        case "agent_start":
            text.textContent = `🔄 Calling ${event.data.agent} v${event.data.version}...`;
            setPipelineStep(event.data.agent, "active");
            break;

        case "agent_done":
            const d = event.data;
            text.textContent = `✅ ${d.agent} | ${d.time_sec}s | ${d.tokens_in}→${d.tokens_out} tokens | Tools: ${d.tools.join(", ")}`;
            setPipelineStep(d.agent, "done", d.time_sec + "s");

            totalTime += d.time_sec;
            totalTokensIn += d.tokens_in || 0;
            totalTokensOut += d.tokens_out || 0;
            agentCount++;
            updateStats();
            break;

        case "pipeline_done":
            text.textContent = `🏁 Pipeline complete`;
            if (eventSource) eventSource.close();
            break;

        case "error":
            text.textContent = `❌ Error: ${event.data.message}`;
            break;

        default:
            text.textContent = JSON.stringify(event.data);
    }

    entry.appendChild(time);
    entry.appendChild(text);
    traceLog.appendChild(entry);
    traceLog.scrollTop = traceLog.scrollHeight;
}

function setPipelineStep(agentName, state, timeText) {
    const step = document.querySelector(`.pipeline-step[data-agent="${agentName}"]`);
    if (!step) return;
    step.className = `pipeline-step ${state}`;
    if (timeText) {
        step.querySelector(".step-time").textContent = timeText;
    }
}

function resetPipelineSteps() {
    document.querySelectorAll(".pipeline-step").forEach((step) => {
        step.className = "pipeline-step";
        step.querySelector(".step-time").textContent = "";
    });
}

function resetTraceStats() {
    totalTime = 0;
    totalTokensIn = 0;
    totalTokensOut = 0;
    agentCount = 0;
    updateStats();
}

function updateStats() {
    document.getElementById("stat-time").textContent = totalTime.toFixed(1) + "s";
    document.getElementById("stat-tokens-in").textContent = totalTokensIn.toLocaleString();
    document.getElementById("stat-tokens-out").textContent = totalTokensOut.toLocaleString();
    document.getElementById("stat-agents").textContent = agentCount;
}

function clearTraceLog() {
    traceLog.innerHTML = "";
    resetPipelineSteps();
    resetTraceStats();
}
