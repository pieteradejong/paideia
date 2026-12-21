// The language course: Latin and Greek side by side, one unit at a time. Each unit
// has up to six panes -- Sounds, Grammar, Words, Tables, Drill, Read -- and a
// Review mode across all the units you have opened, run as Leitner boxes.
//
// Everything checked here was generated or validated by build_language.py, so every
// answer, typed or chosen, comes with an explanation. Progress is kept in
// localStorage under one versioned key and never leaves the browser; with storage
// blocked the page still works, it just forgets.

import { load, esc, md, mdBlock } from "./shell.js";

const [latin, greek] = await Promise.all([load("language-latin.json"), load("language-greek.json")]);
const COURSES = { latin, greek };
const KEY = latin.meta.storage_key;
const INTERVALS = [0, 1, 3, 7, 21]; // days until a card in box n is due again
const NEW_PER_DAY = { adult: 15, young: 5 };

// ------------------------------------------------------------------ state ---

function blank() {
  return { profile: "adult", lenient: true, translit: true,
           answers: {}, drills: {}, boxes: {}, fresh: {}, visited: {} };
}
function readState() {
  try { return { ...blank(), ...(JSON.parse(localStorage.getItem(KEY)) ?? {}) }; } catch { return blank(); }
}
function writeState() {
  try { localStorage.setItem(KEY, JSON.stringify(state)); } catch { /* private mode */ }
}
let state = readState();

function dateKey(offset = 0) {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

// ---------------------------------------------------------------- routing ---

const PANES = [
  ["sounds",  "Sounds",  (u) => u.sounds],
  ["grammar", "Grammar", () => true],
  ["words",   "Words",   (u) => u.vocab.length],
  ["tables",  "Tables",  (u) => (u.paradigms ?? []).length],
  ["drill",   "Drill",   (u) => u.drills.length],
  ["read",    "Read",    (u) => u.graded_reading],
];
const panesFor = (unit) => PANES.filter(([, , has]) => has(unit));

function parse() {
  const [lang, unitId, pane] = location.hash.slice(1).split("/");
  // Take the course and pane from the known keys, never from the hash itself: the hash is user
  // input, and COURSES[lang] alone would accept inherited names like "constructor".
  const course = Object.keys(COURSES).find((k) => k === lang) ?? "latin";
  if (unitId === "review") return { lang: course, review: true };
  const units = COURSES[course].units;
  const unit = units.find((u) => u.id === unitId) ?? units[0];
  const ids = panesFor(unit).map(([id]) => id);
  return { lang: course, unit, pane: ids.find((id) => id === pane) ?? ids[0] };
}
let route = parse();

// ------------------------------------------------------------ the answers ---

const MARKS = /[̀-ͯ]/g;
const norm = (s) => String(s).normalize("NFC").trim().toLowerCase().replace(/\s+/g, " ");
const bare = (s) => norm(s).normalize("NFD").replace(MARKS, "").normalize("NFC").replace(/ς/g, "σ");

// Macrons are optional when typing Latin. Greek accents and breathings are part of the
// spelling, but in lenient mode a form with the right letters counts, with a note.
function judge(lang, typed, answers) {
  const t = norm(typed);
  if (!t) return null;
  const list = [].concat(answers);
  if (list.some((a) => norm(a) === t)) return { ok: true, note: "" };
  const near = list.find((a) => bare(a) === bare(t));
  if (near && lang === "latin") {
    return { ok: true, note: /̄/.test(t.normalize("NFD"))
      ? `Right word; check the long marks: **${near}**.` : `With its long marks: **${near}**.` };
  }
  if (near) {
    return state.lenient
      ? { ok: true, note: `Right form; check the accents and breathings: **${near}**.` }
      : { ok: false, note: `The letters are right but the accents or breathings are not: **${near}**.` };
  }
  return { ok: false, note: `The form is **${list[0]}**.` };
}

// Typing polytonic Greek on an ordinary keyboard: Latin letters map to Greek, and the
// marks are typed after their vowel (the Beta Code convention): ) smooth, ( rough,
// / acute, \ grave, = circumflex, | iota subscript, + diaeresis.
const BETA = { a: "α", b: "β", g: "γ", d: "δ", e: "ε", z: "ζ", h: "η", q: "θ", i: "ι", k: "κ",
  l: "λ", m: "μ", n: "ν", c: "ξ", o: "ο", p: "π", r: "ρ", s: "σ", t: "τ", u: "υ", f: "φ",
  x: "χ", y: "ψ", w: "ω" };
const MARK = { ")": "̓", "(": "̔", "+": "̈", "/": "́", "\\": "̀",
  "=": "͂", "|": "ͅ" };
// Breathing and diaeresis first, then the accent, then the subscript: the order NFC
// needs to compose them into one character.
const RANK = { "̓": 0, "̔": 0, "̈": 0, "́": 1, "̀": 1, "͂": 1, "ͅ": 2 };

function toGreek(text) {
  let out = "";
  for (const ch of text) {
    const lower = ch.toLowerCase();
    if (BETA[lower]) out += ch === lower ? BETA[lower] : BETA[lower].toUpperCase();
    else out += MARK[ch] ?? ch;
  }
  out = out.normalize("NFD").replace(/(\P{M})(\p{M}+)/gu, (_, base, marks) =>
    base + [...marks].sort((a, b) => (RANK[a] ?? 3) - (RANK[b] ?? 3)).join(""));
  return out.normalize("NFC").replace(/σ(?![\p{L}\p{M}])/gu, "ς").replace(/ς(?=\p{L})/gu, "σ");
}

// ---------------------------------------------------------------- progress ---

const unitKey = (lang, unit) => `${lang}/${unit.id}`;

function unitDone(lang, unit) {
  const answers = state.answers[unitKey(lang, unit)] ?? {};
  const drills = state.drills[unitKey(lang, unit)] ?? {};
  return unit.questions.every((q) => answers[q.id] !== undefined) && unit.drills.every((d) => drills[d.id]);
}

// Review cards come from the units you have opened: each word both ways, and every
// paradigm cell. A card is identified by language and source so it survives a rebuild.
function cardsFor(lang) {
  const data = COURSES[lang];
  const cards = [];
  for (const unit of data.units) {
    if (!state.visited[unitKey(lang, unit)]) continue;
    for (const id of unit.vocab) {
      const w = data.vocab[id];
      const same = Object.values(data.vocab).filter((v) => v.gloss === w.gloss).map((v) => v.lemma);
      cards.push({ key: `${lang}:v:${id}`, kind: "flip", front: w.headword, back: w.gloss, form: true });
      cards.push({ key: `${lang}:r:${id}`, kind: "type", front: `${w.gloss} (${w.pos})`, answer: same,
                   why: `**${w.headword}**: ${w.gloss}.` });
    }
    for (const d of unit.drills) {
      cards.push({ key: `${lang}:p:${d.id}`, kind: "type", front: d.prompt, answer: [d.answer], why: d.why });
    }
  }
  return cards;
}

function freshToday(lang) {
  const f = state.fresh[lang];
  return f && f.date === dateKey() ? f.count : 0;
}

function buildQueue(lang) {
  const today = dateKey();
  const all = cardsFor(lang);
  const due = all.filter((c) => state.boxes[c.key] && state.boxes[c.key].due <= today)
                 .sort((a, b) => state.boxes[a.key].due.localeCompare(state.boxes[b.key].due));
  const room = Math.max(0, NEW_PER_DAY[state.profile] - freshToday(lang));
  return [...due, ...all.filter((c) => !state.boxes[c.key]).slice(0, room)];
}

function grade(card, ok) {
  const prev = state.boxes[card.key];
  if (!prev) state.fresh[route.lang] = { date: dateKey(), count: freshToday(route.lang) + 1 };
  const box = ok ? Math.min((prev?.box ?? 0) + 1, INTERVALS.length - 1) : 0;
  state.boxes[card.key] = { box, due: dateKey(INTERVALS[box]) };
  writeState();
  if (box === 0) session.queue.push(card); // missed: again before the session ends
}

let session = null;
function startSession() {
  session = { lang: route.lang, queue: buildQueue(route.lang), i: 0, revealed: false, result: null };
}

// ------------------------------------------------------------------ layout ---

document.body.insertAdjacentHTML("beforeend", `
  <main class="app">
    <aside class="rail" id="rail"></aside>
    <section class="stage" id="stage"></section>
  </main>`);

document.head.insertAdjacentHTML("beforeend", `<style>
  .langswitch { display: flex; gap: 6px; margin: 0 0 12px; }
  .langswitch a { flex: 1; text-align: center; padding: 7px 0; border: 1px solid var(--line);
    border-radius: 6px; color: var(--muted); font: 600 13px/1 var(--serif); }
  .langswitch a:hover { text-decoration: none; background: var(--panel-2); color: var(--ink); }
  .langswitch a[aria-current="true"] { background: var(--accent); border-color: var(--accent); color: var(--paper); }
  .unit { max-width: 46rem; margin: 0 auto; padding: 38px 22px 110px; }
  .unit h2 { font: 600 27px/1.2 var(--serif); margin: 0 0 6px; }
  .unit .meta { font: 500 13px/1 var(--sans); letter-spacing: .1em; text-transform: uppercase;
    color: var(--faint); margin: 0 0 18px; }
  .panes { display: flex; flex-wrap: wrap; gap: 4px; margin: 0 0 28px; border-bottom: 1px solid var(--line); }
  .panes a { padding: 8px 12px; color: var(--muted); font-size: 13px; border-bottom: 2px solid transparent;
    margin-bottom: -1px; }
  .panes a:hover { text-decoration: none; color: var(--ink); }
  .panes a[aria-current="true"] { color: var(--ink); border-bottom-color: var(--accent); }
  .unit h3 { font: 600 12px/1 var(--sans); letter-spacing: .12em; text-transform: uppercase;
    color: var(--faint); margin: 38px 0 16px; }
  .unit h4 { font: 600 17px/1.3 var(--serif); margin: 26px 0 8px; }
  .reading p, .reading li { font: 16px/1.7 var(--serif); }
  .reading ul { padding-left: 20px; }
  .reading li { margin: 8px 0; }
  .scroll { overflow-x: auto; margin: 0 0 14px; }
  table.grid { border-collapse: collapse; font-size: 14px; min-width: 100%; }
  table.grid th, table.grid td { text-align: left; padding: 7px 10px; border-bottom: 1px solid var(--line);
    vertical-align: top; }
  table.grid th { font: 600 13px/1.3 var(--sans); letter-spacing: .06em; text-transform: uppercase;
    color: var(--faint); }
  table.grid td.form, .form { font: 16px/1.4 var(--serif); color: var(--ink); }
  .lang-greek .form, .lang-greek .lines .src { font-family: var(--greek); }
  table.grid td.like { color: var(--muted); font-size: 13px; }
  table.grid td.ipa { font: 13px var(--mono); color: var(--accent); white-space: nowrap; }
  .systems p { font-size: 14px; color: var(--muted); line-height: 1.55; margin: 0 0 10px; }
  .chant { font: italic 16px/1.6 var(--serif); padding: 10px 14px; background: var(--panel);
    border-radius: 6px; margin: 8px 0 14px; }
  .lang-greek .chant { font-family: var(--greek); }
  .rules dt { font: 600 13px var(--sans); margin-top: 10px; }
  .rules dd { margin: 3px 0 0; font-size: 14px; color: var(--muted); line-height: 1.55; }
  form.drill, form.card { margin: 0 0 16px; padding: 12px 14px; border: 1px solid var(--line);
    border-radius: 7px; background: var(--panel); }
  form.drill.ok { box-shadow: inset 3px 0 0 var(--attested); }
  form.drill label, form.card .front { display: block; font: 15px/1.5 var(--serif); margin: 0 0 8px; }
  .typein { display: flex; gap: 8px; }
  .typein input { flex: 1; min-width: 0; padding: 7px 10px; border: 1px solid var(--line); border-radius: 5px;
    background: var(--paper); color: var(--ink); font: 16px var(--serif); }
  .lang-greek .typein input { font-family: var(--greek); }
  .btn { padding: 7px 13px; border: 1px solid var(--line); border-radius: 5px; background: var(--paper);
    color: var(--ink); font: 13px var(--sans); cursor: pointer; }
  .btn:hover { border-color: var(--accent-soft); }
  .btn.primary { background: var(--accent); border-color: var(--accent); color: var(--paper); }
  .fb { margin: 9px 0 0; font-size: 13px; line-height: 1.5; color: var(--muted); }
  .fb.ok strong.verdict { color: var(--attested); }
  .fb.no strong.verdict { color: var(--disputed); }
  .keyhelp { font-size: 12px; color: var(--faint); line-height: 1.6; margin: 0 0 18px; }
  .keyhelp code { font: 12px var(--mono); background: var(--panel-2); padding: 0 3px; border-radius: 3px; }
  .lines { display: grid; grid-template-columns: 1fr 1fr; gap: 0 30px; }
  .line { padding: 4px 0; }
  .line.src { font: 17px/1.6 var(--serif); }
  .line.en { font: 16px/1.6 var(--serif); color: var(--muted); }
  .cardface { font: 22px/1.4 var(--serif); margin: 6px 0 14px; }
  .lang-greek .cardface.form { font-family: var(--greek); }
  .gradebar { display: flex; gap: 8px; margin-top: 10px; }
  .done-note { font-size: 14px; color: var(--muted); line-height: 1.6; }
  @media (max-width: 700px) { .lines { grid-template-columns: 1fr; } .line.en { padding-bottom: 12px; } }
</style>`);

const railEl = document.getElementById("rail");
const stageEl = document.getElementById("stage");

// ------------------------------------------------------------------- rail ----

function drawRail() {
  const { lang } = route;
  const data = COURSES[lang];
  const young = state.profile === "young";
  const due = buildQueue(lang).length;
  railEl.innerHTML = `
    <div class="langswitch">
      ${Object.keys(COURSES).map((l) => `<a href="#${l}" aria-current="${l === lang}">${esc(COURSES[l].meta.title)}</a>`).join("")}
    </div>
    <p class="trackblurb">${esc(data.meta.blurb)}</p>
    <div class="control"><label for="profile">Learner</label>
      <select id="profile">
        <option value="adult" ${young ? "" : "selected"}>Adult</option>
        <option value="young" ${young ? "selected" : ""}>Young learner</option>
      </select></div>
    ${lang === "greek" ? `
      <label class="toggle"><input type="checkbox" id="translit" ${state.translit ? "checked" : ""}> Type Greek with Latin letters</label>
      <label class="toggle"><input type="checkbox" id="lenient" ${state.lenient ? "checked" : ""}> Forgive accents and breathings</label>` : ""}
    <h3>Units</h3>
    ${data.units.map((unit) => {
      const done = unitDone(lang, unit);
      const here = !route.review && route.unit.id === unit.id;
      const meta = [young && unit.grade ? `grade ${unit.grade}` : "", `${unit.minutes} min`,
                    unit.vocab.length ? `${unit.vocab.length} words` : ""].filter(Boolean).join(" · ");
      return `<a class="lessonlink ${done ? "done" : ""}" href="#${lang}/${unit.id}" aria-current="${here}">
          <span class="tickbox">${done ? "✓" : ""}</span>
          <span>${unit.index}. ${esc(unit.title)}<br><span style="opacity:.7; font-size:13px">${esc(meta)}</span></span></a>`;
    }).join("")}
    <h3>Review</h3>
    <a class="lessonlink" href="#${lang}/review" aria-current="${!!route.review}">
      <span class="tickbox">${due || ""}</span><span>Words and forms<br>
      <span style="opacity:.7; font-size:13px">${due ? `${due} due today` : "nothing due"}</span></span></a>
    <p class="privacy">Progress is stored in this browser only. No account, no server, no telemetry.</p>`;
}

// ------------------------------------------------------------------ panes ----

function choiceBlock(scope, questions) {
  const record = state.answers[scope] ?? {};
  return questions.map((q, qi) => {
    const answered = record[q.id];
    const reveal = answered !== undefined;
    const options = q.options.map((o, oi) => {
      const chosen = reveal && answered === oi;
      const cls = ["opt", chosen && "chosen", reveal && "reveal", reveal && o.correct && "right",
                   chosen && !o.correct && "wrong"].filter(Boolean).join(" ");
      const why = reveal && (chosen || o.correct)
        ? `<span class="why">${chosen && o.correct ? "Correct. " : chosen ? "Not this one. " : "The answer: "}${md(o.why)}</span>`
        : "";
      return `<button class="${cls}" data-scope="${esc(scope)}" data-q="${esc(q.id)}" data-o="${oi}"
                ${reveal ? "disabled" : ""}>${md(o.text)}${why}</button>`;
    }).join("");
    return `<div class="q"><p class="prompt">${qi + 1}. ${md(q.prompt)}</p>${options}</div>`;
  }).join("");
}

function soundsPane(data) {
  const ph = data.phonology;
  const greekCols = route.lang === "greek";
  const head = `<tr><th>Letter</th>${greekCols ? "<th>Name</th><th>Written</th>" : ""}
    ${ph.systems.map((s) => `<th colspan="2">${esc(s.name)}</th>`).join("")}</tr>`;
  const rows = ph.letters.map((l) => `<tr><td class="form">${esc(l.letter)}</td>
    ${greekCols ? `<td class="form">${esc(l.name ?? "")}</td><td>${esc(l.translit ?? "")}</td>` : ""}
    ${ph.systems.map((s) => `<td class="ipa">[${esc(l.sounds[s.id][0])}]</td><td class="like">${md(l.sounds[s.id][1])}</td>`).join("")}</tr>`).join("");
  return `
    <div class="systems">${ph.systems.map((s) => `<p><strong>${esc(s.name)}.</strong> ${md(s.blurb)}</p>`).join("")}</div>
    <div class="scroll"><table class="grid">${head}${rows}</table></div>
    ${ph.rules.map((r) => `<h4>${esc(r.title)}</h4><div class="reading">${mdBlock(r.text)}</div>`).join("")}
    ${ph.practice_drills.length ? `<h3>Practice: ${route.lang === "latin" ? "where is the stress?" : "where is the accent?"}</h3>
      ${choiceBlock(`${route.lang}/practice`, ph.practice_drills)}` : ""}`;
}

function grammarPane(unit) {
  const young = state.profile === "young" && unit.reading_young;
  const scope = unitKey(route.lang, unit);
  const record = state.answers[scope] ?? {};
  const answered = unit.questions.filter((q) => record[q.id] !== undefined);
  const right = answered.filter((q) => q.options[record[q.id]].correct).length;
  return `
    <div class="reading">${mdBlock(young ? unit.reading_young : unit.reading)}</div>
    ${young ? `<p class="keyhelp">The short version, for young learners. Switch the learner to Adult in the
      sidebar for the full reading.</p>` : ""}
    <h3>Check yourself — ${unit.question_count} questions</h3>
    ${choiceBlock(scope, unit.questions)}
    ${answered.length === unit.questions.length
      ? `<div class="score"><strong>${right} of ${unit.questions.length}.</strong>
           The explanations under each option say why. Worth reading the ones you got right too.</div>` : ""}`;
}

function wordsPane(data, unit) {
  const rows = unit.vocab.map((id) => {
    const w = data.vocab[id];
    const said = route.lang === "latin"
      ? w.syllables.map((s, i) => (i === w.stress ? `<strong>${esc(s.toUpperCase())}</strong>` : esc(s))).join("·")
      : w.accent ? `${w.accent.kind} on the ${w.accent.position}` : "no accent of its own";
    return `<tr><td class="form">${esc(w.headword)}</td><td>${md(w.gloss)}</td>
      <td class="like">${said}</td><td class="like">${esc((w.derivatives ?? []).join(", "))}</td></tr>`;
  }).join("");
  return `
    <div class="scroll"><table class="grid">
      <tr><th>Word</th><th>Meaning</th><th>${route.lang === "latin" ? "Stress" : "Accent"}</th><th>In English</th></tr>
      ${rows}</table></div>
    <p class="keyhelp">These words join your Review once you have opened this unit.</p>
    ${unit.stress_drills.length ? `<h3>${route.lang === "latin" ? "Where is the stress?" : "Where is the accent?"}</h3>
      ${choiceBlock(`${unitKey(route.lang, unit)}/stress`, unit.stress_drills)}` : ""}`;
}

function tablesPane(data, unit) {
  const young = state.profile === "young";
  return unit.paradigms.map((id) => {
    const p = data.paradigms[id];
    const head = `<tr><th></th>${p.cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>`;
    const rows = p.rows.map((r) => `<tr><th>${esc(r)}</th>${p.forms[r].map((f) =>
      `<td class="form">${f === null ? "—" : esc(f)}</td>`).join("")}</tr>`).join("");
    return `
      <h4>${md(p.title)}</h4>
      <div class="scroll"><table class="grid">${head}${rows}</table></div>
      ${p.chant ? (young ? `<p class="chant">${esc(p.chant)}</p>`
        : `<details><summary class="keyhelp">The chant</summary><p class="chant">${esc(p.chant)}</p></details>`) : ""}
      <dl class="rules">${p.rows.map((r) => `<dt>${esc(r)}</dt><dd>${md(p.rules[r])}</dd>`).join("")}</dl>`;
  }).join("");
}

const feedback = new Map(); // drill id -> {ok, note}; transient, redrawn with the pane

function keyHelp() {
  if (route.lang !== "greek" || !state.translit) return "";
  return `<p class="keyhelp">Typing with Latin letters: ${Object.entries(BETA).map(([k, v]) =>
    `<code>${k}</code>&nbsp;${v}`).join(" ")}. After a vowel: <code>)</code> smooth, <code>(</code> rough,
    <code>/</code> acute, <code>\\</code> grave, <code>=</code> circumflex, <code>|</code> iota subscript.
    So <code>a)/nqrwpos</code> gives ἄνθρωπος.</p>`;
}

function typeIn(id, value = "") {
  const greekInput = route.lang === "greek" && state.translit;
  return `<span class="typein"><input name="answer" value="${esc(value)}" autocomplete="off" autocapitalize="off"
    spellcheck="false" lang="${route.lang === "greek" ? "grc" : "la"}" ${greekInput ? "data-greek" : ""}
    aria-label="Your answer"><button class="btn" type="submit">Check</button></span>`;
}

function verdict(result, why) {
  return `<p class="fb ${result.ok ? "ok" : "no"}"><strong class="verdict">${result.ok ? "Right." : "Not quite."}</strong>
    ${md(result.note)} ${md(why)}</p>`;
}

function drillPane(data, unit) {
  const done = state.drills[unitKey(route.lang, unit)] ?? {};
  const count = unit.drills.filter((d) => done[d.id]).length;
  return `
    <p class="keyhelp">${count} of ${unit.drills.length} forms right so far. ${route.lang === "latin"
      ? "Long marks are optional when you type." : ""}</p>
    ${keyHelp()}
    ${unit.drills.map((d) => {
      const fb = feedback.get(d.id);
      return `<form class="drill ${done[d.id] ? "ok" : ""}" data-id="${esc(d.id)}">
        <label>${md(d.prompt)}${done[d.id] && !fb ? ` <span class="pill">${esc(d.answer)}</span>` : ""}</label>
        ${typeIn(d.id, fb?.typed ?? "")}
        ${fb ? verdict(fb, d.why) : ""}</form>`;
    }).join("")}`;
}

function readPane(unit) {
  const r = unit.graded_reading;
  return `
    <h4>${esc(r.title)}</h4>
    <div class="lines">
      ${r.original.map((line, i) => `<div class="line src">${esc(line)}</div><div class="line en">${md(r.english[i])}</div>`).join("")}
    </div>
    ${r.glossed?.length ? `<h3>Not taught yet</h3><dl class="rules">${r.glossed.map(([w, g]) =>
      `<dt class="form">${esc(w)}</dt><dd>${md(g)}</dd>`).join("")}</dl>` : ""}
    <p class="keyhelp">Every other word here has been taught in this unit or an earlier one; the build
      refuses a reading that uses a word before it is taught.</p>
    ${r.leads_to ? `<p><a href="reader.html#${esc(r.leads_to)}">Now read the real thing →</a></p>` : ""}`;
}

function reviewPane() {
  if (!session || session.lang !== route.lang) startSession();
  const card = session.queue[session.i];
  if (!card) {
    return `<p class="done-note">${session.queue.length ? "That is everything due today. " : ""}Nothing is due.
      New cards come from the units you open, up to ${NEW_PER_DAY[state.profile]} a day;
      a card you get right comes back after ${INTERVALS.slice(1).join(", ")} days as it climbs the boxes,
      and a card you miss starts again.</p>`;
  }
  const box = state.boxes[card.key]?.box;
  const head = `<p class="keyhelp">Card ${session.i + 1} of ${session.queue.length} ·
    ${box === undefined ? "new" : `box ${box + 1} of ${INTERVALS.length}`}</p>`;
  if (card.kind === "flip") {
    return `${head}<form class="card"><div class="cardface form">${esc(card.front)}</div>
      ${session.revealed
        ? `<p class="cardface" style="font-size:17px">${md(card.back)}</p>
           <div class="gradebar"><button class="btn primary" type="button" data-grade="1">I knew it</button>
           <button class="btn" type="button" data-grade="0">I didn't</button></div>`
        : `<button class="btn primary" type="button" data-reveal>Show the meaning</button>`}</form>`;
  }
  return `${head}${keyHelp()}<form class="card" data-card>
    <div class="cardface">${md(card.front)}</div>
    ${session.result ? `<div class="cardface form">${esc(session.result.typed)}</div>${verdict(session.result, card.why)}
      <div class="gradebar"><button class="btn primary" type="button" data-next>Next</button></div>`
      : typeIn(card.key)}</form>`;
}

function drawStage() {
  const { lang } = route;
  const data = COURSES[lang];
  stageEl.classList.toggle("lang-greek", lang === "greek");
  if (route.review) {
    stageEl.innerHTML = `<article class="unit"><p class="meta">${esc(data.meta.title)} · review</p>
      <h2>Words and forms</h2>${reviewPane()}</article>`;
    return;
  }
  const { unit, pane } = route;
  state.visited[unitKey(lang, unit)] = true;
  writeState();
  const body = {
    sounds: () => soundsPane(data),
    grammar: () => grammarPane(unit),
    words: () => wordsPane(data, unit),
    tables: () => tablesPane(data, unit),
    drill: () => drillPane(data, unit),
    read: () => readPane(unit),
  }[pane]();
  const young = state.profile === "young";
  stageEl.innerHTML = `
    <article class="unit">
      <p class="meta">${esc(data.meta.title)} · unit ${unit.index} · ${unit.minutes} min${young && unit.grade ? ` · grade ${unit.grade}` : ""}</p>
      <h2>${esc(unit.title)}</h2>
      <nav class="panes">${panesFor(unit).map(([id, label]) =>
        `<a href="#${lang}/${unit.id}/${id}" aria-current="${id === pane}">${label}</a>`).join("")}</nav>
      ${body}
    </article>`;
}

function redraw(keepScroll = true) {
  const top = stageEl.scrollTop;
  drawRail();
  drawStage();
  stageEl.scrollTop = keepScroll ? top : 0;
}

// ----------------------------------------------------------------- events ----

stageEl.addEventListener("click", (event) => {
  const opt = event.target.closest("button.opt");
  if (opt && !opt.disabled) {
    const { scope, q, o } = opt.dataset;
    state.answers[scope] = { ...(state.answers[scope] ?? {}), [q]: +o };
    writeState();
    return redraw();
  }
  if (!session) return;
  const card = session.queue[session.i];
  if (event.target.closest("[data-reveal]")) { session.revealed = true; return redraw(); }
  const graded = event.target.closest("[data-grade]");
  if (graded && card) {
    grade(card, graded.dataset.grade === "1");
    session.i += 1; session.revealed = false;
    return redraw();
  }
  if (event.target.closest("[data-next]")) {
    session.i += 1; session.result = null;
    redraw();
    stageEl.querySelector("input[name=answer]")?.focus();
  }
});

stageEl.addEventListener("submit", (event) => {
  event.preventDefault();
  const form = event.target;
  const input = form.querySelector("input[name=answer]");
  if (!input) return;
  const typed = input.value;
  if (form.matches("[data-card]")) {
    const card = session.queue[session.i];
    const result = judge(route.lang, typed, card.answer);
    if (!result) return;
    session.result = { ...result, typed };
    grade(card, result.ok);
    redraw();
    stageEl.querySelector("[data-next]")?.focus();
    return;
  }
  const drill = route.unit.drills.find((d) => d.id === form.dataset.id);
  const result = judge(route.lang, typed, drill.answer);
  if (!result) return;
  feedback.set(drill.id, { ...result, typed });
  if (result.ok) {
    const scope = unitKey(route.lang, route.unit);
    state.drills[scope] = { ...(state.drills[scope] ?? {}), [drill.id]: true };
    writeState();
  }
  redraw();
  // Move on to the next drill not yet right, so a table can be worked through by keyboard.
  const forms = [...stageEl.querySelectorAll("form.drill")];
  const at = forms.findIndex((f) => f.dataset.id === drill.id);
  (forms.slice(at + 1).find((f) => !f.classList.contains("ok")) ?? forms[at])
    ?.querySelector("input")?.focus();
});

stageEl.addEventListener("input", (event) => {
  const input = event.target;
  if (!input.matches("input[data-greek]")) return;
  const converted = toGreek(input.value);
  if (converted !== input.value) input.value = converted;
});

railEl.addEventListener("change", (event) => {
  const { id } = event.target;
  if (id === "profile") state.profile = event.target.value;
  if (id === "lenient") state.lenient = event.target.checked;
  if (id === "translit") state.translit = event.target.checked;
  writeState();
  session = null;
  redraw();
});

addEventListener("hashchange", () => {
  const before = route;
  route = parse();
  state = readState();
  if (route.review && (!before.review || before.lang !== route.lang)) session = null;
  if (!route.review && before.unit?.id !== route.unit.id) feedback.clear();
  redraw(false);
});

redraw(false);
