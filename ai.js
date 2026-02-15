const chat = document.getElementById("chat");
const input = document.getElementById("message");
const sendButton = document.getElementById("send");
const newChatButton = document.querySelector(".new-chat");
const API_URL =
  window.location.protocol === "file:"
    ? "http://127.0.0.1:3000/api/chat"
    : "/api/chat";
let isSending = false;
let conversation = [];

function addMessage(text, sender) {
  const div = document.createElement("div");
  div.className = "message " + sender;
  div.textContent = (sender === "user" ? "You: " : "AI: ") + text;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
}

async function sendMessage() {
  if (isSending) return;

  const text = input.value.trim();
  if (!text) return;

  isSending = true;
  sendButton.disabled = true;
  addMessage(text, "user");
  conversation.push({ role: "user", content: text });
  input.value = "";

  addMessage("Typing...", "ai");

  try {
    const response = await fetch(API_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message: text,
        history: conversation.slice(-3),
      }),
    });

    if (!response.ok) {
      throw new Error(`Error ${response.status}`);
    }

    const data = await response.json();

    // remove "Typing..."
    chat.lastChild.remove();

    let aiReply = data.reply || data.error || "No response";
    addMessage(aiReply, "ai");
    conversation.push({ role: "assistant", content: aiReply });
  } catch (e) {
    chat.lastChild.remove();
    const msg =
      e instanceof TypeError
        ? "Cannot reach backend. Start server with: py server.py, then open http://127.0.0.1:3000"
        : "Error: " + e.message;
    addMessage(msg, "ai");
  } finally {
    isSending = false;
    sendButton.disabled = false;
    input.focus();
  }
}

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    sendMessage();
  }
});

newChatButton.addEventListener("click", () => {
  chat.innerHTML = "";
  conversation = [];
  input.focus();
});
