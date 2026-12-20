// Landing page. The counts are read from the built data rather than written into
// the copy, so they cannot drift away from what the site actually contains.

import { load, esc } from "./shell.js";

const [timeline, lessons, readings, essays, latin, greek, curriculum] = await Promise.all(
  ["timeline.json", "lessons.json", "readings.json", "essays.json",
   "language-latin.json", "language-greek.json", "curriculum.json"].map(load)
);

const dated = timeline.eras.length + timeline.people.length +
              timeline.events.length + timeline.works.length;
const questions = lessons.tracks.reduce(
  (sum, t) => sum + t.lessons.reduce((s, l) => s + l.question_count, 0), 0);
const lessonCount = lessons.tracks.reduce((sum, t) => sum + t.lesson_count, 0);
const lines = readings.passages.reduce((sum, p) => sum + p.lines, 0);
const words = Object.keys(latin.vocab).length + Object.keys(greek.vocab).length;

const CARDS = [
  {
    href: "timeline.html", title: "Timeline",
    blurb: "Eighteen centuries on one zoomable axis — people, events and the books they wrote, " +
           "coloured by how firmly the date is actually known rather than how confident the label sounds.",
    count: `${dated} dated entries · ${-timeline.meta.range[0]} BC – AD ${timeline.meta.range[1]}`,
  },
  {
    href: "learn.html", title: "Learn",
    blurb: "Short lessons with questions that explain every option, right or wrong. " +
           "Progress stays in your browser; there is no account and nothing is sent anywhere.",
    count: `${lessonCount} lessons · ${questions} questions`,
  },
  {
    href: "language.html", title: "Language",
    blurb: "Latin and Greek from the sounds up: grammar with explained answers, the tables, typed " +
           "drills, spaced review, and graded readings that lead into the Read passages.",
    count: `${latin.units.length} Latin and ${greek.units.length} Greek units · ${words} words`,
  },
  {
    href: "reader.html", title: "Read",
    blurb: "Greek and Latin beside a plain modern English rendering, line for line, with the " +
           "commentary in the margin and the English words that descend from each passage.",
    count: `${readings.passages.length} passages · ${lines} lines`,
  },
  {
    href: "curriculum.html", title: "Curriculum",
    blurb: "A whole classical education as a reading plan, Homer to Nietzsche, with Latin and Greek, " +
           "logic, rhetoric and mathematics alongside. Every reading names a free text or an edition to buy.",
    count: `${curriculum.counts.readings} readings · ${curriculum.total_weeks} weeks` +
           (curriculum.counts.electives ? ` · ${curriculum.counts.electives} electives` : ""),
  },
  {
    href: "essays.html", title: "Essays",
    blurb: "Longer arguments that do not fit in a lesson. One markdown source each, rendering " +
           "to this site and to a print PDF.",
    count: `${essays.essays.length} essay${essays.essays.length === 1 ? "" : "s"}`,
  },
];

document.body.insertAdjacentHTML("beforeend", `
  <div class="hero">
    <h2>The classical world, for people who were never taught it</h2>
    <p>Not a canon to revere. An argument you are already having — about how power should be
      distributed, what counts as evidence, and who gets to speak — with two and a half thousand
      years of worked examples and the outcomes attached.</p>
    <p>Everything here is built from public-domain texts and openly licensed scholarship, and
      every date carries how firmly it is actually known.</p>
  </div>
  <div class="cards">
    ${CARDS.map((c) => `
      <a class="card" href="${c.href}">
        <h3>${esc(c.title)}</h3>
        <p>${esc(c.blurb)}</p>
        <span class="count">${esc(c.count)}</span>
      </a>`).join("")}
  </div>`);
