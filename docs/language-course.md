# The language course

The Language tab teaches Classical Latin and Attic Greek in parallel, from the sounds up,
toward the passages in the Read tab. This file is the course plan and the guide to adding
to it. The validators are listed in [`../CLAUDE.md`](../CLAUDE.md) § The rule that matters;
why the course is built this way is in [`DECISIONS.md`](DECISIONS.md) #3–#5.

## Who it is for

Adults working alone and children working with a parent, on one sequence. The learner
switch in the sidebar changes the pace, not the content:

| | Adult | Young learner |
|---|---|---|
| Grammar reading | `reading` | `reading_young` where the unit has one |
| Paradigm chants | folded away | shown under every table |
| New review cards a day | 15 | 5 |
| Grade label | hidden | the forparents grade (`grade`) |

The grades follow `forparents/curriculum/scope-and-sequence.md`: Latin begins in grade 3,
Greek in grade 7.

## How a unit is built

```mermaid
flowchart LR
  P[phonology.yaml] --> B[build_language.py]
  V[vocab.yaml] --> B
  T[paradigms.yaml] --> B
  U[units.yaml] --> B
  B --> J[language-latin.json / language-greek.json]
  B -. generates .-> D[form drills, from each table cell]
  B -. generates .-> S[stress / accent questions, from each word]
  J --> L[web/js/language.js]
```

A unit has up to six panes, shown only when there is something to show:

| Pane | Comes from |
|---|---|
| Sounds | `phonology.yaml` (units with `sounds: true`) |
| Grammar | the unit's `reading` and `questions` |
| Words | `vocab.yaml` entries with this `unit`, plus the generated stress or accent questions |
| Tables | the `paradigms` the unit introduces |
| Drill | one typed drill per paradigm cell, generated |
| Read | the unit's `graded_reading` |

Review draws on every unit the learner has opened: each word in both directions and every
paradigm cell, in five Leitner boxes (due again after 0, 1, 3, 7 and 21 days).

## The sequence

Units 0 and 1 of each language are written. The rest is the plan; each pair (Latin uN and
Greek uN) is written and passes `./test.sh` before the next pair begins.

| Unit | Latin | Greek |
|---|---|---|
| 0 | Sounds and stress | The alphabet, breathings and accents |
| 1 | First declension; *sum* | The article; first declension (-η, -α) |
| 2 | Present tense, 1st and 2nd conjugations | Present tense of λύω |
| 3 | Second declension | Second declension |
| 4 | Adjectives in -us, -a, -um | εἰμί; adjectives |
| 5 | Imperfect and future | The imperfect; the middle voice introduced |
| 6 | Third declension | Third declension begun |

The Latin graded readings climb toward Caesar, *De bello Gallico* 1.1 (`caesar-bg-1-1`); the
Greek toward the opening of the Iliad (`iliad-1-1`), with a note that Homer's Greek is
older and differs from Attic. About 25 new words per unit.

## Reference goals

Two reference sets sit beside the units. Each counts as done only when the build refuses an
incomplete version of it. Open work: `../TODO.md`.

**The whole Greek alphabet.** Every one of the 24 letters, each with:

- separate `lower` and `upper` fields (final ς listed with σ);
- the letter name (`ἄλφα`) and an English respelling of it with the stress in capitals
  (`name_en: AL-fah`);
- IPA and a plain English comparison under all three systems, as `phonology.yaml` has now.

They are shown as one reference table in the Sounds pane. Done when `build_language.py`
refuses an alphabet with a letter missing, or with any of those fields missing.

**The top 100 classical Latin words.** Taken from a frequency list that is named and has
been license-checked (candidate: the Dickinson College Commentaries *Latin Core Vocabulary*;
the choice goes in `DECISIONS.md`). Each entry has:

- the full dictionary forms, which are already validated by part of speech;
- a short `description` of the meaning and how the word is used;
- at least one item in `examples`, giving the Latin, the English and the source: either an
  attested line with its CTS reference, or marked as the project's own.

A word keeps its teaching `unit`. A word that units 0–6 do not reach gets `unit: reference`,
so it appears in a reference list but never in a graded reading. Done when the build counts
exactly 100 entries with `core: true` and refuses a core entry that has no description or no
example.

## Adding a unit

1. Add the unit to `units.yaml`, with a reading of at least 100 words and its questions.
   Quote every `prompt:`, `text:` and `why:` value.
2. Add its paradigms to `paradigms.yaml`, each row with a `rules` note: that note is what
   the generated drill says when it explains an answer.
3. Add its words to `vocab.yaml` with `unit:` set to the new unit. Latin: every long vowel
   with a macron. Greek: NFC, one accent, or `proclitic: true`.
4. Write the graded reading with words from this unit or earlier; list anything else in
   `glossed`. Add `leads_to` once the reading reaches a passage in `readings.yaml`.
5. `make data`, then `./test.sh`. If the build refuses, it names the file, the entry and
   the reason.

## Content rules

- Grammar prose, graded readings and their English are this project's own, CC BY 4.0,
  like `readings.yaml`. Nothing is copied from a textbook (Wheelock, *Lingua Latina*,
  *Athenaze*, JACT and the rest).
- Paradigm forms and vocabulary are facts, not anyone's expression, but they are still
  checked by hand against Perseus or Wiktionary as they are written.
- Pronunciation is given as IPA and plain English comparisons. There are no recordings in
  the repository (`DECISIONS.md` #4).
