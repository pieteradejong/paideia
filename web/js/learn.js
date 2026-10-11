// The course. A lesson is a reading followed by questions; answering reveals an
// explanation for the option you picked, whether or not it was right, because
// being told only that you were wrong teaches nothing.
//
// Progress is kept in localStorage under one key and never leaves the browser.
// There is no account and no telemetry, which also means clearing site data
// clears your progress -- the UI says so rather than pretending otherwise.

import { load, esc, md, mdBlock } from "./shell.js";

const data = await load("lessons.json");
const KEY = data.meta.storage_key;

function readProgress() {
  try { return JSON.parse(localStorage.getItem(KEY)) ?? {}; } catch { return {}; }
}
function writeProgress(progress) {
  try { localStorage.setItem(KEY, JSON.stringify(progress)); } catch { /* private mode */ }
}

let progress = readProgress();
const lessonsById = new Map();
for (const track of data.tracks)
  for (const lesson of track.lessons) lessonsById.set(`${track.id}/${lesson.id}`, { track, lesson });

const first = [...lessonsById.keys()][0];
let current = location.hash.slice(1) || first;
if (!lessonsById.has(current)) current = first;

document.body.insertAdjacentHTML("beforeend", `
  <main class="app">
    <aside class="rail" id="rail"></aside>
    <section class="stage" id="stage"></section>
  </main>`);

document.head.insertAdjacentHTML("beforeend", `<style>
  .tracktitle { font: 600 14px/1.3 var(--serif); color: var(--ink); margin: 0 0 4px; }
  .trackblurb { font-size: 12px; color: var(--faint); line-height: 1.45; margin: 0 0 10px; }
  .lessonlink { display: flex; gap: 8px; align-items: baseline; padding: 6px 8px;
    border-radius: 5px; color: var(--muted); font-size: 13px; }
  .lessonlink:hover { background: var(--panel-2); color: var(--ink); text-decoration: none; }
  .lessonlink[aria-current="true"] { background: var(--accent); color: var(--paper); }
  .lessonlink .tickbox { flex: 0 0 14px; width: 14px; height: 14px; border-radius: 3px;
    border: 1px solid var(--line); font: 10px/13px var(--sans); text-align: center; }
  .lessonlink.done .tickbox { background: var(--attested); border-color: var(--attested); color: #fff; }
  .lesson { max-width: 40rem; margin: 0 auto; padding: 42px 22px 110px; }
  .lesson h2 { font: 600 27px/1.2 var(--serif); margin: 0 0 6px; }
  .lesson .meta { font: 500 11px/1 var(--sans); letter-spacing: .1em; text-transform: uppercase;
    color: var(--faint); margin: 0 0 28px; }
  .reading p, .reading li { font: 16px/1.7 var(--serif); }
  .reading ul { padding-left: 20px; }
  .reading li { margin: 8px 0; }
  .quiz { margin-top: 50px; padding-top: 26px; border-top: 2px solid var(--line); }
  .quiz > h3 { font: 600 12px/1 var(--sans); letter-spacing: .12em; text-transform: uppercase;
    color: var(--faint); margin: 0 0 22px; }
  .q { margin: 0 0 34px; }
  .q .prompt { font: 600 16px/1.5 var(--serif); margin: 0 0 12px; }
  .opt { display: block; width: 100%; text-align: left; margin: 6px 0; padding: 10px 13px;
    border: 1px solid var(--line); border-radius: 6px; background: var(--panel);
    color: var(--ink); font: 14px/1.5 var(--sans); cursor: pointer; }
  .opt:hover:not(:disabled) { border-color: var(--accent-soft); }
  .opt:disabled { cursor: default; }
  .opt.chosen.right { border-color: var(--attested); box-shadow: inset 3px 0 0 var(--attested); }
  .opt.chosen.wrong { border-color: var(--disputed); box-shadow: inset 3px 0 0 var(--disputed); }
  .opt.reveal.right { border-color: var(--attested); }
  .opt .why { display: block; margin-top: 7px; font-size: 13px; color: var(--muted);
    line-height: 1.5; border-top: 1px dashed var(--line); padding-top: 7px; }
  .score { margin-top: 30px; padding: 16px 18px; border-radius: 7px; background: var(--panel);
    border: 1px solid var(--line); font-size: 14px; }
  .score strong { font: 600 15px var(--serif); }
  .nextlesson { display: inline-block; margin-top: 12px; }
  .privacy { margin-top: 26px; font-size: 12px; color: var(--faint); line-height: 1.5; }
</style>`);

const railEl = document.getElementById("rail");
const stageEl = document.getElementById("stage");

function lessonDone(key) {
  const record = progress[key];
  if (!record) return false;
  const { lesson } = lessonsById.get(key);
  return Object.keys(record).length === lesson.questions.length;
}

function drawRail() {
  railEl.innerHTML = data.tracks.map((track) => `
    <h3>${esc(track.title)}</h3>
    <p class="trackblurb">${esc(track.blurb.trim())}</p>
    ${track.lessons.map((lesson) => {
      const key = `${track.id}/${lesson.id}`;
      const done = lessonDone(key);
      return `<a class="lessonlink ${done ? "done" : ""}" href="#${key}"
                 aria-current="${key === current}">
                <span class="tickbox">${done ? "✓" : ""}</span>
                <span>${esc(lesson.title)}<br>
                  <span style="opacity:.7; font-size:11px">${lesson.minutes} min · ${lesson.question_count} questions</span>
                </span></a>`;
    }).join("")}`).join("");
}

function drawLesson() {
  const { track, lesson } = lessonsById.get(current);
  const record = progress[current] ?? {};

  const questions = lesson.questions.map((question, qi) => {
    const answered = record[question.id];
    const options = question.options.map((option, oi) => {
      const chosen = answered !== undefined && answered === oi;
      const reveal = answered !== undefined;
      const cls = [
        "opt",
        chosen ? "chosen" : "",
        reveal ? "reveal" : "",
        reveal && option.correct ? "right" : "",
        chosen && !option.correct ? "wrong" : "",
      ].join(" ");
      const why = reveal && (chosen || option.correct)
        ? `<span class="why">${chosen && option.correct ? "Correct. " : chosen ? "Not this one. " : "The answer: "}${md(option.why)}</span>`
        : "";
      return `<button class="${cls}" data-q="${qi}" data-o="${oi}" ${reveal ? "disabled" : ""}>
                ${md(option.text)}${why}</button>`;
    }).join("");
    return `<div class="q"><p class="prompt">${qi + 1}. ${md(question.prompt)}</p>${options}</div>`;
  }).join("");

  const answered = Object.keys(record).length;
  const right = lesson.questions.filter((q, qi) => {
    void qi;
    const a = record[q.id];
    return a !== undefined && q.options[a].correct;
  }).length;

  const keys = [...lessonsById.keys()];
  const next = keys[keys.indexOf(current) + 1];
  const scoreBlock = answered === lesson.questions.length
    ? `<div class="score"><strong>${right} of ${lesson.questions.length}.</strong>
         ${right === lesson.questions.length
           ? "Everything. Read the explanations on the ones you found obvious anyway — several of them are where the interesting disagreement is."
           : "The explanations under each option say why. Worth reading the ones you got right too."}
         ${next ? `<br><a class="nextlesson" href="#${next}">Next: ${esc(lessonsById.get(next).lesson.title)} →</a>` : ""}
       </div>`
    : "";

  stageEl.innerHTML = `
    <article class="lesson">
      <p class="meta">${esc(track.title)} · ${lesson.minutes} min read</p>
      <h2>${esc(lesson.title)}</h2>
      <div class="reading">${mdBlock(lesson.reading)}</div>
      <div class="quiz">
        <h3>Check yourself — ${lesson.question_count} questions</h3>
        ${questions}
        ${scoreBlock}
      </div>
      <p class="privacy">Your answers are stored in this browser only. No account, no server,
        no telemetry — which also means clearing site data clears your progress.</p>
    </article>`;
  stageEl.scrollTop = 0;
}

stageEl.addEventListener("click", (event) => {
  const button = event.target.closest("button.opt");
  if (!button || button.disabled) return;
  const { lesson } = lessonsById.get(current);
  const question = lesson.questions[+button.dataset.q];
  progress[current] = { ...(progress[current] ?? {}), [question.id]: +button.dataset.o };
  writeProgress(progress);
  drawLesson();
  drawRail();
});

addEventListener("hashchange", () => {
  const key = location.hash.slice(1);
  if (!lessonsById.has(key)) return;
  current = key;
  progress = readProgress();
  drawRail();
  drawLesson();
});

drawRail();
drawLesson();
