// Index of the essay track. The essays themselves are pre-rendered to
// web/essays/*.html by build_essays.py, so this page is only a table of contents.

import { load, esc } from "./shell.js";

const data = await load("essays.json");

document.body.insertAdjacentHTML("beforeend", `
  <main class="prose">
    <p class="eyebrow">Essays</p>
    <h1>The long form</h1>
    <p class="deck">Arguments that do not fit in a lesson. One source file each;
      the same markdown renders this page and a print PDF.</p>
    <div id="list"></div>
  </main>`);

document.head.insertAdjacentHTML("beforeend", `<style>
  .essay { display: block; padding: 20px 0; border-bottom: 1px solid var(--line); color: var(--ink); }
  .essay:hover { text-decoration: none; }
  .essay:hover h2 { color: var(--accent); }
  .essay h2 { margin: 0 0 6px; font: 600 21px/1.25 var(--serif); }
  .essay p { margin: 0 0 8px; font: italic 15px/1.55 var(--serif); color: var(--muted); }
  .essay .meta { font: 11px/1 var(--sans); letter-spacing: .1em; text-transform: uppercase;
    color: var(--faint); font-style: normal; }
</style>`);

document.getElementById("list").innerHTML = data.essays.map((e) => `
  <a class="essay" href="essays/${esc(e.slug)}.html">
    <h2>${esc(e.title)}</h2>
    <p>${esc(e.deck)}</p>
    <p class="meta">Essay ${e.issue} · ${esc(e.date)} · ${e.minutes} min${
      e.tags.length ? ` · ${e.tags.map(esc).join(", ")}` : ""}</p>
  </a>`).join("") || `<p class="empty">No essays built yet. Run <code>make data</code>.</p>`;
