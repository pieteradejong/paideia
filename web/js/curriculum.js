// The reading plan: docs/curriculum.md as a page. Built from data/curated/curriculum.yaml
// by build_curriculum.py, which computes the week labels; this view only shows them,
// with a filter that narrows every section to the readings that match.

import { load, esc, md, mdBlock } from "./shell.js";

const data = await load("curriculum.json");
const c = data.counts;

function materials(r) {
  const out = [];
  const free = r.free.map((f) => {
    const who = f.by ? `, ${esc(f.by)}` : "";
    const kind = f.kind === "original" ? "original" : f.kind;
    return `<a href="${esc(f.url)}" rel="noopener">${esc(f.label)}${who}</a> <span class="kind">(${esc(kind)})</span>`;
  });
  if (free.length) out.push(`<li><span class="lab">Free</span> ${free.join(" · ")}</li>`);
  for (const b of r.buy) {
    const title = b.title ? `<em>${esc(b.title)}</em>, ` : "";
    const by = b.by ? `${esc(b.by)}, ` : "";
    const note = b.note ? ` — ${esc(b.note)}` : "";
    out.push(`<li><span class="lab">Buy</span> ${title}${by}${esc(b.publisher)} ${esc(b.year)}, ISBN ${esc(b.isbn13)}${note}</li>`);
  }
  const pages = { track: "learn.html", lesson: "learn.html", passage: "reader.html",
                  essay: "essays.html", language: "language.html" };
  const site = r.site.map((ref) => {
    const [kind, id] = ref.split(":");
    const href = kind === "essay" ? `essays/${id}.html` : pages[kind];
    return href ? `<a href="${esc(href)}">${esc(kind)}: ${esc(id)}</a>` : "";
  }).filter(Boolean);
  if (site.length) out.push(`<li><span class="lab">In this site</span> ${site.join(" · ")}</li>`);
  if (r.young) out.push(`<li><span class="lab">Young learners</span> ${md(r.young)}</li>`);
  return out.length ? `<ul class="mat">${out.join("")}</ul>` : "";
}

function reading(r) {
  const when = r.when ? `<span class="when">${esc(r.when)}</span>` : "";
  const hay = `${r.author} ${r.title} ${r.selection} ${r.why || ""}`.toLowerCase();
  return `
    <article class="rd" data-hay="${esc(hay)}">
      <p class="meta">${when}<span>${r.hours} h</span>${r.modern ? '<span>in copyright</span>' : ""}</p>
      <h4>${esc(r.author)}, <cite>${esc(r.title)}</cite></h4>
      <p class="sel">${md(r.selection)}</p>
      ${r.why ? `<p class="why">${md(r.why)}</p>` : ""}
      ${materials(r)}
    </article>`;
}

const strands = data.strands.map((s) => `
  <section class="grp" id="strand-${esc(s.id)}">
    <h3>${esc(s.title)}</h3>
    ${mdBlock(s.blurb)}
    ${s.readings.map(reading).join("")}
  </section>`).join("");

const stages = data.stages.map((st) => `
  <section class="grp" id="${esc(st.id)}">
    <h2>${esc(st.title)}</h2>
    <p class="stagemeta">Adult pace: ${st.weeks} weeks, ${st.hours} reading hours. Young learners: year ${st.young_year} of the cycle.</p>
    ${mdBlock(st.blurb)}
    <p class="younote">${md(st.young)}</p>
    ${st.units.map((u) => `<h3>${esc(u.title)}</h3>${u.readings.map(reading).join("")}`).join("")}
  </section>`).join("");

const electives = data.electives.shelves.length ? `
  <h2 id="electives">Electives</h2>
  ${mdBlock(data.electives.blurb)}
  ${data.electives.shelves.map((sh) => `
    <section class="grp" id="shelf-${esc(sh.id)}">
      <h3>${esc(sh.title)}</h3>
      ${sh.blurb ? mdBlock(sh.blurb) : ""}
      ${sh.readings.map(reading).join("")}
    </section>`).join("")}` : "";

const jump = [
  ...data.stages.map((st) => `<a href="#${esc(st.id)}">${esc(st.title.replace(/^Stage \d+: /, ""))}</a>`),
  `<a href="#strands">Strands</a>`,
  ...(data.electives.shelves.length ? [`<a href="#electives">Electives</a>`] : []),
  `<a href="#position">Position</a>`,
].join("");

document.body.insertAdjacentHTML("beforeend", `
  <main class="prose curriculum">
    <p class="eyebrow">Curriculum</p>
    <h1>What to read, in what order</h1>
    <p class="deck">${c.readings} readings in ${c.stages} stages, with ${c.strands} strands alongside${
      c.electives ? ` and ${c.electives} electives outside the schedule` : ""}. About ${data.total_weeks} weeks at
      ${data.hours_per_week} hours a week. Every reading has a free text, an edition to buy, or both.</p>
    ${mdBlock(data.intro)}
    <nav class="jump" aria-label="Sections">${jump}</nav>
    <div class="control filter">
      <label for="q">Filter readings</label>
      <input id="q" type="search" placeholder="Author, title or subject" autocomplete="off">
      <p class="hits" aria-live="polite"></p>
    </div>
    ${stages}
    <h2 id="strands">The strands</h2>
    <p>These run alongside the stages for the whole course, at their own pace.</p>
    ${strands}
    ${electives}
    <h2 id="position">Editorial position</h2>
    ${mdBlock(data.position)}
    <p class="colophon">The same plan as <a href="https://github.com/pieteradejong/paideia/blob/main/docs/curriculum.md">docs/curriculum.md</a>,
      generated from one source file.</p>
  </main>`);

document.head.insertAdjacentHTML("beforeend", `<style>
  main.curriculum { max-width: 46rem; }
  .curriculum a { text-decoration: underline; text-underline-offset: 2px; }
  .jump { display: flex; flex-wrap: wrap; gap: 6px; margin: 26px 0 18px; }
  .jump a { padding: 6px 11px; border: 1px solid var(--line); border-radius: 99px; color: var(--ink);
    font: 14px/1.2 var(--sans); text-decoration: none; background: var(--panel); }
  .jump a:hover { border-color: var(--accent-soft); }
  @media (pointer: coarse) { .jump a { min-height: 44px; display: inline-flex; align-items: center; } }
  .filter label { font-size: 13px; }
  .filter input[type="search"] { font-size: 16px; padding: 9px 13px; }
  .hits { font: 14px/1.4 var(--sans); color: var(--muted); margin: 6px 0 0; min-height: 1.4em; }
  .stagemeta, .younote { font: 15px/1.55 var(--sans) !important; color: var(--muted); }
  .rd { padding: 16px 0 14px; border-bottom: 1px solid var(--line); }
  .rd .meta { display: flex; flex-wrap: wrap; gap: 4px 12px; margin: 0 0 4px; font: 500 13px/1.3 var(--sans);
    color: var(--muted); }
  .rd .meta .when { color: var(--accent); }
  .rd h4 { margin: 0 0 4px; font: 600 18px/1.35 var(--serif); }
  .rd cite { font-style: italic; }
  .rd .sel { margin: 0 0 6px; color: var(--muted); }
  .rd .why { margin: 0 0 8px; }
  .mat { list-style: none; padding: 0; margin: 6px 0 0; }
  .prose .mat li { font: 15px/1.55 var(--sans); margin: 3px 0; overflow-wrap: anywhere; }
  .mat .lab { display: inline-block; min-width: 4.5em; font-weight: 600; color: var(--ink); }
  .mat .kind { color: var(--muted); }
  .grp[hidden], .rd[hidden] { display: none; }
</style>`);

// The header is sticky and wraps to two rows on a phone: keep jump targets out from under it.
const bar = document.querySelector("header.bar");
const pad = () => { document.documentElement.style.scrollPaddingTop = `${bar.offsetHeight + 12}px`; };
pad();
addEventListener("resize", pad);
if (location.hash) document.querySelector(location.hash)?.scrollIntoView();

const input = document.getElementById("q");
const hits = document.querySelector(".hits");
const all = [...document.querySelectorAll(".rd")];
input.addEventListener("input", () => {
  const q = input.value.trim().toLowerCase();
  let shown = 0;
  for (const el of all) {
    const ok = !q || el.dataset.hay.includes(q);
    el.hidden = !ok;
    if (ok) shown += 1;
  }
  for (const g of document.querySelectorAll(".grp")) {
    g.hidden = Boolean(q) && !g.querySelector(".rd:not([hidden])");
  }
  hits.textContent = q ? `${shown} of ${all.length} readings match` : "";
});
