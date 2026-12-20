// Header, tabs, theme toggle, and the handful of helpers every view needs.
// Imported as a module by each page; the essay pages import it for the header
// alone, which is why shell() derives the active tab from the URL rather than
// taking an argument.

export const TABS = [
  { href: "index.html",    label: "Home" },
  { href: "timeline.html", label: "Timeline" },
  { href: "learn.html",    label: "Learn" },
  { href: "language.html", label: "Language" },
  { href: "reader.html",   label: "Read" },
  { href: "curriculum.html", label: "Curriculum" },
  { href: "essays.html",   label: "Essays" },
];

const THEME_KEY = "paideia.theme";

export function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// Curly quotes and em dashes, so lesson and reader prose matches the essays --
// build_essays.py gets these from the `smarty` markdown extension, and text that
// goes straight from YAML to the DOM would otherwise show raw -- and "..".
export function smarten(s) {
  return String(s ?? "")
    .replace(/(\S)\s+--(?=\s|$)/g, "$1\u2009\u2014")   // spaced -- becomes an em dash
    .replace(/"([^"]*)"/g, "\u201c$1\u201d")
    .replace(/(\w)'(\w)/g, "$1\u2019$2")
    .replace(/(s)'(?=\s|$)/g, "$1\u2019");             // Atreus' son
}

// Minimal inline markdown: **bold**, *italic*, `code`. Enough for lesson text.
export function md(s) {
  return esc(smarten(s))
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>")
    .replace(/`([^`]+)`/g, "<code>$1</code>");
}

// Block-level markdown for the lesson reading pane: paragraphs and "- " lists.
export function mdBlock(text) {
  const out = [];
  for (const raw of String(text).split(/\n\n+/)) {
    const block = raw.trim();
    if (!block) continue;
    if (/^-\s/m.test(block) && block.split("\n").every((l) => /^\s*(-\s|\s)/.test(l))) {
      // A bullet list: items may wrap onto continuation lines.
      const items = block.split(/\n(?=\s*-\s)/).map((i) => md(i.replace(/^\s*-\s/, "").replace(/\s*\n\s*/g, " ")));
      out.push(`<ul>${items.map((i) => `<li>${i}</li>`).join("")}</ul>`);
      continue;
    }
    if (/^#{2,3}\s/.test(block)) {
      const level = block.startsWith("###") ? 3 : 2;
      out.push(`<h${level}>${md(block.replace(/^#+\s/, ""))}</h${level}>`);
      continue;
    }
    out.push(`<p>${md(block.replace(/\s*\n\s*/g, " "))}</p>`);
  }
  return out.join("\n");
}

// -750 -> "750 BC"; 180 -> "AD 180". There is no year 0, and the build refuses
// to emit one, so this never has to decide what to do with it.
export function year(n) {
  if (n === null || n === undefined) return "";
  return n < 0 ? `${-n} BC` : `AD ${n}`;
}

export function span(a, b) {
  if (b === null || b === undefined || b === a) return year(a);
  // Don't repeat the era when both ends share it.
  if (a < 0 && b < 0) return `${-a}–${-b} BC`;
  if (a > 0 && b > 0) return `AD ${a}–${b}`;
  return `${year(a)} – ${year(b)}`;
}

export async function load(name) {
  const response = await fetch(`data/${name}`);
  if (!response.ok) {
    document.body.insertAdjacentHTML(
      "beforeend",
      `<p class="empty">Could not load <code>data/${esc(name)}</code> (${response.status}).<br>
       Run <code>make data</code>, then reload.</p>`
    );
    throw new Error(`${name}: ${response.status}`);
  }
  return response.json();
}

function applyTheme(theme) {
  if (theme) document.documentElement.dataset.theme = theme;
  else delete document.documentElement.dataset.theme;
}

export function shell() {
  // Essay pages live one directory down; everything else is at the web root.
  const nested = /\/essays\//.test(location.pathname);
  const base = nested ? "../" : "";
  const here = location.pathname.split("/").pop() || "index.html";
  const active = nested ? "essays.html" : here;

  const tabs = TABS.map((t) => {
    const current = t.href === active ? ' aria-current="page"' : "";
    return `<a href="${base}${t.href}"${current}>${t.label}</a>`;
  }).join("");

  document.body.insertAdjacentHTML("afterbegin", `
    <header class="bar">
      <h1><a href="${base}index.html">Paideia</a><small>the classical world</small></h1>
      <nav class="tabs">${tabs}<button class="theme" type="button" title="Light or dark">◐</button></nav>
    </header>`);

  // Storage can be blocked outright (private windows, site data disabled), in which
  // case even reading it throws; the theme then just isn't remembered.
  try { applyTheme(localStorage.getItem(THEME_KEY)); } catch { /* storage blocked */ }
  document.querySelector("button.theme").addEventListener("click", () => {
    const dark = getComputedStyle(document.body).backgroundColor.match(/\d+/g)[0] < 100;
    const next = dark ? "light" : "dark";
    try { localStorage.setItem(THEME_KEY, next); } catch { /* storage blocked */ }
    applyTheme(next);
  });
}

// ------------------------------------------------------------------ tooltip
let tip;
export function showTip(html, event) {
  if (!tip) {
    tip = document.createElement("div");
    tip.className = "tip";
    document.body.appendChild(tip);
  }
  tip.innerHTML = html;
  tip.style.display = "block";
  moveTip(event);
}
export function moveTip(event) {
  if (!tip) return;
  const pad = 14;
  const box = tip.getBoundingClientRect();
  let x = event.clientX + pad;
  let y = event.clientY + pad;
  if (x + box.width > innerWidth - 8) x = event.clientX - box.width - pad;
  if (y + box.height > innerHeight - 8) y = event.clientY - box.height - pad;
  tip.style.left = `${Math.max(8, x)}px`;
  tip.style.top = `${Math.max(8, y)}px`;
}
export function hideTip() {
  if (tip) tip.style.display = "none";
}

shell();
