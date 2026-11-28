
// Jungle Chat frontend

const base = document.body.dataset.base;
const messages = document.getElementById("messages");
const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");
const sendButton = document.getElementById("send-button");
const status = document.getElementById("status");

// Create a unique conversation ID
let sessionId = localStorage.getItem("jungleChatSession");

if (!sessionId) {
    const bytes = new Uint8Array(16);
    crypto.getRandomValues(bytes);

    sessionId = Array.from(bytes)
        .map(byte => byte.toString(16).padStart(2, "0"))
        .join("");

    localStorage.setItem("jungleChatSession", sessionId);
}

// Add a message bubble
function addMessage(role, content) {
    const bubble = document.createElement("div");

    bubble.className = "message " + role;
    bubble.textContent = content;

    messages.appendChild(bubble);
    messages.scrollTop = messages.scrollHeight;

    return bubble;
}

// Load previous messages
async function loadHistory() {
    try {
        const response = await fetch(
            `${base}/api/history/${sessionId}`
        );

        if (!response.ok) {
            throw new Error("Could not load history");
        }

        const history = await response.json();

        for (const message of history) {
            addMessage(message.role, message.content);
        }

    } catch (error) {
        status.textContent = "Could not load conversation history.";
    }
}

// Send a message
form.addEventListener("submit", async function (event) {
    event.preventDefault();

    const message = input.value.trim();

    if (!message || sendButton.disabled) {
        return;
    }

    addMessage("user", message);

    input.value = "";
    input.disabled = true;
    sendButton.disabled = true;
    status.textContent = "Thinking...";

    try {
        const response = await fetch(`${base}/api/chat`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                session_id: sessionId,
                message: message
            })
        });

        if (!response.ok) {
            throw new Error("Request failed");
        }

        const reply = addMessage("assistant", "");
        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        let buffer = "";

        // Read the streamed response
        while (true) {
            const { done, value } = await reader.read();

            if (done) {
                break;
            }

            buffer += decoder.decode(value, { stream: true });

            const lines = buffer.split("\n");
            buffer = lines.pop();

            for (const line of lines) {
                if (!line.trim()) {
                    continue;
                }

                const data = JSON.parse(line);

                if (data.token) {
                    reply.textContent += data.token;
                    messages.scrollTop = messages.scrollHeight;
                }

                if (data.error) {
                    throw new Error(data.error);
                }
            }
        }

        status.textContent = "";

    } catch (error) {
        status.textContent = "Error: " + error.message;

    } finally {
        input.disabled = false;
        sendButton.disabled = false;
        input.focus();
    }
});

// Load history when the page opens
sendButton.disabled = true;

loadHistory().finally(function () {
    sendButton.disabled = false;
});
