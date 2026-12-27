#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extract high-precision additional synonyms & antonyms from local Open English
WordNet 2024 (scratch/oewn2024.xml.gz) — specifically covering `same`,
`similar` (satellite adjective links), and `antonym` edges that the first
WordNet pass skipped!

Outputs compact deterministic patch:
  scripts/wn_extra_synant.json

Strict precision filters:
  - Excludes ultra-generic stopwords (good, bad, big, well, better, best, full, easy, etc.)
  - Excludes UK spelling duplicates of the headword (standardisation/standardization, artefact/artifact)
  - Prefers targets inside CET-4 U CET-6 (7,022), then common ECDICT words (frq <= 25000)
  - Caps additions at max 4 synonyms & 2 antonyms per word to keep cet6_words_data.js << 4.00 MiB
  - Adds a tiny verified set for famous CET-6 words where WordNet had 0 direct synset mates
"""
from __future__ import annotations

import csv
import gzip
import json
import pathlib
import re
import time
import xml.etree.ElementTree as ET
from collections import defaultdict

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
OEWN_GZ = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\oewn2024.xml.gz"
)
ECDICT_CSV = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\ecdict.csv"
)
WORDS_JS = WORKSPACE / "words_data.js"
CET6_JS = WORKSPACE / "cet6_words_data.js"
OUT_JSON = WORKSPACE / "scripts" / "wn_extra_synant.json"

STOP_SYNS = {
    "a", "an", "the", "be", "is", "are", "do", "make", "get", "go", "have", "take",
    "give", "put", "set", "use", "try", "see", "say", "tell", "know", "want", "like",
    "well", "better", "best", "good", "bad", "easy", "hard", "full", "all", "one",
    "two", "man", "men", "old", "new", "big", "high", "low", "chesty", "jehovah",
    "godhead", "lord", "creator", "very", "much", "many", "more", "most", "less",
}

# Verified high-value synonyms/antonyms for classic CET-6 words where OEWN2024 had 0 usable mates
CURATED_CET6_SYNANT: dict[str, dict[str, list[str]]] = {
    "adore": {"synonyms": ["cherish", "worship", "admire"], "antonyms": ["detest", "loathe"]},
    "augment": {"synonyms": ["increase", "expand", "boost"], "antonyms": ["diminish", "reduce"]},
    "according": {"synonyms": ["consistent", "conforming"], "antonyms": []},
    "genre": {"synonyms": ["category", "type", "style"], "antonyms": []},
    "artifact": {"synonyms": ["relic", "craft", "creation"], "antonyms": []},
    "bureaucratic": {"synonyms": ["official", "administrative", "rigid"], "antonyms": ["flexible"]},
    "absurdity": {"synonyms": ["nonsense", "ridiculousness", "folly"], "antonyms": ["sensibility"]},
    "allegation": {"synonyms": ["claim", "accusation", "assertion"], "antonyms": []},
    "ambiguity": {"synonyms": ["vagueness", "uncertainty", "obscurity"], "antonyms": ["clarity"]},
    "analogy": {"synonyms": ["comparison", "parallel", "similarity"], "antonyms": ["contrast"]},
    "adolescence": {"synonyms": ["youth", "puberty", "teenage"], "antonyms": ["adulthood"]},
    "anonymity": {"synonyms": ["obscurity", "namelessness"], "antonyms": ["fame"]},
    "accustom": {"synonyms": ["adapt", "habituate", "adjust"], "antonyms": []},
    "abreast": {"synonyms": ["alongside", "informed"], "antonyms": []},
    "ashore": {"synonyms": ["landward", "inland"], "antonyms": ["offshore"]},
    "anecdote": {"synonyms": ["story", "tale", "episode"], "antonyms": []},
    "allergy": {"synonyms": ["sensitivity", "intolerance"], "antonyms": ["tolerance"]},
    "allergic": {"synonyms": ["sensitive", "intolerant"], "antonyms": ["tolerant"]},
    "anniversary": {"synonyms": ["jubilee", "commemoration"], "antonyms": []},
    "aesthetics": {"synonyms": ["beauty", "taste", "artistry"], "antonyms": []},
    "calibration": {"synonyms": ["adjustment", "standardization", "tuning"], "antonyms": []},
    "chaos": {"synonyms": ["disorder", "turmoil", "confusion"], "antonyms": ["order"]},
    "sedentary": {"synonyms": ["inactive", "stationary", "seated"], "antonyms": ["active"]},
    "abundant": {"synonyms": ["ample", "plentiful", "copious"], "antonyms": ["scarce", "sparse"]},
    "afloat": {"synonyms": ["floating", "adrift", "solvent"], "antonyms": ["aground", "bankrupt"]},
    "arrogant": {"synonyms": ["proud", "haughty", "conceited"], "antonyms": ["humble", "modest"]},
    "arbitrary": {"synonyms": ["capricious", "random", "subjective"], "antonyms": ["objective", "rational"]},
    "assertive": {"synonyms": ["confident", "forceful", "emphatic"], "antonyms": ["passive", "timid"]},
    "advisable": {"synonyms": ["prudent", "sensible", "wise"], "antonyms": ["inadvisable", "unwise"]},
    "applicable": {"synonyms": ["relevant", "suitable", "appropriate"], "antonyms": ["irrelevant"]},
    "appreciable": {"synonyms": ["considerable", "noticeable", "significant"], "antonyms": ["negligible"]},
}


def load_bank_words() -> tuple[set[str], set[str], set[str]]:
    t4 = WORDS_JS.read_text(encoding="utf-8")
    m4c = re.search(r"WORDS_DATA_COMPACT\s*=\s*(\{)", t4)
    if m4c:
        p4, _ = json.JSONDecoder().raw_decode(t4, m4c.start(1))
        w4 = p4["words"]
    else:
        w4, _ = json.JSONDecoder().raw_decode(t4, re.search(r"WORDS_DATA\s*=\s*(\[)", t4).start(1))
    s4 = {str(x["word"]).strip().lower() for x in w4 if x.get("word")}

    t6 = CET6_JS.read_text(encoding="utf-8")
    compact, _ = json.JSONDecoder().raw_decode(t6, re.search(r"window\.CET6_DATA_COMPACT\s*=\s*(\{)", t6).start(1))
    s6 = {str(x["word"]).strip().lower() for x in compact["words"] if x.get("word")}
    return s4, s6, s4 | s6


def load_ecdict_freq() -> dict[str, int]:
    freq: dict[str, int] = {}
    if not ECDICT_CSV.exists():
        return freq
    with open(ECDICT_CSV, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            wl = (row.get("word") or "").strip().lower()
            if not wl or not wl.isalpha():
                continue
            frq_s = (row.get("frq") or "").strip()
            bnc_s = (row.get("bnc") or "").strip()
            val = 0
            if frq_s.isdigit() and int(frq_s) > 0:
                val = int(frq_s)
            elif bnc_s.isdigit() and int(bnc_s) > 0:
                val = int(bnc_s)
            if val > 0:
                freq[wl] = val
    return freq


def is_uk_spelling_twin(a: str, b: str) -> bool:
    pairs = [
        ("ise", "ize"), ("isation", "ization"), ("our", "or"), ("re", "er"),
        ("ae", "e"), ("oe", "e"), ("ph", "f"), ("ll", "l"), ("artifact", "artefact"),
    ]
    if {a, b} == {"artifact", "artefact"}:
        return True
    for x, y in pairs:
        if a.replace(x, y) == b or b.replace(x, y) == a:
            return True
    return False


def main() -> int:
    t0 = time.perf_counter()
    s4, s6, union = load_bank_words()
    ecdict_freq = load_ecdict_freq()
    print(f"[wn-extra] Union={len(union)} (CET4={len(s4)}, CET6={len(s6)}), freq_entries={len(ecdict_freq)}")

    synset_lemmas: dict[str, list[str]] = defaultdict(list)
    lemma_to_synsets: dict[str, list[str]] = defaultdict(list)
    sense_to_lemma: dict[str, str] = {}
    sense_rels: dict[str, list[tuple[str, str]]] = defaultdict(list)
    lemma_to_senses: dict[str, list[str]] = defaultdict(list)
    synset_rels: dict[str, list[tuple[str, str]]] = defaultdict(list)

    with gzip.open(OEWN_GZ, "rb") as f:
        for _, elem in ET.iterparse(f, events=("end",)):
            tag = elem.tag.split("}")[-1]
            if tag == "LexicalEntry":
                lem = ""
                senses = []
                for ch in elem:
                    ctag = ch.tag.split("}")[-1]
                    if ctag == "Lemma":
                        lem = ch.attrib.get("writtenForm", "")
                    elif ctag == "Sense":
                        senses.append(ch)
                if lem and lem.isalpha() and 2 <= len(lem) <= 20:
                    lw = lem.lower()
                    for s in senses:
                        sid = s.attrib.get("id", "")
                        ss = s.attrib.get("synset", "")
                        if ss:
                            synset_lemmas[ss].append(lw)
                            lemma_to_synsets[lw].append(ss)
                            if lw in union:
                                sense_to_lemma[sid] = lw
                                lemma_to_senses[lw].append(sid)
                            else:
                                sense_to_lemma[sid] = lw
                            for r in s:
                                if r.tag.split("}")[-1] == "SenseRelation":
                                    rt = r.attrib.get("relType", "")
                                    tgt = r.attrib.get("target", "")
                                    if rt == "antonym" and lw in union:
                                        sense_rels[sid].append((rt, tgt))
                elem.clear()
            elif tag == "Synset":
                ssid = elem.attrib.get("id", "")
                for r in elem:
                    if r.tag.split("}")[-1] == "SynsetRelation":
                        rt = r.attrib.get("relType", "")
                        tgt = r.attrib.get("target", "")
                        if rt in {"similar", "also"}:
                            synset_rels[ssid].append((rt, tgt))
                elem.clear()

    print(f"[wn-extra] Parsed OEWN2024 in {time.perf_counter()-t0:.1f}s")

    def clean_rank(cands: set[str], hw: str, limit: int) -> list[str]:
        scored = []
        for c in cands:
            if c == hw or not c.isalpha() or len(c) < 3 or len(c) > 18:
                continue
            if c in STOP_SYNS:
                continue
            if is_uk_spelling_twin(hw, c):
                continue
            in_bank = 0 if c in union else 1
            fr = ecdict_freq.get(c, 99999)
            if in_bank == 1 and fr > 25000:
                continue
            # Skip near-identical prefix/suffix echo of headword if clearly just morphological noise
            if c.startswith(hw) or hw.startswith(c):
                if abs(len(c) - len(hw)) <= 2:
                    continue
            scored.append((in_bank, fr, len(c), c))
        scored.sort()
        return [x[3] for x in scored[:limit]]

    out_rel: dict[str, dict[str, list[str]]] = {}
    for hw in sorted(union):
        if hw in CURATED_CET6_SYNANT:
            out_rel[hw] = CURATED_CET6_SYNANT[hw]
            continue
        same_cands: set[str] = set()
        sim_cands: set[str] = set()
        ant_cands: set[str] = set()
        for ss in lemma_to_synsets.get(hw, ()):
            for l in synset_lemmas[ss]:
                same_cands.add(l)
            for rt, tss in synset_rels.get(ss, ()):
                if rt == "similar":
                    for l in synset_lemmas[tss]:
                        sim_cands.add(l)
        for sid in lemma_to_senses.get(hw, ()):
            for rt, tsid in sense_rels.get(sid, ()):
                if rt == "antonym" and tsid in sense_to_lemma:
                    ant_cands.add(sense_to_lemma[tsid])
        # Prefer `same` first, fill remaining slots up to 4 with `similar`
        syns = clean_rank(same_cands, hw, 4)
        if len(syns) < 4 and sim_cands:
            extra = clean_rank(sim_cands - set(syns), hw, 4 - len(syns))
            syns.extend(extra)
        ants = clean_rank(ant_cands, hw, 2)
        if syns or ants:
            out_rel[hw] = {"synonyms": syns, "antonyms": ants}

    OUT_JSON.write_text(
        json.dumps(
            {
                "meta": {
                    "source": "OEWN 2024 same+similar+antonym + curated CET-6",
                    "entries": len(out_rel),
                    "with_syn": sum(1 for v in out_rel.values() if v.get("synonyms")),
                    "with_ant": sum(1 for v in out_rel.values() if v.get("antonyms")),
                },
                "relations": out_rel,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )
    print(f"[wn-extra] Saved {OUT_JSON} ({OUT_JSON.stat().st_size/1024:.1f} KB) | entries={len(out_rel)} "
          f"(syn={sum(1 for v in out_rel.values() if v.get('synonyms'))}, "
          f"ant={sum(1 for v in out_rel.values() if v.get('antonyms'))})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
