// Parallel-text reader. Original on the left, plain modern English on the right,
// line for line, with the commentary that would normally be at the foot of a
// scholarly page moved into the margin where it can be seen.
//
// The third column, "what survived into English", is the part aimed squarely at
// a modern reader: the point of contact between a dead language and the one
// they are already using.

import { load, esc, md, smarten, year } from "./shell.js";

const data = await load("readings.json");
let current = location.hash.slice(1) || data.passages[0].id;
if (!data.passages.some((p) => p.id === current)) current = data.passages[0].id;

document.body.insertAdjacentHTML("beforeend", `
  <main class="app">
    <aside class="rail" id="rail"></aside>
    <section class="stage" id="stage"></section>
  </main>`);

document.head.insertAdjacentHTML("beforeend", `<style>
  .passlink { display: block; padding: 8px 9px; border-radius: 5px; color: var(--muted); }
  .passlink:hover { background: var(--panel-2); color: var(--ink); text-decoration: none; }
  .passlink[aria-current="true"] { background: var(--accent); color: var(--paper); }
  .passlink strong { display: block; font: 600 13px/1.3 var(--serif); }
  .passlink span { font-size: 11px; opacity: .8; }
  .passage { max-width: 62rem; margin: 0 auto; padding: 40px 24px 110px; }
  .passage h2 { font: 600 27px/1.2 var(--serif); margin: 0 0 4px; }
  .passage .cite { font: 500 11px/1 var(--sans); letter-spacing: .1em; text-transform: uppercase;
    color: var(--faint); margin: 0 0 20px; }
  .headnote { font: italic 16px/1.6 var(--serif); color: var(--muted); margin: 0 0 30px;
    padding-bottom: 22px; border-bottom: 1px solid var(--line); max-width: 40rem; }
  .lines { display: grid; grid-template-columns: 1.05fr 1fr; gap: 0 34px; }
  .lines .col { font: 500 10px/1 var(--sans); letter-spacing: .12em; text-transform: uppercase;
    color: var(--faint); padding-bottom: 10px; }
  .line { padding: 4px 0; }
  .line.src { font: 17px/1.6 var(--serif); }
  .line.src.greek { font-family: var(--greek); font-size: 18px; }
  .line.en { font: 16px/1.6 var(--serif); color: var(--muted); }
  .line.noted { cursor: help; }
  .line.src.noted { box-shadow: inset 2px 0 0 var(--accent-soft); padding-left: 9px; margin-left: -11px; }
  .line.on { background: var(--panel); border-radius: 4px; }
  .notes { margin-top: 42px; padding-top: 22px; border-top: 1px solid var(--line); }
  .notes h3, .legacy h3 { font: 600 11px/1 var(--sans); letter-spacing: .12em;
    text-transform: uppercase; color: var(--faint); margin: 0 0 14px; }
  .note { display: grid; grid-template-columns: 58px 1fr; gap: 14px; margin: 0 0 16px;
    max-width: 44rem; }
  .note .n { font: 11px/1.6 var(--mono); color: var(--accent); cursor: pointer; }
  .note p { margin: 0; font: 15px/1.6 var(--serif); color: var(--muted); }
  .legacy { margin-top: 40px; padding-top: 22px; border-top: 1px solid var(--line); }
  .leg { display: grid; grid-template-columns: 150px 1fr; gap: 16px; margin: 0 0 13px;
    max-width: 46rem; align-items: baseline; }
  .leg .word { font: 16px/1.4 var(--serif); color: var(--ink); }
  .leg .word.greek { font-family: var(--greek); }
  .leg .word em { display: block; font: italic 12px/1.4 var(--sans); color: var(--faint);
    font-style: italic; }
  .leg p { margin: 0; font: 14px/1.55 var(--sans); color: var(--muted); }
  .sources { margin-top: 44px; font-size: 12px; color: var(--faint); line-height: 1.6;
    border-top: 1px solid var(--line); padding-top: 16px; }
  .sources code { font: 11px var(--mono); }
  @media (max-width: 700px) { .lines { grid-template-columns: 1fr; gap: 0; }
    .line.en { padding-bottom: 12px; } }
</style>`);

const railEl = document.getElementById("rail");
const stageEl = document.getElementById("stage");

function drawRail() {
  const greek = data.passages.filter((p) => p.language === "greek");
  const latin = data.passages.filter((p) => p.language === "latin");
  const group = (title, list) => `<h3>${title}</h3>` + list.map((p) => `
    <a class="passlink" href="#${p.id}" aria-current="${p.id === current}">
      <strong>${esc(p.title)}</strong><span>${esc(p.author)} · ${esc(p.work)}</span></a>`).join("");
  railEl.innerHTML = group("Greek", greek) + group("Latin", latin) +
    `<p class="railnote" style="color:var(--faint);font-size:12px;line-height:1.5;margin-top:22px">
       Lines with a rule down the left have a note. Hover one, or read them all below.</p>`;
}

function drawPassage() {
  const p = data.passages.find((x) => x.id === current);
  const noted = new Map((p.notes ?? []).map((n) => [n.line, n.text]));

  let grid = `<div class="col">${p.language === "greek" ? "Greek" : "Latin"}</div><div class="col">Plain English</div>`;
  for (let i = 0; i < p.original.length; i++) {
    const n = i + 1;
    const note = noted.get(n);
    grid += `<div class="line src ${p.language} ${note ? "noted" : ""}" data-line="${n}"
               ${note ? `title="${esc(note.replace(/\s+/g, " ").trim())}"` : ""}>${esc(p.original[i])}</div>
             <div class="line en ${note ? "noted" : ""}" data-line="${n}">${esc(smarten(p.english[i]))}</div>`;
  }

  const notes = (p.notes ?? []).map((n) => `
    <div class="note"><div class="n" data-goto="${n.line}">line ${n.line}</div>
      <p>${md(n.text.replace(/\s+/g, " ").trim())}</p></div>`).join("");

  const legacy = (p.legacy ?? []).map(([word, translit, gloss]) => `
    <div class="leg"><div class="word ${p.language}">${esc(word)}<em>${esc(translit)}</em></div>
      <p>${md(gloss)}</p></div>`).join("");

  stageEl.innerHTML = `
    <article class="passage">
      <p class="cite">${esc(p.author)} · ${esc(p.work)} · ${esc(year(p.date))}</p>
      <h2>${esc(p.title)}</h2>
      <p class="headnote">${esc(smarten(p.headnote.trim()))}</p>
      <div class="lines">${grid}</div>
      ${notes ? `<div class="notes"><h3>Notes</h3>${notes}</div>` : ""}
      ${legacy ? `<div class="legacy"><h3>What survived into English</h3>${legacy}</div>` : ""}
      <div class="sources">
        Translation: ${esc(smarten(data.meta.translation_note.trim()))}<br>
        Public-domain translations to read next: ${esc(p.standard)}<br>
        Canonical text: <code>${esc(p.perseus)}</code> — check against Perseus/Scaife.
      </div>
    </article>`;
  stageEl.scrollTop = 0;
}

// Hovering either half of a line highlights both, so the eye can find the pair.
stageEl.addEventListener("mouseover", (event) => {
  const line = event.target.closest(".line");
  stageEl.querySelectorAll(".line.on").forEach((el) => el.classList.remove("on"));
  if (!line) return;
  stageEl.querySelectorAll(`.line[data-line="${line.dataset.line}"]`)
    .forEach((el) => el.classList.add("on"));
});
stageEl.addEventListener("click", (event) => {
  const goto = event.target.closest("[data-goto]");
  if (!goto) return;
  const target = stageEl.querySelector(`.line.src[data-line="${goto.dataset.goto}"]`);
  target?.scrollIntoView({ behavior: "smooth", block: "center" });
});

addEventListener("hashchange", () => {
  const id = location.hash.slice(1);
  if (!data.passages.some((p) => p.id === id)) return;
  current = id;
  drawRail();
  drawPassage();
});

drawRail();
drawPassage();
