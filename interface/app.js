"use strict";
const $ = (id) => document.getElementById(id);

// textContent only: model output is never treated as HTML.
function addMessage(role, content) {
  const div = document.createElement("div");
  div.className = "msg " + role;
  div.textContent = content;
  $("log").appendChild(div);
  $("log").scrollTop = $("log").scrollHeight;
}

function setBusy(busy, status) {
  for (const id of ["text", "mic", "send"]) $(id).disabled = busy;
  $("status").textContent = status;
  if (!busy) $("text").focus();
}

async function send(text) {
  setBusy(true, "Thinking…");
  try {
    const result = await window.pywebview.api.send(text, $("speak").checked);
    if (result.reply) {
      addMessage("user", text);
      addMessage("assistant", result.reply);
      $("text").value = "";
    }
    setBusy(false, result.error || (result.stopped ? "Stopped." : ""));
  } catch {
    setBusy(false, "Something went wrong.");
  }
}

async function refreshStats() {
  const stats = await window.pywebview.api.stats();
  for (const key of ["cpu", "ram", "disk", "battery"]) {
    const value = stats[key];
    $(key).value = value ?? 0;
    $(key + "-text").textContent = value === null ? "n/a" : Math.round(value) + "%";
  }
  setTimeout(refreshStats, 2000);
}

$("form").addEventListener("submit", (event) => {
  event.preventDefault();
  const text = $("text").value.trim();
  if (text) send(text);
});

$("mic").addEventListener("click", async () => {
  setBusy(true, "Listening… pause when you finish.");
  const result = await window.pywebview.api.listen();
  if (result.text) $("text").value = result.text;
  setBusy(false, result.error || (result.text ? "Check the text, then press Send." : "Stopped."));
});

$("stop").addEventListener("click", async () => {
  await window.pywebview.api.stop();
  $("status").textContent = "Stopped.";
});

$("clear").addEventListener("click", async () => {
  await window.pywebview.api.clear();
  $("log").replaceChildren();
});

window.addEventListener("pywebviewready", async () => {
  for (const m of await window.pywebview.api.history()) addMessage(m.role, m.content);
  setBusy(false, "Ready.");
  refreshStats();
});
