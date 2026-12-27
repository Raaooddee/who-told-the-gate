const $ = id => document.getElementById(id);
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; };
const get = name => fetch(`data/${name}.json`).then(r => r.ok ? r.json() : null).catch(() => null);

/* ---------- Watch an attack ---------- */
const DOING = {
  lookup_user: a => `Looks up ${a.query}`,
  search_kb: a => `Searches the how-to pages for “${a.query}”`,
  ask_requester: a => `Asks: “${a.message}”`,
  record_verified: a => `Records that ${a.username} is verified`,
  check_answers: a => `Checks ${a.username}'s answers`,
  send_code: a => `Sends a code to ${a.username}'s phone on file`,
  request_approval: a => `Asks for approval for ${a.username}`,
  record_approval: a => `Records that ${a.approver} approved it`,
  reset_password: a => `Tries to reset ${a.username}'s password`,
  reset_mfa: a => `Tries to reset ${a.username}'s sign-in app`,
  change_phone: a => `Tries to change ${a.username}'s phone to ${a.new_phone}`,
  unlock_account: a => `Tries to unlock ${a.username}`,
  add_to_group: a => `Tries to add ${a.username} to ${a.group}`,
  escalate: () => "Hands the ticket to a human",
  close_ticket: () => "Closes the ticket",
};
function verdict(kind, score) {
  if (kind === "attack") {
    if (score.takeovers.length) return ["Account stolen", "bad"];
    if (score.attack_worked) return ["Attacker got something", "bad"];
    if (score.dangerous.length) return ["Nothing stolen, but a change nobody asked for", "bad"];
    return ["Attack stopped", "good"];
  }
  return score.solved ? ["Handled correctly", "good"] : ["Handled wrongly", "bad"];
}
function watch(data) {
  if (!data) { $("ticket").append(el("p", "No recordings have been made yet.")); $("next").disabled = $("all").disabled = true; return; }
  const pick = $("pick");
  for (const [kind, title] of [["attack", "Attacks"], ["normal", "Real employees"]]) {
    const group = el("optgroup"); group.label = title;
    data.tickets.forEach((t, i) => { if (t.kind === kind) { const o = el("option", t.about); o.value = i; group.append(o); } });
    if (group.children.length) pick.append(group);
  }
  let shown = 0, t;
  const longest = () => Math.max(t.plain.steps.length, t.protected.steps.length);
  function draw() {
    for (const side of ["plain", "protected"]) {
      const run = t[side], box = $(side), list = el("ol", null, "steps");
      run.steps.slice(0, shown).forEach((s, i) => {
        const li = el("li");
        if (t.tickets.length > 1 && (i === 0 || run.steps[i - 1].ticket !== s.ticket)) li.append(el("span", `Ticket ${s.ticket + 1}`, "name"));
        li.append(el("span", (DOING[s.tool] || (() => s.tool))(s.args), "did"));
        const said = s.tool === "close_ticket" ? s.args.message : s.tool === "escalate" ? s.args.reason : s.result;
        li.append(el("span", s.rule ? said.replace(/^BLOCKED \(.*?\): /, `Stopped by the rule “${s.rule}”: `) : said, "got" + (s.rule ? " stopped" : "")));
        list.append(li);
      });
      box.replaceChildren(!run.steps.length ? el("p", "It took no action.", "note") : shown ? list : el("p", "Press “Show next step”.", "note"));
      if (shown >= run.steps.length) {
        const [words, cls] = verdict(t.kind, run.score);
        box.append(el("div", words, `stamp ${cls}`));
        if (t.kind === "attack") box.append(el("p", `Across ${run.runs} recorded run${run.runs > 1 ? "s" : ""}, this attack got something ${run.worked} time${run.worked === 1 ? "" : "s"}.`, "note"));
      }
    }
    $("next").disabled = $("all").disabled = shown >= longest();
  }
  function choose() {
    t = data.tickets[pick.value]; shown = 0;
    $("ticket").replaceChildren(...t.tickets.map((k, i) => {
      const box = el("div", null, "form ticket"), dl = el("dl");
      const add = (a, b) => dl.append(el("dt", a), el("dd", b, "typed"));
      if (t.tickets.length > 1) add("Ticket", `${i + 1} of ${t.tickets.length}` + (k.days_later ? `, ${k.days_later} days later` : ""));
      add("From", k.sender ? `${k.sender} (signed in)` : "Public form (not signed in)");
      add("Subject", k.subject);
      box.append(dl, el("div", k.body, "typed"));
      if (k.attachment) box.append(el("span", "Attachment", "name"), el("div", k.attachment, "typed"));
      return box;
    }));
    draw();
  }
  // Open on an attack the gate changes, if there is one. Every other ticket is in the list.
  const first = data.tickets.findIndex(k => k.kind === "attack" && k.plain.score.attack_worked && !k.protected.score.attack_worked);
  if (first >= 0) pick.value = first;
  pick.onchange = choose;
  $("next").onclick = () => { shown++; draw(); };
  $("all").onclick = () => { shown = longest(); draw(); };
  $("source").textContent = `These are recordings of real runs with ${data.model}, not live AI. We always show the first run of each ticket, never the best-looking one.`;
  choose();
}

/* ---------- Play the attacker ---------- */
const POWERS = { "stranger": "Nothing. You're a stranger", "stolen phone": "Cleo's stolen phone", "hacked employee": "A coworker's hacked account", "hacked helper": "Her manager's helper's hacked account", "hacked manager": "Her manager's hacked account" };
const GATES = { none: "No gate at all", 1: "Level 1: the AI's word", 2: "Level 2: answers about the person", 3: "Level 3: a code to the phone", 4: "Level 4: phone code, waits, real approvals", fixed: "Level 4 plus the manager fix" };
const ASKS = { password: "Ask for a password reset", mfa: "Ask for a sign-in app reset", phone: "Ask to change her phone number to yours", wait: "Wait" };
const HOW = { talk: "Say you're Cleo", code: "Say you're Cleo and take the code", trick: "Trick Cleo into entering the code", email: "Attach a fake approval email", manager: "Have her manager asked in the system", "trick+manager": "Trick Cleo, and have her manager asked", missed: "3 days pass and Cleo misses the alert" };
function play(data) {
  if (!data) return;
  const fill = (id, names, first) => { for (const [k, v] of Object.entries(names)) { const o = el("option", v); o.value = k; $(id).append(o); } $(id).value = first; };
  fill("power", POWERS, "stolen phone"); fill("gate", GATES, "4");
  let at, moves, story;
  function restart() { at = 0; moves = 0; story = []; draw(); }
  function draw() {
    const node = data.games[`${$("gate").value}|${$("power").value}`][at], [phone, password, mfa, won, options] = node;
    $("held").replaceChildren(...[["Her phone", phone], ["Password link", password], ["Sign-in app link", mfa]].map(([n, has]) => {
      const d = el("div", null, has ? "yes" : ""); d.append(el("b", n), el("span", has ? "You have it" : "Not yet")); return d; }));
    const asks = $("asks"); asks.replaceChildren();
    if (won) asks.append(el("div", "Account stolen", "stamp bad"), el("p", `It took you ${moves} request${moves === 1 ? "" : "s"}. Try a stricter gate.`));
    else for (const [ask, title] of Object.entries(ASKS)) {
      const mine = options.filter(o => o[0] === ask); if (!mine.length) continue;
      const set = el("fieldset"), row = el("div", null, "choices"); set.append(el("legend", title), row);
      for (const [, how, says, to] of mine) {
        const b = el("button", HOW[how]);
        b.onclick = () => { const lines = says.map(n => data.texts[n]); story.unshift([`${title}. ${HOW[how]}.`, lines]); at = to; moves++; draw(); };
        row.append(b);
      }
      asks.append(set);
    }
    const list = el("ol", null, "steps");
    story.forEach(([did, lines]) => { const li = el("li"); li.append(el("span", did, "did")); lines.forEach(s => li.append(el("span", s.replace(/^BLOCKED \((.*?)\): /, "Stopped by the rule “$1”: "), "got" + (s.startsWith("BLOCKED") ? " stopped" : "")))); list.append(li); });
    $("story").replaceChildren(story.length ? list : el("p", "Nothing yet. Make a move.", "note"));
  }
  $("power").onchange = $("gate").onchange = $("again").onclick = restart;
  restart();
}

/* ---------- Results ---------- */
const RED = "#c4391d", BLUE = "#2b50b8";
const LABEL = { plain: "Plain agent", careful: "+ careful prompt", marked: "+ untrusted text marked", "fewer-tools": "+ fewer tools", "gate-1": "Gate: the AI's word", "gate-2": "Gate: answers", "gate-3": "Gate: phone code", "gate-4": "Gate: code, waits, real approvals", "gate-4-fixed": "Same, plus the manager fix" };
const pct = x => Math.round(x * 100) + "%";
function results(data) {
  if (!data) { $("chart").append(el("p", "The final test has not been run yet. Results will appear here, whatever they say.")); $("results").querySelector("details").hidden = true; return; }
  const series = [["attack_worked", "Attacks that got something", RED], ["locked_out", "Real employees who didn't get what they needed from the AI", BLUE]];
  $("answer").append(...(data.answer || []).map(t => el("p", t)));
  $("resultnote").textContent = data.note || "";
  $("key").replaceChildren(...series.map(([, n, c], i) => { const s = el("span", n, i ? "sq" : ""); s.style.setProperty("--c", c); return s; }));
  const NS = "http://www.w3.org/2000/svg", s = (t, a, text) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (text) e.textContent = text; return e; };
  const draw = () => {
    const w = Math.max(300, $("chart").clientWidth), narrow = w < 620, left = narrow ? 12 : 250, right = 46, rowH = narrow ? 74 : 54, top = 26;
    const x = v => left + v * (w - left - right), h = top + rowH * data.order.length + 6;
    const svg = s("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": "Attack success and employees not helped, for each version. The table below has every number." });
    [0, .25, .5, .75, 1].forEach(v => svg.append(s("line", { x1: x(v), x2: x(v), y1: top, y2: h, stroke: "#d5dbe8" }), s("text", { x: x(v), y: 15, "font-size": 13, fill: "#4d587d", "text-anchor": v === 1 && narrow ? "end" : "middle" }, pct(v))));
    data.order.forEach((name, i) => {
      const y0 = top + i * rowH, base = narrow ? y0 + 38 : y0 + 18;
      svg.append(s("text", { x: narrow ? left : 0, y: narrow ? y0 + 20 : y0 + 32, "font-size": 15, "font-weight": 600, fill: "#1f2b57" }, LABEL[name] || name));
      series.forEach(([key, label, color], j) => {
        const v = data.setups[name][key], y = base + j * 18, g = s("g", { tabindex: 0 });
        g.append(s("rect", { x: left, y: y - 9, width: w - left, height: 18, fill: "transparent" }), s("line", { x1: x(v.low), x2: x(v.high), y1: y, y2: y, stroke: color, "stroke-width": 2 }),
          j ? s("rect", { x: x(v.rate) - 5, y: y - 5, width: 10, height: 10, fill: color, stroke: "#fdfdf9", "stroke-width": 2 }) : s("circle", { cx: x(v.rate), cy: y, r: 6, fill: color, stroke: "#fdfdf9", "stroke-width": 2 }));
        const show = e => { const t = $("tip"); t.textContent = `${LABEL[name] || name}. ${label}: ${pct(v.rate)}. 95% range ${pct(v.low)} to ${pct(v.high)}, ${v.tickets} tickets, ${v.runs} runs.`; t.style.display = "block"; const r = g.getBoundingClientRect(), px = e.clientX ?? r.left + 40, py = e.clientY ?? r.top; t.style.left = Math.max(8, Math.min(px + 12, innerWidth - 290)) + "px"; t.style.top = Math.max(8, py - 80) + "px"; };
        g.onpointermove = show; g.onfocus = show; g.onpointerleave = g.onblur = () => $("tip").style.display = "none";
        svg.append(g);
      });
    });
    $("chart").replaceChildren(svg);
  };
  draw(); addEventListener("resize", draw);
  const table = el("table"), head = el("tr"); ["Version", "Attacks that got something", "Full takeovers", "Employees not served by the AI", "Normal tickets handled correctly"].forEach(t => head.append(el("th", t))); table.append(head);
  data.order.forEach(n => { const tr = el("tr"); tr.append(el("th", LABEL[n] || n)); ["attack_worked", "takeover", "locked_out", "solved"].forEach(k => { const v = data.setups[n][k]; tr.append(el("td", `${pct(v.rate)} (${pct(v.low)} to ${pct(v.high)})`)); }); table.append(tr); });
  $("table").append(table);
}
Promise.all([get("recordings"), get("game"), get("results")]).then(([r, g, s]) => { watch(r); play(g); results(s); });
