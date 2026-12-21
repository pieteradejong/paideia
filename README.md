# Paideia

The classical world, for a modern audience — as one static site with five ways in.

*Paideia* (παιδεία) is the Greek word for the formation of a person through
education: not job training, and not a reading list either. It is what the thing
in this repository is trying to be.

## What's here

| Tab | What it is | State |
|---|---|---|
| **Timeline** (`timeline.html`) | 1250 BC to AD 600 on one zoomable axis — eras, people, events and the books they wrote, in nine bands. Colour encodes *how firmly the date is actually known*, not category, because "753 BC" and "AD 79" should not look equally solid when one is a Roman antiquarian's back-calculation and the other is fixed by a letter from an eyewitness. | 127 dated entries |
| **Learn** (`learn.html`) | Lesson tracks: a short reading, then questions where **every option explains itself**, right or wrong. Progress is kept in `localStorage` — no account, no server, no telemetry. | 2 tracks, 5 lessons, 25 questions |
| **Language** (`language.html`) | Latin and Greek from the sounds up, in parallel: pronunciation under two (Latin) or three (Greek) systems in IPA, grammar readings with explained questions, paradigm tables, typed drills generated from those tables, spaced review in Leitner boxes, and graded readings that use only words already taught. An adult / young-learner switch changes the pace and shows chants. Progress in `localStorage`, as in Learn. Course guide: [`docs/language-course.md`](docs/language-course.md). | 2 Latin + 2 Greek units, 42 words, 5 paradigms, 62 drills |
| **Read** (`reader.html`) | Greek and Latin beside a plain modern English rendering, line for line, with the commentary moved from the foot of the page into the margin, plus the English words that descend from each passage. | 7 passages, 41 lines |
| **Essays** (`essays.html`) | Longer arguments. One markdown source each, rendering to this site and to a print PDF. | 1 essay |

Beside the site, a **curriculum**: [`docs/curriculum.md`](docs/curriculum.md), a staged reading plan for a whole classical education. It runs from Homer to Nietzsche, with Latin and Greek, logic, rhetoric and the quadrivium alongside, at an adult pace and a young-learner pace. Every reading names a free public-domain text, an edition to buy (ISBNs verified), or both, and `make texts` downloads the free ones. It is generated from `data/curated/curriculum.yaml`, and the build refuses a broken link format, a bad ISBN, a reading with no materials or a schedule that does not add up.

Everything is static: Python builds JSON out of hand-curated YAML, the browser
draws it. No server, no database, no front-end build step, no framework.

## Quick start

```zsh
make init     # .venv + dependencies
make data     # build web/data/ and web/essays/ from data/curated/ and essays/
make serve    # http://localhost:8000/
make test     # 41 contract tests
make texts    # download the curriculum's free texts into data/raw/texts/ (network)
```

`make help` lists every target.

The views fetch JSON, so opening `web/index.html` over `file://` will not work —
use `make serve`.

## How it is put together

```
data/curated/     hand-authored YAML: the chronology, the lessons, the passages
essays/           markdown, one file per essay, YAML front matter
scripts/          Python: validate the curated files and emit JSON into web/data/
web/              the site. web/data/ and web/essays/ are generated and gitignored
tests/            contract tests: what the views assume vs. what the build emits
```

The one architectural rule: **the build refuses to emit invalid content**. Not a
warning, a non-zero exit. `build_timeline.py` rejects a year 0, a span that ends
before it starts, a work whose author is not a person in the file, a duplicate
id, or a date outside the declared range. `build_readings.py` rejects a passage
whose original and English do not align line for line, or a marginal note
pointing at a line that does not exist. `build_lessons.py` rejects a question
with anything other than exactly one correct answer, and — the pedagogical one —
**any option that does not explain itself**, because a quiz that tells you only
that you were wrong costs attention and returns nothing.

Vercel builds and serves the site (`scripts/vercel-build.sh`) at
<https://paideia-padj.vercel.app>, and holds production until CI's `tests` job is green,
so a bad commit fails the deploy rather than publishing. `tests/test_build.py` includes three tests that feed deliberately
broken YAML to the validators and assert they bite.

## Editorial position

Stated once, so it does not have to be re-argued in every lesson:

- **Not a canon to revere.** These were societies built on mass slavery that
  excluded most of their own populations from public life. That is not a
  footnote to be handled delicately; it is load-bearing context for the
  political material especially.
- **Not dismissal either.** The arguments were good enough that we are still
  having them, often without knowing whose position we are restating.
- **Uncertainty is shown, not smoothed.** Every date carries one of four
  certainty levels and the timeline colours by it. Most popular history hides
  this variable.
- **What survives is a biased sample.** Roughly 6% of Sophocles' plays, one
  complete poem of Sappho's, 35 of Livy's 142 books. The gaps track what later
  copyists found worth recopying, so absence from the canon is weak evidence
  about merit. The transmission lesson is in the course for this reason.

## On the translations

The English in `data/curated/readings.yaml` is a deliberately plain rendering
made for this project (CC BY 4.0), line-for-line with the original where the
syntax allows. It is not a quotation of a published translation. It aims at what
the Greek or Latin says rather than at being poetry — the Victorian public-domain
translations are often further from the sense than they look, and a modern reader
meeting Catullus for the first time should not have to decode "thy" as well.

Each passage names the standard public-domain translation to read next, and
carries its canonical CTS URN so the text can be checked against Perseus/Scaife.

The ancient texts themselves are public domain everywhere. They are currently
**hand-entered from standard editions**, which is the one thing here not
mechanically verified — `scripts/fetch_sources.py` is the beginning of a path to
diffing them against Perseus, and that check is not yet written. Treat the
originals as trustworthy but not yet machine-checked.

## Sources

`make sources` lists these with their URLs. `make fetch` downloads them into
`data/raw/`, which is gitignored. **Nothing in `web/` depends on them yet** — the
site builds from `data/curated/` alone, so a fresh clone works offline.

| Source | License | For |
|---|---|---|
| [Pleiades](https://pleiades.stoa.org) | CC BY 4.0 | ~40,000 ancient places with coordinates — for the map view, when it exists |
| [Perseus canonical-greekLit](https://github.com/PerseusDL/canonical-greekLit) | CC BY-SA 4.0 | Canonical Greek text, for verifying `readings.yaml` |
| [Perseus canonical-latinLit](https://github.com/PerseusDL/canonical-latinLit) | CC BY-SA 4.0 | Canonical Latin text, same |

## Licensing

Split, because the repository holds both code and editorial content:

- **Code** — `scripts/`, `web/css/`, `web/js/`, the Makefile and CI: MIT (`LICENSE`).
- **Editorial content** — `data/curated/` and `essays/`: CC BY 4.0 (`LICENSE-CONTENT`).
- **Ancient texts**: public domain everywhere.
- **Third-party datasets** in `data/raw/`: their own licenses, listed above.

## Not built yet

Honest list, so nobody has to go looking:

- **The map.** Pleiades is wired into `fetch_sources.py` but no atlas view exists.
  This is the biggest missing piece — the classical world is a geography argument
  as much as a chronology, and right now the site only has the axis.
- **Verifying the passages against Perseus.** See "On the translations" above.
- **The `order` question type.** `build_lessons.py` accepts it; `learn.js` only
  renders `choice`. Nothing in the curated data uses it yet.
- **Language units past unit 1.** The engine and both unit 0–1 pairs are in; units 2–6 for each
  language are planned in `docs/language-course.md`. No audio: see `docs/DECISIONS.md` #4.
- **The language reference sets.** The full Greek alphabet table and the top 100 Latin words
  with forms, usage and examples: `docs/language-course.md` § Reference goals.
- **More content, mostly.** Five lessons and one essay is a skeleton with proof
  that the joints work, not a course.
