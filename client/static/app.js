const form = document.querySelector("#form");
const chat = document.querySelector("#chat");
const message = document.querySelector("#message");
const threadId = document.querySelector("#threadId");
const operator = document.querySelector("#operator");
const autoApprove = document.querySelector("#autoApprove");
const send = document.querySelector("#send");
const statusLabel = document.querySelector("#status");

const fields = {
  trace: document.querySelector("#trace"),
  intent: document.querySelector("#intent"),
  confidence: document.querySelector("#confidence"),
  tool: document.querySelector("#tool"),
  critic: document.querySelector("#critic"),
  identity: document.querySelector("#identity"),
  approval: document.querySelector("#approval"),
  audit: document.querySelector("#audit"),
  state: document.querySelector("#state"),
  console: document.querySelector("#console"),
};

function addMessage(role, text, meta) {
  const card = document.createElement("article");
  card.className = `message ${role}`;

  const label = document.createElement("div");
  label.className = "meta";
  label.textContent = meta || role;

  const body = document.createElement("div");
  body.textContent = text || "(sin contenido)";

  card.append(label, body);
  chat.append(card);
  chat.scrollTop = chat.scrollHeight;
}

function updateInspector(response) {
  const state = response.state || {};
  const trace = state.agent_trace || [];

  fields.trace.innerHTML = "";
  if (trace.length === 0) {
    fields.trace.textContent = "Sin ejecución";
  } else {
    for (const item of trace) {
      const chip = document.createElement("span");
      chip.className = "chip";
      chip.textContent = item;
      fields.trace.append(chip);
    }
  }

  fields.intent.textContent = state.intent || "-";
  fields.confidence.textContent =
    typeof state.confidence === "number" ? state.confidence.toFixed(2) : "-";
  fields.tool.textContent = state.selected_tool || "ninguna";
  fields.critic.textContent = state.critic_status || "no aplicado";
  fields.identity.textContent = state.identity_message || String(Boolean(state.identity_verified));
  fields.approval.textContent = state.approval_message || String(Boolean(state.human_approved));
  fields.audit.textContent = state.audit_id || "no generado";
  fields.state.textContent = JSON.stringify(state, null, 2);
  fields.console.textContent = response.console || "";
}

async function sendMessage(text) {
  const body = {
    message: text,
    thread_id: threadId.value.trim(),
    operator: operator.value.trim(),
    auto_approve: autoApprove.checked,
  };

  send.disabled = true;
  statusLabel.textContent = "Ejecutando grafo...";
  addMessage("user", text, body.thread_id || "nuevo thread");

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "Error desconocido");
    }

    threadId.value = data.thread_id;
    updateInspector(data);
    addMessage(
      "assistant",
      data.state?.final_response || data.state?.error || "El sistema no generó respuesta.",
      `${data.elapsed_ms} ms`
    );
    statusLabel.textContent = "Listo";
  } catch (error) {
    addMessage("assistant", error.message, "Error");
    statusLabel.textContent = "Error";
  } finally {
    send.disabled = false;
    message.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = message.value.trim();
  if (!text) return;
  message.value = "";
  sendMessage(text);
});

document.querySelectorAll("[data-example]").forEach((button) => {
  button.addEventListener("click", () => {
    message.value = button.dataset.example;
    message.focus();
  });
});

addMessage(
  "assistant",
  "Cliente listo. Usa una prueba rápida o escribe una solicitud para ejecutar el sistema multiagente.",
  "Sistema"
);
