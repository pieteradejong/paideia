// A zoomable chronology of the classical world.
//
// Two encodings, deliberately separate: horizontal position is time, and colour
// is how firmly the date is actually known. Most popular timelines hide that
// second variable, which is how "753 BC" and "AD 79" end up looking equally
// solid when one is a Roman antiquarian's back-calculation and the other is
// fixed by a letter from an eyewitness.

import { load, esc, span, showTip, moveTip, hideTip } from "./shell.js";

const CERTAINTY = {
  attested: "Fixed by documents, inscriptions or astronomy",
  conventional: "The date scholarship agrees to use, on indirect evidence",
  traditional: "A date antiquity handed down, probably constructed",
  disputed: "Specialists actively disagree",
};

const GROUPS = [
  { id: "eras", label: "Eras", kind: "era" },
  { id: "politics", label: "Politics & rule", lanes: ["politics"] },
  { id: "war", label: "War", lanes: ["war"] },
  { id: "society", label: "Society & religion", lanes: ["society"] },
  { id: "philosophy", label: "Philosophy", lanes: ["philosophy"] },
  { id: "literature", label: "Literature", lanes: ["literature"] },
  { id: "history", label: "History & biography", lanes: ["history"] },
  { id: "science", label: "Science & medicine", lanes: ["science"] },
  { id: "works", label: "Works written", kind: "work" },
];

const data = await load("timeline.json");
const [RANGE_LO, RANGE_HI] = data.meta.range;

// One flat list of drawable items so every group is packed the same way.
const items = [];
for (const era of data.eras)
  items.push({ group: "eras", kind: "era", label: era.label, a: era.start, b: era.end,
               certainty: era.certainty, note: era.note });
for (const person of data.people)
  items.push({ group: person.lane, kind: "person", label: person.name, a: person.start, b: person.end,
               certainty: person.certainty, note: person.note });
for (const event of data.events)
  items.push({ group: event.lane, kind: "event", label: event.label, a: event.start,
               b: event.end ?? null, certainty: event.certainty, note: event.note });
for (const work of data.works)
  items.push({ group: "works", kind: "work", label: work.title, a: work.composed[0], b: work.composed[1],
               certainty: work.certainty, note: work.note, by: work.author_name });

const state = {
  lo: RANGE_LO,
  hi: RANGE_HI,
  groups: new Set(GROUPS.map((g) => g.id)),
  certainty: new Set(Object.keys(CERTAINTY)),
  query: "",
};

// -------------------------------------------------------------------- chrome
document.body.insertAdjacentHTML("beforeend", `
  <main class="app">
    <aside class="rail">
      <div class="control">
        <label for="q">Find</label>
        <input type="search" id="q" placeholder="Cicero, Rubicon, Aeneid…">
      </div>
      <h3>Bands</h3>
      <div id="groups"></div>
      <h3>How firm is the date</h3>
      <div id="certainty"></div>
      <h3>Zoom</h3>
      <div id="presets" class="presets"></div>
      <p class="railnote">Scroll to zoom, drag to pan. Colour is certainty, not category.</p>
    </aside>
    <section class="stage" id="stage">
      <div class="axis" id="axis"></div>
      <div class="bands" id="bands"></div>
    </section>
  </main>`);

document.head.insertAdjacentHTML("beforeend", `<style>
  .presets { display: flex; flex-wrap: wrap; gap: 5px; }
  .presets button { border: 1px solid var(--line); background: var(--paper); color: var(--muted);
    border-radius: 4px; padding: 4px 8px; font: inherit; font-size: 12px; cursor: pointer; }
  .presets button:hover { color: var(--ink); border-color: var(--accent-soft); }
  .railnote { color: var(--faint); font-size: 12px; line-height: 1.5; margin-top: 22px; }
  #stage { cursor: grab; user-select: none; }
  #stage.dragging { cursor: grabbing; }
  .axis { position: sticky; top: 0; z-index: 5; height: 30px; background: var(--paper);
    border-bottom: 1px solid var(--line); }
  .axis .tick { position: absolute; top: 0; height: 30px; border-left: 1px solid var(--line);
    padding-left: 5px; font: 11px var(--mono); color: var(--faint); line-height: 30px;
    white-space: nowrap; }
  .band { border-bottom: 1px solid var(--line); padding: 8px 0 10px; position: relative; }
  .band > .name { position: sticky; left: 0; display: inline-block; z-index: 4;
    font: 500 10px/1 var(--sans); letter-spacing: .12em; text-transform: uppercase;
    color: var(--faint); background: var(--paper); padding: 0 8px 6px; }
  .rows { position: relative; }
  .item { position: absolute; height: 17px; border-radius: 3px; font: 11px/17px var(--sans);
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; padding: 0 6px; color: #fff;
    cursor: default;
    border-left: 3px solid rgba(0,0,0,.28); }
  .item.point { padding-left: 4px; }
  .item.era { height: 21px; line-height: 21px; font-weight: 600; opacity: .92; }
  .item.dim { opacity: .16; }
  .item .marker { display: inline-block; width: 5px; height: 5px; border-radius: 50%;
    background: #fff; margin-right: 5px; vertical-align: middle; }
  .item.hit { outline: 2px solid var(--ink); outline-offset: 1px; }
</style>`);

const stage = document.getElementById("stage");
const axisEl = document.getElementById("axis");
const bandsEl = document.getElementById("bands");

// Filters
document.getElementById("groups").innerHTML = GROUPS.map((g) => `
  <label class="toggle"><input type="checkbox" data-group="${g.id}" checked> ${esc(g.label)}</label>`).join("");
document.getElementById("certainty").innerHTML = Object.entries(CERTAINTY).map(([k, why]) => `
  <label class="toggle" title="${esc(why)}">
    <input type="checkbox" data-certainty="${k}" checked>
    <span class="swatch" style="background: var(--${k})"></span>${k}</label>`).join("");
document.getElementById("presets").innerHTML = [
  ["All", RANGE_LO, RANGE_HI],
  ["Archaic", -800, -480],
  ["Classical", -500, -320],
  ["Hellenistic", -330, -30],
  ["Republic", -510, -25],
  ["Empire", -30, 300],
  ["Late antiquity", 250, 600],
].map(([label, lo, hi]) => `<button data-lo="${lo}" data-hi="${hi}">${label}</button>`).join("");

// --------------------------------------------------------------------- draw
function tickStep(visibleYears, width) {
  // Aim for a tick roughly every 110px, snapped to a readable interval.
  const target = (visibleYears / width) * 110;
  return [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000].find((s) => s >= target) ?? 1000;
}

function labelFor(y) {
  return y < 0 ? `${-y} BC` : y === 0 ? "" : `AD ${y}`;
}

// Labels are drawn to the right of the point they date, so the last few
// centuries need somewhere to put them. Years map into the stage minus this
// gutter rather than the whole stage.
const GUTTER = 165;

function draw() {
  const width = stage.clientWidth;
  const plot = Math.max(240, width - GUTTER);
  const visible = state.hi - state.lo;
  const x = (y) => ((y - state.lo) / visible) * plot;

  // axis
  const step = tickStep(visible, plot);
  const first = Math.ceil(state.lo / step) * step;
  let ticks = "";
  for (let y = first; y <= state.hi; y += step) {
    // There is no year 0. Skipping it silently leaves a hole twice the normal
    // tick spacing right where the era changes, so label AD 1 instead.
    const at = y === 0 ? 1 : y;
    if (at > state.hi) continue;
    ticks += `<div class="tick" style="left:${x(at)}px">${labelFor(at)}</div>`;
  }
  axisEl.innerHTML = ticks;

  const q = state.query.trim().toLowerCase();
  let html = "";

  for (const group of GROUPS) {
    if (!state.groups.has(group.id)) continue;

    const mine = items.filter((it) => {
      if (group.kind === "era") return it.kind === "era";
      if (group.kind === "work") return it.kind === "work";
      return it.kind !== "era" && it.kind !== "work" && group.lanes.includes(it.group);
    }).filter((it) => state.certainty.has(it.certainty))
      .filter((it) => (it.b ?? it.a) >= state.lo && it.a <= state.hi)
      .sort((p, r) => p.a - r.a);

    if (!mine.length) continue;

    // Greedy row packing on pixel extents, so labels never collide.
    const rows = [];
    const placed = [];
    for (const it of mine) {
      const left = x(it.a);
      // Approximate the rendered label so packing leaves room for it. Point
      // events also carry a marker dot, which the character count misses.
      const measured = it.label.length * 6.2 + 24 + ((it.b ?? it.a) === it.a ? 13 : 0);
      const right = Math.max(x(it.b ?? it.a), left + measured);
      let row = rows.findIndex((end) => end + 6 < left);
      if (row === -1) { row = rows.length; rows.push(right); } else { rows[row] = right; }
      placed.push({ it, left, right, row });
    }

    const bars = placed.map(({ it, left, right, row }) => {
      const point = (it.b ?? it.a) === it.a;
      const hit = q && it.label.toLowerCase().includes(q);
      const dim = q && !hit;
      // Never let a bar run past the stage; the tooltip carries the full label.
      const w = Math.min(Math.max(right - left, 14), Math.max(14, width - left - 6));
      return `<div class="item ${it.kind === "era" ? "era" : ""} ${point ? "point" : ""} ${dim ? "dim" : ""} ${hit ? "hit" : ""}"
        style="left:${left}px; width:${w}px; top:${row * 20}px; background: var(--${it.certainty})"
        data-i="${items.indexOf(it)}">${point ? '<span class="marker"></span>' : ""}${esc(it.label)}</div>`;
    }).join("");

    html += `<div class="band"><span class="name">${esc(group.label)}</span>
      <div class="rows" style="height:${rows.length * 20 + 2}px; width:${width}px">${bars}</div></div>`;
  }

  bandsEl.innerHTML = html || `<p class="empty">Nothing in view. Widen the filters or zoom out.</p>`;
}

// ------------------------------------------------------------------ events
bandsEl.addEventListener("mouseover", (event) => {
  const el = event.target.closest(".item");
  if (!el) return;
  const it = items[+el.dataset.i];
  showTip(`<strong>${esc(it.label)}</strong>
    <div class="when">${esc(span(it.a, it.b))} · ${esc(it.certainty)}${it.by ? ` · ${esc(it.by)}` : ""}</div>
    <p>${esc(it.note ?? "")}</p>`, event);
});
bandsEl.addEventListener("mousemove", moveTip);
bandsEl.addEventListener("mouseout", (event) => {
  if (event.target.closest(".item")) hideTip();
});

stage.addEventListener("wheel", (event) => {
  event.preventDefault();
  const rect = stage.getBoundingClientRect();
  const plot = Math.max(240, rect.width - GUTTER);
  const at = state.lo + ((event.clientX - rect.left) / plot) * (state.hi - state.lo);
  const factor = Math.exp(event.deltaY * 0.0015);
  let lo = at - (at - state.lo) * factor;
  let hi = at + (state.hi - at) * factor;
  if (hi - lo < 25) return;                       // floor: 25 years across the stage
  lo = Math.max(RANGE_LO, lo);
  hi = Math.min(RANGE_HI, hi);
  if (hi - lo < 25) return;
  state.lo = lo; state.hi = hi;
  draw();
}, { passive: false });

let drag = null;
stage.addEventListener("mousedown", (event) => {
  if (event.target.closest(".item")) return;
  drag = { x: event.clientX, lo: state.lo, hi: state.hi };
  stage.classList.add("dragging");
});
addEventListener("mousemove", (event) => {
  if (!drag) return;
  const plot = Math.max(240, stage.clientWidth - GUTTER);
  const years = ((drag.x - event.clientX) / plot) * (drag.hi - drag.lo);
  let lo = drag.lo + years;
  let hi = drag.hi + years;
  if (lo < RANGE_LO) { hi += RANGE_LO - lo; lo = RANGE_LO; }
  if (hi > RANGE_HI) { lo -= hi - RANGE_HI; hi = RANGE_HI; }
  state.lo = lo; state.hi = hi;
  draw();
});
addEventListener("mouseup", () => { drag = null; stage.classList.remove("dragging"); });

document.getElementById("q").addEventListener("input", (event) => {
  state.query = event.target.value;
  draw();
});
document.getElementById("groups").addEventListener("change", (event) => {
  const id = event.target.dataset.group;
  event.target.checked ? state.groups.add(id) : state.groups.delete(id);
  draw();
});
document.getElementById("certainty").addEventListener("change", (event) => {
  const id = event.target.dataset.certainty;
  event.target.checked ? state.certainty.add(id) : state.certainty.delete(id);
  draw();
});
document.getElementById("presets").addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  state.lo = +button.dataset.lo;
  state.hi = +button.dataset.hi;
  draw();
});
addEventListener("resize", draw);

draw();
