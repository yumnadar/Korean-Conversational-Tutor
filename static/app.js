// Korean Conversation Tutor: frontend.
// All model output is inserted with textContent (via h()), never innerHTML.

const $ = (sel) => document.querySelector(sel);

/** Tiny element builder: h("p", {class: "x"}, "text", childNode) */
function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) {
    if (kid === null || kid === undefined || kid === "") continue;
    el.append(kid instanceof Node ? kid : String(kid));
  }
  return el;
}

const clean = (v) => {
  if (v === null || v === undefined) return "";
  const s = String(v).trim();
  return ["", "null", "none", "n/a", "na"].includes(s.toLowerCase()) ? "" : s;
};

async function api(path, body) {
  const res = await fetch(path, {
    method: body ? "POST" : "GET",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const j = await res.json();
      detail = typeof j.detail === "string" ? j.detail : detail;
    } catch {}
    throw new Error(detail);
  }
  return res.json();
}

const state = {
  register: null,       // key, e.g. "haeyo"
  registerShort: "",
  sessionId: null,
  scenario: null,
  goalsDone: new Set(),
  celebrated: false,
};

function thinking(label) {
  return h("span", { class: "thinking" }, label, h("i"), h("i"), h("i"));
}
function errorBox(msg) {
  return h("div", { class: "error", role: "alert" }, msg);
}
function setStatus(sel, node) {
  $(sel).replaceChildren(...(node ? [node] : []));
}

// ------------------------------------------------------------------ setup
async function loadRegisters() {
  const list = await api("/api/registers");
  $("#registers").replaceChildren(
    ...list.map((r, i) => {
      const [ko, en] = r.label.split(" — ");
      return h("li", { class: "rung", style: `--i:${i}`, "data-key": r.key },
        h("button", { type: "button", onclick: () => chooseRegister(r) },
          h("span", { class: "rung-ko" }, ko),
          h("span", { class: "rung-en" }, en || ""),
          h("span", { class: "rung-hint" }, r.hint),
        ),
      );
    }),
  );
}

async function loadModelNote() {
  try {
    const m = await api("/api/health");
    $("#modelNote").textContent = `Running on ${m.provider} · ${m.reply_model}`;
  } catch {
    $("#modelNote").textContent = "Server not reachable";
  }
}

async function chooseRegister(r) {
  state.register = r.key;
  state.registerShort = r.short;
  document.querySelectorAll(".rung").forEach((el) =>
    el.setAttribute("aria-current", el.dataset.key === r.key ? "true" : "false"));
  $("#sceneHeading").textContent = `Choose a scene in ${r.short}`;
  $("#sceneBlock").hidden = false;
  $("#scenarios").replaceChildren();
  setStatus("#setupStatus", thinking("Loading scenes"));
  try {
    const { scenarios } = await api(`/api/scenarios?register=${encodeURIComponent(r.key)}`);
    setStatus("#setupStatus", null);
    renderScenarios(scenarios);
    $("#sceneBlock").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (e) {
    setStatus("#setupStatus", errorBox(e.message));
  }
}

function renderScenarios(list) {
  $("#scenarios").replaceChildren(
    ...list.map((s) =>
      h("li", {},
        h("button", { type: "button", class: "scene", onclick: () => startScene(s.id) },
          h("span", { class: "scene-head" },
            h("span", { class: "scene-title" }, s.title_en),
            h("span", { class: "scene-ko" }, s.title_ko),
            h("span", { class: "level" }, s.level),
          ),
          h("p", { class: "scene-setting" }, s.setting),
          h("p", { class: "scene-roles" },
            "You play ", h("b", {}, s.student_role), "; the bot plays ", h("b", {}, s.character_role), "."),
        ),
      ),
    ),
  );
}

$("#customForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const description = $("#customText").value.trim();
  if (description.length < 3 || !state.register) return;
  const btn = e.submitter || $("#customForm .btn");
  btn.disabled = true;
  setStatus("#setupStatus", thinking("Building your scene"));
  try {
    const { scenario } = await api("/api/scenarios/custom", { register: state.register, description });
    await startScene(scenario.id);
  } catch (err) {
    setStatus("#setupStatus", errorBox(err.message));
  } finally {
    btn.disabled = false;
  }
});

// ------------------------------------------------------------------ scene
async function startScene(scenarioId) {
  setStatus("#setupStatus", thinking("Setting the scene"));
  try {
    const data = await api("/api/start", { register: state.register, scenario_id: scenarioId });
    Object.assign(state, {
      sessionId: data.session_id, scenario: data.scenario,
      goalsDone: new Set(), celebrated: false,
    });
    setStatus("#setupStatus", null);
    showChat(true);
    renderBrief(data.scenario);
    $("#chatRegister").textContent = data.register;
    $("#chatTitle").textContent = `${data.scenario.title_en} · ${data.scenario.title_ko}`;
    $("#log").replaceChildren();
    addBotLine(data.opening);
    window.scrollTo({ top: 0 });
    $("#input").focus();
  } catch (e) {
    setStatus("#setupStatus", errorBox(e.message));
  }
}

function showChat(on) {
  $("#setup").hidden = on;
  $("#chat").hidden = !on;
  $("#composer").hidden = !on;
}

function renderBrief(s) {
  $("#briefSetting").textContent = s.setting;
  $("#briefRoles").replaceChildren(
    "You play ", h("b", {}, s.student_role), ". The bot plays ", h("b", {}, s.character_role), ".");
  $("#goals").replaceChildren(...s.goals.map((g) => h("li", { "data-id": g.id }, g.text)));
  $("#expressions").replaceChildren(
    ...s.key_expressions.map((x) =>
      h("li", {},
        h("button", { type: "button", class: "expr-ko", title: "Put this in the reply box",
          onclick: () => insertText(x.ko) }, x.ko),
        h("span", { class: "expr-en" }, x.en),
      ),
    ),
  );
  updateGoals([]);
  $("#briefDetails").open = window.matchMedia("(min-width: 861px)").matches;
}

function updateGoals(doneIds) {
  const fresh = doneIds.filter((id) => !state.goalsDone.has(id));
  doneIds.forEach((id) => state.goalsDone.add(id));
  document.querySelectorAll("#goals li").forEach((li) => {
    const done = state.goalsDone.has(li.dataset.id);
    li.classList.toggle("done", done);
    li.classList.toggle("just-done", fresh.includes(li.dataset.id));
  });
  const total = state.scenario ? state.scenario.goals.length : 0;
  $("#goalsCount").textContent = `${state.goalsDone.size} of ${total} done`;
  return fresh;
}

// ------------------------------------------------------------------ turns
function addBotLine(text) {
  const role = state.scenario ? state.scenario.character_role : "";
  $("#log").append(h("li", { class: "line-bot" },
    h("span", { class: "speaker" }, role),
    h("p", { class: "said", lang: "ko" }, text),
  ));
  scrollDown();
}

function addYouLine(text) {
  const notes = h("div", { class: "notes pending" }, thinking("Checking your Korean"));
  $("#log").append(h("li", { class: "line-you" },
    h("p", { class: "said", lang: "ko" }, text),
    notes,
  ));
  scrollDown();
  return notes;
}

function fillNotes(notes, fb, freshGoals) {
  if (!fb) { notes.remove(); return; }
  if (fb.error) {
    notes.className = "notes pending";
    notes.replaceChildren(h("p", { class: "tip" }, "Feedback isn't available for this line. The conversation can continue."));
    return;
  }
  const parts = [];
  if (clean(fb.did_well)) parts.push(h("p", { class: "praise" }, clean(fb.did_well)));

  (fb.corrections || []).forEach((c) => {
    parts.push(h("div", {},
      h("p", {},
        clean(c.category) ? h("span", { class: "cat" }, clean(c.category)) : null,
        h("span", { class: "fix-was", lang: "ko" }, clean(c.original)),
      ),
      h("p", { class: "fix-better", lang: "ko" }, clean(c.better)),
      h("p", { class: "fix-meta" }, [clean(c.gloss) && `“${clean(c.gloss)}”`, clean(c.why)].filter(Boolean).join(" — ")),
    ));
  });

  const rc = fb.register_check || {};
  const slipped = rc.on_target === false || String(rc.on_target).toLowerCase() === "false";
  if (slipped) {
    const used = clean(rc.used_instead) || "another register";
    parts.push(h("p", { class: "slip" }, `You switched to ${used}. ${clean(rc.note)}`.trim()));
  }
  if (clean(fb.pattern_note)) parts.push(h("p", { class: "focus" }, h("strong", {}, "Keeps coming up: "), clean(fb.pattern_note)));
  if (clean(fb.tip)) parts.push(h("p", { class: "tip" }, clean(fb.tip)));

  if (freshGoals.length && state.scenario) {
    const names = state.scenario.goals.filter((g) => freshGoals.includes(g.id)).map((g) => g.text);
    parts.push(h("p", { class: "goal-hit" }, `Goal done: ${names.join("; ")}`));
  }

  if (!parts.length) { notes.remove(); return; }
  const hasFixes = (fb.corrections || []).length || slipped;
  notes.className = "notes" + (hasFixes ? "" : " clean");
  notes.replaceChildren(...parts);
}

async function send(e) {
  e?.preventDefault();
  const input = $("#input");
  const text = input.value.trim();
  if (!text || !state.sessionId) return;
  input.value = "";
  autoGrow();
  const notes = addYouLine(text);
  $("#send").disabled = true;
  setStatus("#chatStatus", thinking("Waiting for a reply"));
  const sid = state.sessionId;
  try {
    const { reply, turn } = await api("/api/message", { session_id: sid, text });
    setStatus("#chatStatus", null);
    addBotLine(reply);
    $("#send").disabled = false;
    input.focus();
    // Feedback arrives separately so the reply is never held up by it.
    api(`/api/feedback?session_id=${sid}&turn=${turn}`)
      .then((d) => {
        if (sid !== state.sessionId) return;
        const fresh = updateGoals(d.goals_done || []);
        fillNotes(notes, d.feedback, fresh);
        if (d.complete && !state.celebrated) celebrate();
      })
      .catch(() => fillNotes(notes, { error: true }, []));
  } catch (err) {
    notes.remove();
    setStatus("#chatStatus", errorBox(`${err.message}. Check that the server and model are running, then send again.`));
    input.value = text;
    $("#send").disabled = false;
  }
}

async function celebrate() {
  state.celebrated = true;
  let line = "You completed every goal in this scene.";
  try {
    const r = await api(`/api/summary?session_id=${state.sessionId}`);
    const issues = Object.entries(r.issues || {}).map(([k, v]) => `${k} ×${v}`).join(", ");
    line += ` ${r.turns} turns${issues ? `; most corrections were ${issues}` : "; no corrections"}.`;
  } catch {}
  $("#log").append(h("li", { class: "scene-done" },
    h("p", {}, line),
    h("button", { type: "button", class: "btn", onclick: backToScenes }, "Try another scene"),
  ));
  scrollDown();
}

// ------------------------------------------------------------------ helpers
function insertText(t) {
  const i = $("#input");
  i.value = i.value ? `${i.value} ${t}` : t;
  autoGrow();
  i.focus();
}
function autoGrow() {
  const i = $("#input");
  i.style.height = "auto";
  i.style.height = Math.min(i.scrollHeight, 140) + "px";
}
function scrollDown() {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  window.scrollTo({ top: document.body.scrollHeight, behavior: reduce ? "auto" : "smooth" });
}
function backToScenes() {
  state.sessionId = null;
  showChat(false);
  $("#sceneBlock").hidden = false;
  $("#sceneBlock").scrollIntoView({ block: "start" });
}

$("#composer").addEventListener("submit", send);
$("#input").addEventListener("input", autoGrow);
$("#input").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) send(e);  // isComposing: don't send mid-한글 IME input
});
$("#newScene").addEventListener("click", backToScenes);
$("#changeLevel").addEventListener("click", () => {
  backToScenes();
  $("#sceneBlock").hidden = true;
  window.scrollTo({ top: 0 });
});

loadModelNote();
loadRegisters().catch((e) => setStatus("#setupStatus", errorBox(`${e.message}. Is the server running?`)));
