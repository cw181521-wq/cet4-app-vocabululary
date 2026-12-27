#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build a lightweight, strictly READ-ONLY Chinese gloss dictionary
(`syn_ant_gloss_map.js`, exposing `window.SYN_ANT_EXTRA_GLOSS`) for
out-of-bank words referenced in `synonyms`, `antonyms`, `confusables`,
and `derivatives` across `words_data.js` and `cet6_words_data.js`.

Guarantees:
  - Does NOT add any word to WORDS_DATA, CET6_VOCABULARY_PACKS, or learning pools.
  - Zero localStorage side effects.
  - Clean concise Chinese glosses (max 10 chars, 1–2 senses) from local ECDICT.
"""
from __future__ import annotations

import csv
import json
import pathlib
import re

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
WORDS_JS = WORKSPACE / "words_data.js"
CET6_JS = WORKSPACE / "cet6_words_data.js"
ECDICT_CSV = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\ecdict.csv"
)
OUT_JS = WORKSPACE / "syn_ant_gloss_map.js"


def compact_gloss(tr: str, max_len: int = 10) -> str:
    if not tr:
        return ""
    lines = [l.strip() for l in tr.replace("\\n", "\n").splitlines() if l.strip()]
    if not lines:
        return ""
    # Prefer a line with Chinese characters
    chosen = next((l for l in lines if re.search(r"[\u4e00-\u9fff]", l)), lines[0])
    chosen = re.sub(r"^(?:[a-zA-Z]{1,6}\.\s*)+", "", chosen)
    chosen = re.sub(r"\[[^\]]+\]\s*", "", chosen)
    chosen = re.sub(r"[（(][^）)]*[）)]", "", chosen)
    chosen = re.sub(r"\s+", " ", chosen).strip()
    parts = [p.strip() for p in re.split(r"[；;，,]", chosen) if p.strip() and re.search(r"[\u4e00-\u9fff]", p)]
    if not parts:
        return ""
    out = "/".join(parts[:2])
    if len(out) > max_len:
        out = parts[0]
    if len(out) > max_len:
        out = out[:max_len]
    return out.strip("/；;，,。")


def collect_out_of_bank() -> tuple[set[str], set[str]]:
    t4 = WORDS_JS.read_text(encoding="utf-8")
    m4c = re.search(r"WORDS_DATA_COMPACT\s*=\s*(\{)", t4)
    if m4c:
        p4, _ = json.JSONDecoder().raw_decode(t4, m4c.start(1))
        d4 = p4.get("defaults") or {}
        w4 = [{**{k: (list(v) if isinstance(v, list) else v) for k, v in d4.items()}, **s} for s in p4["words"]]
    else:
        w4, _ = json.JSONDecoder().raw_decode(t4, re.search(r"WORDS_DATA\s*=\s*(\[)", t4).start(1))
    t6 = CET6_JS.read_text(encoding="utf-8")
    compact, _ = json.JSONDecoder().raw_decode(
        t6, re.search(r"window\.CET6_DATA_COMPACT\s*=\s*(\{)", t6).start(1)
    )
    defaults = compact.get("defaults") or {}
    w6 = [{**defaults, **s} for s in compact["words"]]

    in_bank = {str(x["word"]).strip().lower() for x in w4 + w6 if x.get("word")}
    oob: set[str] = set()

    def scan_rel(val):
        if not val:
            return
        if isinstance(val, list):
            for it in val:
                if isinstance(it, str):
                    k = it.strip().lower()
                    # Only clean alpha/hyphen single word headwords
                    if k and re.match(r"^[a-z][a-z\-]{1,28}$", k) and k not in in_bank:
                        oob.add(k)
                elif isinstance(it, dict):
                    if isinstance(it.get("items"), list):
                        for sub in it["items"]:
                            if isinstance(sub, dict) and sub.get("word") and not sub.get("meaning"):
                                k = str(sub["word"]).strip().lower()
                                if k and re.match(r"^[a-z][a-z\-]{1,28}$", k) and k not in in_bank:
                                    oob.add(k)
                            elif isinstance(sub, str):
                                k = sub.strip().lower()
                                if k and re.match(r"^[a-z][a-z\-]{1,28}$", k) and k not in in_bank:
                                    oob.add(k)
                    elif it.get("word") and not it.get("meaning"):
                        k = str(it["word"]).strip().lower()
                        if k and re.match(r"^[a-z][a-z\-]{1,28}$", k) and k not in in_bank:
                            oob.add(k)

    for x in w4 + w6:
        for f in ("synonyms", "antonyms", "confusables", "derivatives"):
            scan_rel(x.get(f))
    return in_bank, oob


def main() -> int:
    in_bank, oob = collect_out_of_bank()
    print(f"[extra-gloss] in_bank={len(in_bank)}, oob_targets={len(oob)}")

    gloss_map: dict[str, str] = {}
    with open(ECDICT_CSV, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            wl = (row.get("word") or "").strip().lower()
            if wl not in oob or wl in gloss_map:
                continue
            g = compact_gloss(row.get("translation") or "")
            if g:
                gloss_map[wl] = g

    ordered = {k: gloss_map[k] for k in sorted(gloss_map)}
    js = (
        "/* Read-only Chinese gloss lookup for out-of-bank syn/ant/conf/deriv words.\n"
        " * NEVER merged into WORDS_DATA or CET6_VOCABULARY_PACKS learning pools. */\n"
        f"window.SYN_ANT_EXTRA_GLOSS = {json.dumps(ordered, ensure_ascii=False, separators=(',', ':'))};\n"
    )
    OUT_JS.write_text(js, encoding="utf-8")
    missed = sorted(oob - set(ordered))
    print(
        f"[extra-gloss] Wrote {OUT_JS} ({OUT_JS.stat().st_size/1024:.1f} KB) | "
        f"matched={len(ordered)}/{len(oob)} ({len(ordered)/len(oob)*100:.1f}%), missed={len(missed)}"
    )
    for sp in ("familiarize", "floating", "adrift", "solvent", "aground", "abridge", "abstain", "abound"):
        print(f"  SAMPLE {sp:14s} -> {ordered.get(sp, '(missing)')}")
    if missed:
        print(f"  MISSED sample (15): {missed[:15]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
