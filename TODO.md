# TODO

Open items for paideia. Tick, never delete. Decisions are in `docs/DECISIONS.md`; the session
record is `docs/worklog.md`.

- [ ] 2026-10-20 — Language units 2–4, Latin and Greek in pairs (`docs/language-course.md` § The sequence).
- [ ] 2026-10-20 — Language units 5–6; Latin readings `leads_to: caesar-bg-1-1`, Greek `leads_to: iliad-1-1`.
- [ ] 2026-10-20 — Decide whether to add pronunciation recordings hosted outside the repo, and under what license (`docs/DECISIONS.md` #4).
- [ ] 2026-10-20 — Click through `language.html` in a real browser; the 2026-10-20 check was headless only (`docs/worklog.md` 2026-10-20).
- [ ] 2026-10-20 — Have a Latin/Greek reader check the u00–u01 content (forms, accents, the reconstructed sounds) against Perseus/Allen.
- [x] 2026-10-20 — Push `main` to origin, after Pieter confirms (2 local commits once this session is committed).
- [ ] 2026-10-21 — Greek alphabet reference: split `letter` into `lower`/`upper`, add `name_en`, validate all 24 letters, render the table (`docs/language-course.md` § Reference goals).
- [ ] 2026-10-21 — Choose the Latin frequency list for the core 100 and check its license; record it in `docs/DECISIONS.md` (`docs/language-course.md` § Reference goals).
- [ ] 2026-10-21 — Latin core 100: add `description`, `examples` and `core` with their validation and `BuildRefuses` tests, then write the 100 entries (`docs/language-course.md` § Reference goals).
- [x] 2026-10-21 — `test.sh` checks no JavaScript: add `node --check web/js/*.js`, then a headless smoke test that each page loads its JSON with no console errors; Python lint (ruff) to follow.
- [ ] 2026-10-21 — Move Markdown to the 3.11 line once it has gone two weeks without a patch release; check the WeasyPrint 70 PDF by eye (`docs/DECISIONS.md` #6).
- [x] 2026-10-11 — Pages deploy blocked while the repo is private: make it public or split the workflow (`docs/DECISIONS.md` #2).
- [ ] 2026-10-27 — Remaining from the JavaScript item above (`js` step done 2026-10-27): a headless smoke test that each page loads its JSON with no console errors, and Python lint (ruff, a new dev dependency).
- [x] 2026-10-27 — Make CI run `./test.sh --ci` instead of the separate Build and Test steps in `.github/workflows/pages.yml`, so CI gets `pins`, `js`, `links` and `reproducible` too (the runner has Node).
- [x] 2026-10-27 — Commit the test.sh steps, CHANGELOG, CLAUDE.md and TODO changes, after Pieter confirms (CHANGELOG.md [Unreleased]).
- [x] 2026-10-27 — Until Pages works, gate the `configure-pages`/deploy steps on `github.event.repository.private == false`, so CI goes red only when the build or tests fail (`docs/worklog.md` 2026-10-27; the 2026-10-11 item is the real fix).
- [x] 2026-11-16 — Confirm the first CI run on Python 3.15 is green after the next push (`docs/DECISIONS.md` #7, Verified NOT YET for the runner).
- [ ] 2026-11-16 — Decide whether the curriculum gets a Curriculum tab in the site (`docs/DECISIONS.md` #8; markdown only for now).
- [ ] 2026-11-16 — Quadrivium music is thin: no public-domain English Boethius *De institutione musica* found on Gutenberg; find a source or a buyable edition with a verified ISBN (`data/curated/curriculum.yaml` strand `quadrivium`).
- [ ] 2026-11-16 — Aristophanes *Four Plays* (Plume, 9780452007178) may be print-on-demand; confirm or name a confirmed alternative (`docs/DECISIONS.md` #9).
- [ ] 2026-11-16 — Have a classicist read `docs/curriculum.md` for selections and hour estimates; the hours are one person's estimates and set every week number (`docs/DECISIONS.md` #8).
- [ ] 2026-11-16 — Re-run `python3 scripts/fetch_texts.py --check-links` once Perseus answers again; 23 Scaife links failed TLS during an outage (URNs verified via GitHub instead; `docs/DECISIONS.md` #10).
- [x] 2026-12-20 — Add the great-books shelf from Pieter's photo: Ptolemy, Archimedes and Newton to the quadrivium strand, the rest (science, philosophy, literature, Asia) as an `electives` section without week numbers. Plan drafted, waiting for Pieter's go-ahead on electives versus core (`data/curated/curriculum.yaml`).
- [x] 2026-12-20 — Text under 12-13 px in the older tabs (header tagline, card counts, rail labels at 11 px) is below `design-guidelines.md` § Size; the Curriculum tab meets it. Raise the shared sizes in `web/css/site.css`.
- [ ] 2026-12-20 — Freud *Introductory Lectures*: no edition to buy, because Open Library and Norton disagree on what ISBN 9780871401182 is; find a confirmed Strachey edition (`docs/DECISIONS.md` #12).
- [ ] 2026-12-20 — Confirm three electives editions the research could not fully check: Hamill's *Narrow Road to the Interior* (Shambhala 9781570627163) still in print; the Wilhelm/Baynes *I Ching* (9780691097503) edition year; Cleary's *Shōbōgenzō* contents (`docs/DECISIONS.md` #12).
- [ ] 2026-12-20 — Run `make texts` and `fetch_texts.py --check-links` for the electives: their links were each fetched once during research, not through the script (`docs/DECISIONS.md` #12).
- [ ] 2026-12-20 — Mobile audit WARN: rail links in Timeline, Learn and Language are 29-39 px tall, under the 44 px tap target; raise `.lessonlink`/rail link padding on touch screens. Also run the iOS Simulator pass once an iPhone simulator is installed (skipped 2026-12-20).
- [ ] 2026-12-20 — `Jinja2==3.1.6` is pinned in `requirements.txt` but nothing imports it (dotaudit `unused-deps`); remove it once Pieter approves (deps-vet rule).
- [x] 2026-12-20 — Going public and the first Vercel deploy wait on `github-security-sweep.sh --check`, which fails on 40 other repos without Dependabot alerts; `--apply --only dep` needs Pieter's OK. Pushes to paideia are held until then: Vercel is connected, so a push deploys production.
- [ ] 2026-12-20 — Push and first Vercel deploy held: `deploy` refuses while the 2026-12-13 security audit lists new FAILs in other repos (missing GitHub settings on 5 repos; red CI in chrome-bookmarks, forparents, template-supabase-mobile). A fresh `security-audit.sh` run is in progress; deploy once it shows no new FAIL.
- [ ] 2026-12-20 — Vercel builds with Python 3.12.16 (its newest offered), CI and local with 3.15 (`.python-version`). The build passes on both; decide whether to pin Vercel's version or accept the gap (DECISIONS #7, #11).
- [ ] 2026-12-20 — The first Vercel deployment, from branch `first-deploy`, was listed with target Production (dpl_4BjUVzRE4xcj2iFxVEAh7MhVNF9g, failed build) though the production branch is `main`; the second push went to Preview. Production still 404s. Check after the merge that only `main` deploys to production.
- [ ] 2026-12-20 — New FAILs in the 2026-12-20 security audit hold `deploy`: red CI in coevian (security / gate), devops (tests), dotfiles (tests). Fix or report them, then merge PR #1 (first production deploy).
