const chat = document.getElementById("chat");
const messagesEl = document.getElementById("messages");
const welcome = document.getElementById("welcome");
const form = document.getElementById("composer");
const input = document.getElementById("message");
const send = document.getElementById("send");
const STORAGE_KEY = "my-ai-chat-v1";
let history = [];

function save() {
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(history.slice(-40))); } catch (_) {}
}
function addMessage(role, text, extraClass="") {
  welcome.hidden = true;
  const el = document.createElement("div");
  el.className = `message ${role} ${extraClass}`.trim();
  el.textContent = text;
  messagesEl.appendChild(el);
  chat.scrollTop = chat.scrollHeight;
  return el;
}
function load() {
  try {
    history = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
    if (!Array.isArray(history)) history = [];
  } catch (_) { history = []; }
  if (history.length) {
    welcome.hidden = true;
    for (const m of history) if (m.role === "user" || m.role === "model") addMessage(m.role === "model" ? "ai" : "user", m.text || "");
  }
}
async function sendMessage(text) {
  const clean = text.trim();
  if (!clean || send.disabled) return;
  addMessage("user", clean);
  const prior = history.slice(-16);
  history.push({role:"user", text:clean});
  input.value = "";
  input.style.height = "auto";
  send.disabled = true;
  send.textContent = "…";
  const pending = addMessage("ai", "لحظة أفكر…");
  try {
    const res = await fetch("/api/chat", {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({message:clean, history:prior})
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "تعذّر الاتصال بالخدمة.");
    pending.textContent = data.answer || "ما وصلني جواب.";
    history.push({role:"model", text:pending.textContent});
    save();
  } catch (err) {
    pending.textContent = err.message || "صار خطأ بالاتصال.";
    pending.classList.add("error");
    history.pop();
    if (history.length && history[history.length-1].role === "user") history.pop();
    save();
  } finally {
    send.disabled = false;
    send.textContent = "➤";
    input.focus();
    chat.scrollTop = chat.scrollHeight;
  }
}
form.addEventListener("submit", e => { e.preventDefault(); sendMessage(input.value); });
input.addEventListener("input", () => { input.style.height="auto"; input.style.height=Math.min(input.scrollHeight,150)+"px"; });
input.addEventListener("keydown", e => { if(e.key==="Enter" && !e.shiftKey){e.preventDefault();form.requestSubmit();} });
document.getElementById("newChat").addEventListener("click", () => {
  history=[]; save(); messagesEl.replaceChildren(); welcome.hidden=false; input.focus();
});
document.querySelectorAll("[data-prompt]").forEach(b => b.addEventListener("click", () => sendMessage(b.dataset.prompt)));
load();
if ("serviceWorker" in navigator) window.addEventListener("load", () => navigator.serviceWorker.register("/static/sw.js").catch(()=>{}));
