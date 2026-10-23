#!/usr/bin/env python3
"""data/curated/language/{latin,greek}/*.yaml -> web/data/language-{latin,greek}.json

The language course. Four curated files per language:

  phonology.yaml  the alphabet under each pronunciation system, the rules, practice words
  paradigms.yaml  declension and conjugation tables, with a rule note per row
  vocab.yaml      one entry per lemma, with the unit that introduces it
  units.yaml      the sequence: grammar reading + questions, paradigms, a graded reading

What the build refuses, beyond the question rules shared with Learn:

  - a paradigm cell left empty without a stated reason, or a row without a rule note
  - a form in the wrong script: Latin is Latin letters and macrons, Greek is NFC polytonic
  - a lemma missing what its part of speech needs (principal parts, genitive, gender)
  - a Latin stress that disagrees with the penult rule computed from the macrons
  - a Greek accent that breaks the accent rules the written word can be checked against
  - a graded reading that uses a word no earlier unit has taught, unless it is glossed
  - a graded reading whose original and English do not align
  - a paradigm introduced twice, or never

Drills are generated here rather than written by hand: every paradigm cell becomes a
"give the form" drill whose explanation is that row's rule note, and every word of three
or more syllables becomes a stress (Latin) or accent (Greek) question. So the rule that
every answer explains itself holds for generated material too.
"""

from __future__ import annotations

import re
import unicodedata

from common import BuildError, check_questions, check_reading, load_yaml, report, run, write_json

LANGUAGES = ("latin", "greek")
STORAGE_KEY = "paideia.language.v1"
POSITIONS = ("ultima", "penult", "antepenult")  # counted from the end of the word

# ------------------------------------------------------------------ script ---

LATIN_FORM = re.compile(r"^[A-Za-zĀĒĪŌŪȲāēīōūȳ]+(?: [A-Za-zĀĒĪŌŪȲāēīōūȳ]+)*$")


def check_script(where: str, language: str, form: str) -> None:
    if not isinstance(form, str) or not form.strip():
        raise BuildError(f"{where}: empty form")
    if unicodedata.normalize("NFC", form) != form:
        raise BuildError(f"{where}: {form!r} is not NFC-normalised")
    if language == "latin":
        if not LATIN_FORM.match(form):
            raise BuildError(
                f"{where}: {form!r} is not Latin letters and macrons only "
                "(a Greek or Cyrillic look-alike, or a stray mark?)"
            )
        return
    for ch in form:
        if ch == " ":
            continue
        name = unicodedata.name(ch, "")
        if not (name.startswith("GREEK") or name.startswith("COMBINING")):
            raise BuildError(f"{where}: {form!r} contains {ch!r} ({name or 'unnamed'}), not a Greek letter")


# ------------------------------------------------------------- Latin stress --

LATIN_VOWELS = set("aeiouyāēīōūȳ")
LATIN_DIPHTHONGS = {"ae", "au", "oe"}
STOPS = set("pbtdcgf")
LIQUIDS = set("lr")
DOUBLE = {"x": 2, "z": 2, "h": 0}  # consonant weights that are not 1


def latin_units(word: str) -> list[tuple[str, str]]:
    """Split a word into (text, kind): V a vowel nucleus, C a consonant, J consonantal i."""
    w = word.lower()
    units: list[tuple[str, str]] = []
    i = 0
    while i < len(w):
        ch, nxt = w[i], w[i + 1] if i + 1 < len(w) else ""
        after = w[i + 2] if i + 2 < len(w) else ""
        if ch == "q" and nxt == "u":
            units.append(("qu", "C")); i += 2; continue
        if ch == "g" and nxt == "u" and i > 0 and w[i - 1] == "n" and after in LATIN_VOWELS:
            units.append(("gu", "C")); i += 2; continue
        if ch in "cpt" and nxt == "h":
            units.append((ch + "h", "C")); i += 2; continue
        if ch in LATIN_VOWELS:
            if ch + nxt in LATIN_DIPHTHONGS:
                units.append((ch + nxt, "V")); i += 2; continue
            # Consonantal i: word-initial before a vowel (iam), or between vowels (maior).
            if ch == "i" and nxt in LATIN_VOWELS and (i == 0 or w[i - 1] in LATIN_VOWELS):
                units.append(("i", "J")); i += 1; continue
            units.append((ch, "V")); i += 1; continue
        units.append((ch, "C")); i += 1
    return units


def _weight(cluster: list[tuple[str, str]]) -> int:
    return sum(2 if kind == "J" else DOUBLE.get(text, 1) for text, kind in cluster)


def _stop_liquid(cluster: list[tuple[str, str]]) -> bool:
    return len(cluster) >= 2 and cluster[-2][0] in STOPS and cluster[-1][0] in LIQUIDS


def latin_syllables(word: str) -> tuple[list[str], int]:
    """Syllables of a macron-marked Latin word, and the index of the stressed one.

    The penult rule: a word of two syllables is stressed on the first; a longer word on
    the penult if that syllable is heavy (a long vowel, a diphthong, or a vowel followed
    by two consonants, x counting as two), otherwise on the antepenult. A stop followed
    by l or r counts as a single onset (tenebrae: TE-ne-brae), as it does in prose.
    """
    units = latin_units(word)
    nuclei = [i for i, (_, kind) in enumerate(units) if kind == "V"]
    if not nuclei:
        raise BuildError(f"{word!r}: no vowel")
    bounds = [0]
    heavy = []
    for a, b in zip(nuclei, nuclei[1:]):
        cluster = units[a + 1:b]
        if len(cluster) <= 1:
            cut = a + 1
        elif _stop_liquid(cluster):
            cut = b - 2
        else:
            cut = b - 1
        bounds.append(cut)
        text = units[a][0]
        long_vowel = any(c in "āēīōūȳ" for c in text) or text in LATIN_DIPHTHONGS
        light_cluster = len(cluster) == 2 and _stop_liquid(cluster)
        heavy.append(long_vowel or (_weight(cluster) >= 2 and not light_cluster))
    bounds.append(len(units))

    syllables, pos = [], 0
    for start, end in zip(bounds, bounds[1:]):
        length = sum(len(t) for t, _ in units[start:end])
        syllables.append(word[pos:pos + length])
        pos += length

    n = len(syllables)
    if n <= 2:
        stress = 0
    else:
        stress = n - 2 if heavy[n - 2] else n - 3
    return syllables, stress


# ------------------------------------------------------------- Greek accent --

GREEK_VOWELS = set("αεηιουω")
GREEK_DIPHTHONGS = {"αι", "ει", "οι", "υι", "αυ", "ευ", "ηυ", "ου"}
ACUTE, GRAVE, CIRCUMFLEX = "́", "̀", "͂"
ACCENTS = {ACUTE, GRAVE, CIRCUMFLEX}
BREATHINGS = {"̓", "̔"}
DIAERESIS, SUBSCRIPT = "̈", "ͅ"


def greek_letters(word: str) -> list[tuple[str, set[str]]]:
    """(base letter, its combining marks) for each letter of a Greek word."""
    out: list[tuple[str, set[str]]] = []
    for ch in unicodedata.normalize("NFD", word):
        if unicodedata.combining(ch) and out:
            out[-1][1].add(ch)
        elif ch.strip():
            out.append((ch.lower(), set()))
    return out


def greek_nuclei(word: str) -> list[dict]:
    """Vowel nuclei, with diphthongs joined. Each: text, marks, final (ends the word)."""
    letters = greek_letters(word)
    nuclei, i = [], 0
    while i < len(letters):
        base, marks = letters[i]
        if base not in GREEK_VOWELS:
            i += 1
            continue
        if i + 1 < len(letters):
            nbase, nmarks = letters[i + 1]
            # In a diphthong the marks sit on the second vowel; a diaeresis splits it.
            if (base + nbase in GREEK_DIPHTHONGS and DIAERESIS not in nmarks
                    and not (marks & (ACCENTS | BREATHINGS)) and SUBSCRIPT not in marks):
                nuclei.append({"text": base + nbase, "marks": marks | nmarks,
                               "final": i + 2 == len(letters)})
                i += 2
                continue
        nuclei.append({"text": base, "marks": marks, "final": i + 1 == len(letters)})
        i += 1
    return nuclei


def _long(n: dict) -> bool:
    """Certainly long: η, ω, a diphthong (not a word-final -αι/-οι), iota subscript, circumflex."""
    if n["text"] in ("αι", "οι") and n["final"]:
        return False
    return (n["text"] in ("η", "ω") or len(n["text"]) == 2
            or SUBSCRIPT in n["marks"] or CIRCUMFLEX in n["marks"])


def _short(n: dict) -> bool:
    """Certainly short: ε or ο alone, or a word-final -αι/-οι (short for accent)."""
    return n["text"] in ("ε", "ο") or (n["text"] in ("αι", "οι") and n["final"])


def greek_accent(where: str, word: str) -> tuple[int, str] | None:
    """Check a dictionary form against the rules of the Greek accent and return
    (position from the end, kind). Only what the spelling settles is checked: α, ι, υ
    can be long or short and the letter does not say, so they are given the benefit."""
    nuclei = greek_nuclei(word)
    accented = [(len(nuclei) - 1 - i, n) for i, n in enumerate(nuclei) if n["marks"] & ACCENTS]
    if not accented:
        return None
    if len(accented) > 1:
        raise BuildError(f"{where}: {word!r} carries {len(accented)} accents; a dictionary form has one")
    pos, n = accented[0]
    kind = "circumflex" if CIRCUMFLEX in n["marks"] else "grave" if GRAVE in n["marks"] else "acute"
    ultima = nuclei[-1]
    if kind == "grave":
        raise BuildError(f"{where}: {word!r} has a grave; dictionary forms are written with the acute")
    if pos > 2:
        raise BuildError(f"{where}: {word!r} is accented before the antepenult; the accent cannot go back that far")
    if kind == "circumflex" and pos > 1:
        raise BuildError(f"{where}: {word!r} has a circumflex on the antepenult; a circumflex stands on the last two syllables only")
    if kind == "circumflex" and n["text"] in ("ε", "ο"):
        raise BuildError(f"{where}: {word!r} has a circumflex on {n['text']}, which is always short")
    if _long(ultima) and pos == 2:
        raise BuildError(f"{where}: {word!r} is accented on the antepenult, but the ultima is long")
    if _long(ultima) and pos == 1 and kind == "circumflex":
        raise BuildError(f"{where}: {word!r} has a circumflex on the penult, but the ultima is long")
    if pos == 1 and kind == "acute" and _short(ultima) and _long(n):
        raise BuildError(
            f"{where}: {word!r} has an acute on a long penult before a short ultima; "
            "that accent must be a circumflex (the σωτῆρα rule)"
        )
    return pos, kind


# --------------------------------------------------------------- per file ----

def build_phonology(language: str, src: dict) -> dict:
    systems = [s["id"] for s in src["systems"]]
    if not systems:
        raise BuildError(f"{language}/phonology: no pronunciation systems")
    seen = set()
    for entry in src["letters"]:
        where = f"{language}/phonology/{entry['letter']}"
        if entry["letter"] in seen:
            raise BuildError(f"{where}: listed twice")
        seen.add(entry["letter"])
        for system in systems:
            sound = entry["sounds"].get(system)
            if not sound or len(sound) != 2 or not all(str(s).strip() for s in sound):
                raise BuildError(f"{where}: no [ipa, like] for the {system} pronunciation")
        extra = set(entry["sounds"]) - set(systems)
        if extra:
            raise BuildError(f"{where}: sounds for undeclared systems {sorted(extra)}")
    for rule in src["rules"]:
        if not str(rule.get("text", "")).strip():
            raise BuildError(f"{language}/phonology: rule {rule.get('title')!r} has no text")
    for word in src.get("practice", []):
        check_script(f"{language}/phonology/practice", language, word)
    return src


def build_paradigms(language: str, src: dict) -> dict:
    out = {}
    for table in src["paradigms"]:
        where = f"{language}/paradigms/{table['id']}"
        if table["id"] in out:
            raise BuildError(f"{where}: duplicate id")
        rows, cols = table["rows"], table["cols"]
        defective = table.get("defective", {})
        if set(table["forms"]) != set(rows):
            missing = set(rows) - set(table["forms"])
            extra = set(table["forms"]) - set(rows)
            raise BuildError(f"{where}: rows missing {sorted(missing)} / undeclared {sorted(extra)}")
        for row in rows:
            cells = table["forms"][row]
            if len(cells) != len(cols):
                raise BuildError(f"{where}/{row}: {len(cells)} cells for {len(cols)} columns")
            for col, form in zip(cols, cells):
                if form is None:
                    if not str(defective.get(row, "")).strip():
                        raise BuildError(f"{where}/{row}/{col}: empty cell with no stated reason (defective: {row}: ...)")
                    continue
                check_script(f"{where}/{row}/{col}", language, form)
            if not str(table["rules"].get(row, "")).strip():
                raise BuildError(f"{where}/{row}: no rule note; the drills explain themselves from it")
        out[table["id"]] = table
    return out


REQUIRED = {
    "noun": ("genitive", "gender"),
    "verb": ("parts",),
    "adjective": ("forms",),
}
VERB_PARTS = {"latin": 4, "greek": 6}


def build_vocab(language: str, src: dict, unit_ids: list[str]) -> dict:
    out = {}
    for word in src["words"]:
        where = f"{language}/vocab/{word['id']}"
        if word["id"] in out:
            raise BuildError(f"{where}: duplicate lemma id")
        if word["unit"] not in unit_ids:
            raise BuildError(f"{where}: introduced in unit {word['unit']!r}, which does not exist")
        if not str(word.get("gloss", "")).strip():
            raise BuildError(f"{where}: no gloss")
        check_script(where, language, word["lemma"])
        for field in REQUIRED.get(word["pos"], ()):
            if not word.get(field):
                raise BuildError(f"{where}: a {word['pos']} needs {field!r}")
        if word["pos"] == "noun":
            check_script(f"{where}/genitive", language, word["genitive"])
            if word["gender"] not in ("m", "f", "n", "c"):
                raise BuildError(f"{where}: gender {word['gender']!r} is not m, f, n or c")
        if word["pos"] == "verb":
            parts = word["parts"]
            if len(parts) != VERB_PARTS[language]:
                raise BuildError(f"{where}: {len(parts)} principal parts; {language} verbs list {VERB_PARTS[language]}")
            for i, part in enumerate(parts):
                if part is None:
                    if not str(word.get("gaps", "")).strip():
                        raise BuildError(f"{where}: principal part {i + 1} is missing and no `gaps` reason is given")
                    continue
                check_script(f"{where}/part {i + 1}", language, part)
        for form in word.get("forms", []):
            check_script(f"{where}/forms", language, form)

        if language == "latin":
            syllables, stress = latin_syllables(word["lemma"])
            n = len(syllables)
            word["syllables"], word["stress"] = syllables, stress
            declared = word.get("stress_position")
            if declared is not None and declared != POSITIONS[n - 1 - stress]:
                raise BuildError(
                    f"{where}: declared stress {declared!r}, but the penult rule puts it on the "
                    f"{POSITIONS[n - 1 - stress]} ({'·'.join(syllables)})"
                )
        else:
            accent = greek_accent(where, word["lemma"])
            if accent is None and not word.get("proclitic"):
                raise BuildError(f"{where}: {word['lemma']!r} has no accent and is not marked proclitic")
            if accent is not None:
                word["accent"] = {"position": POSITIONS[accent[0]], "kind": accent[1]}
        out[word["id"]] = word
    return out


def headword(word: dict) -> str:
    """How the dictionary entry is printed: puella, puellae (f.); amō, amāre, ..."""
    if word["pos"] == "noun":
        return f"{word['lemma']}, {word['genitive']} ({word['gender']}.)"
    if word["pos"] == "verb":
        return ", ".join(p or "—" for p in word["parts"])
    if word.get("forms"):
        return ", ".join(word["forms"])
    return word["lemma"]


# ---------------------------------------------------------- generated drills -

def form_drills(table: dict) -> list[dict]:
    drills = []
    template = table.get("prompt") or (
        "{row} person {col} of *{lemma}*" if table["kind"] == "verb" else "{row} {col} of *{lemma}*"
    )
    for row in table["rows"]:
        for col, form in zip(table["cols"], table["forms"][row]):
            if form is None:
                continue
            label = f"{row} person {col}" if table["kind"] == "verb" else f"{row} {col}"
            drills.append({
                "id": f"{table['id']}:{row}:{col}",
                "paradigm": table["id"],
                "prompt": template.format(row=row, col=col, lemma=table["lemma"]),
                "answer": form,
                "why": f"{table['rules'][row].strip()} So the {label} is **{form}**.",
            })
    return drills


def latin_stress_question(qid: str, word: str) -> dict | None:
    syllables, stress = latin_syllables(word)
    n = len(syllables)
    if n < 3:
        return None
    shown = "·".join(syllables)
    right = POSITIONS[n - 1 - stress]
    penult = syllables[n - 2]
    reason = (f"The penult *{penult}* is heavy (a long vowel, a diphthong, or two consonants after it), "
              "so it takes the stress." if right == "penult" else
              f"The penult *{penult}* is light (a short vowel with at most one consonant after it), "
              "so the stress goes back to the antepenult.")
    options = []
    for pos in ("antepenult", "penult", "ultima"):
        i = n - 1 - POSITIONS.index(pos)
        marked = "·".join(s.upper() if j == i else s for j, s in enumerate(syllables))
        if pos == right:
            why = f"{marked}. {reason}"
        elif pos == "ultima":
            why = "Latin words of more than one syllable are never stressed on the last."
        else:
            why = f"Not here: {reason}"
        options.append({"text": f"{marked} ({pos})", "correct": pos == right, "why": why})
    return {"id": qid, "type": "choice", "prompt": f"Where is the stress in *{word}* ({shown})?",
            "options": options}


def greek_accent_question(qid: str, word: str) -> dict | None:
    nuclei = greek_nuclei(word)
    found = greek_accent(qid, word)
    if found is None or len(nuclei) < 2:
        return None
    pos, kind = found
    right = POSITIONS[pos]
    bare = unicodedata.normalize(
        "NFC", "".join(c for c in unicodedata.normalize("NFD", word) if c not in ACCENTS))
    choices = POSITIONS[: min(3, len(nuclei))]
    options = []
    for p in reversed(choices):
        if p == right:
            why = (f"*{word}*: the {kind} stands on the {p}. Noun accents are persistent -- learn the "
                   "word with its accent and it stays put as far as the endings allow.")
        else:
            why = f"Not the {p}: the dictionary form is *{word}*, with the {kind} on the {right}."
        options.append({"text": p, "correct": p == right, "why": why})
    return {"id": qid, "type": "choice",
            "prompt": f"Where does the accent fall in *{bare}*?", "options": options}


def accent_drills(language: str, words: list[str], prefix: str) -> list[dict]:
    make = latin_stress_question if language == "latin" else greek_accent_question
    out = []
    for i, word in enumerate(words):
        q = make(f"{prefix}{i + 1}", word)
        if q:
            out.append(q)
    return out


# -------------------------------------------------------------------- main ---

def build_language(language: str, passages: set[str]) -> None:
    base = f"language/{language}"
    phonology = build_phonology(language, load_yaml(f"{base}/phonology.yaml"))
    units_src = load_yaml(f"{base}/units.yaml")
    units = units_src["units"]
    unit_ids = [u["id"] for u in units]
    if len(set(unit_ids)) != len(unit_ids):
        raise BuildError(f"{language}/units: duplicate unit id")
    paradigms = build_paradigms(language, load_yaml(f"{base}/paradigms.yaml"))
    vocab = build_vocab(language, load_yaml(f"{base}/vocab.yaml"), unit_ids)
    for word in vocab.values():
        word["headword"] = headword(word)

    phonology["practice_drills"] = accent_drills(language, phonology.get("practice", []), "p")
    if phonology["practice_drills"]:
        check_questions(f"{language}/phonology/practice", phonology["practice_drills"])

    introduced: dict[str, str] = {}
    taught: set[str] = set()
    total_questions = total_drills = 0
    for index, unit in enumerate(units):
        where = f"{language}/{unit['id']}"
        unit["words"] = check_reading(where, unit["reading"])
        check_questions(where, unit["questions"])
        unit["question_count"] = len(unit["questions"])
        total_questions += unit["question_count"]

        unit["drills"] = []
        for pid in unit.get("paradigms", []):
            if pid not in paradigms:
                raise BuildError(f"{where}: introduces paradigm {pid!r}, which does not exist")
            if pid in introduced:
                raise BuildError(f"{where}: paradigm {pid!r} was already introduced in {introduced[pid]}")
            introduced[pid] = unit["id"]
            unit["drills"] += form_drills(paradigms[pid])
        total_drills += len(unit["drills"])

        unit["vocab"] = [w["id"] for w in vocab.values() if w["unit"] == unit["id"]]
        taught |= set(unit["vocab"])
        unit["stress_drills"] = accent_drills(language, [vocab[w]["lemma"] for w in unit["vocab"]], "s")
        if unit["stress_drills"]:
            check_questions(f"{where}/stress", unit["stress_drills"])

        reading = unit.get("graded_reading")
        if reading:
            rwhere = f"{where}/graded_reading"
            if len(reading["original"]) != len(reading["english"]):
                raise BuildError(
                    f"{rwhere}: {len(reading['original'])} lines of {language} against "
                    f"{len(reading['english'])} of English -- they must align"
                )
            if not reading["original"]:
                raise BuildError(f"{rwhere}: no text")
            for line in reading["original"]:
                if unicodedata.normalize("NFC", line) != line:
                    raise BuildError(f"{rwhere}: {line!r} is not NFC-normalised")
            for lemma in reading.get("vocab", []):
                if lemma not in vocab:
                    raise BuildError(f"{rwhere}: uses {lemma!r}, which is not in vocab.yaml")
                if lemma not in taught:
                    raise BuildError(
                        f"{rwhere}: uses {lemma!r}, first taught in {vocab[lemma]['unit']}; "
                        "gloss it, or move the reading later"
                    )
            for entry in reading.get("glossed", []):
                if len(entry) != 2:
                    raise BuildError(f"{rwhere}: glossed entries are [word, gloss]; got {entry!r}")
            target = reading.get("leads_to")
            if target and target not in passages:
                raise BuildError(f"{rwhere}: leads_to {target!r}, which is not a passage in readings.yaml")
        unit["index"] = index

    unused = set(paradigms) - set(introduced)
    if unused:
        raise BuildError(f"{language}/paradigms: {sorted(unused)} are never introduced by a unit")

    payload = {
        "meta": {**units_src["meta"], "language": language, "storage_key": STORAGE_KEY},
        "phonology": phonology,
        "units": units,
        "paradigms": paradigms,
        "vocab": vocab,
    }
    path = write_json(f"language-{language}.json", payload)
    report(path, units=len(units), words=len(vocab), paradigms=len(paradigms),
           questions=total_questions, drills=total_drills)


def main() -> None:
    passages = {p["id"] for p in load_yaml("readings.yaml")["passages"]}
    for language in LANGUAGES:
        build_language(language, passages)


if __name__ == "__main__":
    run(main)
