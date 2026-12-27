#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build Open English WordNet 2024 lexical relations cache for the CET-4 U CET-6
vocabulary union (7,022 words).

Downloads (if not cached):
  https://en-word.net/static/english-wordnet-2024.xml.gz  (CC-BY-4.0)
  -> C:/Users/Administrator/.gemini/antigravity/brain/0227b8cd-6c13-40d4-988b-61c71d140822/scratch/oewn2024.xml.gz

Reads:
  - words_data.js (CET-4, 3,137 entries)
  - cet6_words_data.js (CET-6 compact format, 6,440 entries)
  - scratch/ecdict.csv (for frequency ranking & lemma info)

Writes:
  - C:/Users/Administrator/.gemini/antigravity/brain/0227b8cd-6c13-40d4-988b-61c71d140822/scratch/wordnet_cet6_relations.json

Schema of output JSON:
{
  "meta": { ... },
  "relations": {
    "<lowercase_word>": {
      "synonyms": ["w1", ...],        // max 5 bare lowercase words
      "antonyms": ["w1", ...],        // max 4 bare lowercase words (strictly WN antonym, bidirectional)
      "derivatives": ["w1", ...],     // max 5 bare lowercase words (strictly WN derivation, bidirectional)
      "base_candidates": [            // candidates for morphology inheritance (in-bank preferred)
        {"word": "base", "pos": "v", "in_bank": true}
      ],
      "pos": ["v", "n"]               // WN POS tags seen for this word
    }
  }
}
"""
from __future__ import annotations

import csv
import gzip
import json
import pathlib
import random
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
SCRATCH = pathlib.Path(
    r"C:/Users/Administrator/.gemini/antigravity/brain/0227b8cd-6c13-40d4-988b-61c71d140822/scratch"
)
OEWN_URL = "https://en-word.net/static/english-wordnet-2024.xml.gz"
OEWN_GZ = SCRATCH / "oewn2024.xml.gz"
ECDICT_CSV = SCRATCH / "ecdict.csv"
WORDS_JS = WORKSPACE / "words_data.js"
CET6_JS = WORKSPACE / "cet6_words_data.js"
OUT_JSON = SCRATCH / "wordnet_cet6_relations.json"

MAX_SYNONYMS = 5
MAX_ANTONYMS = 4
MAX_DERIVATIVES = 5
MAX_BASE_CANDS = 4

# Filter out rare/archaic/dialect/taxonomy synsets
JARGON_DEF_RE = re.compile(
    r"\(\s*(?:archaic|obsolete|slang|dialect|rare|dated|scottish|brit\.\s*slang|"
    r"british slang|offensive|vulgar|derogatory|chiefly\s+british|historical|"
    r"nautical|heraldry|zoology|botany|anatomy|pathology|biochemistry|mineralogy)\s*\)|"
    r"^(?:a\s+|the\s+|any\s+of\s+(?:various|several)\s+)?(?:genus|species|family|order)\s+[A-Z]",
    re.I,
)
BARE_WORD_RE = re.compile(r"^[a-z]{3,}$")
POS_PRIORITY_FOR_BASE = {"v": 0, "a": 1, "s": 1, "n": 2, "r": 3}


def ensure_oewn_cached() -> pathlib.Path:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    if OEWN_GZ.exists() and OEWN_GZ.stat().st_size > 1_000_000:
        print(f"[cache] Using cached {OEWN_GZ} ({OEWN_GZ.stat().st_size:,} bytes)")
        return OEWN_GZ
    print(f"[download] Fetching {OEWN_URL} -> {OEWN_GZ} ...")
    req = urllib.request.Request(OEWN_URL, headers={"User-Agent": "CET6-Wordbank-Builder/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(OEWN_GZ, "wb") as out:
        while True:
            chunk = resp.read(1 << 16)
            if not chunk:
                break
            out.write(chunk)
    print(f"[download] Done ({OEWN_GZ.stat().st_size:,} bytes)")
    return OEWN_GZ


def parse_js_json(path: pathlib.Path, marker: str):
    txt = path.read_text(encoding="utf-8")
    idx = txt.find(marker)
    if idx < 0:
        raise ValueError(f"Marker {marker!r} not found in {path}")
    dec = json.JSONDecoder()
    obj, _ = dec.raw_decode(txt, idx + len(marker))
    return obj


def map_wordbank_pos(pos_str: str) -> set[str]:
    """Map wordbank pos tags (vt./vi./n./adj./adv.) to WN POS tags (v/n/a/s/r)."""
    out: set[str] = set()
    p = (pos_str or "").lower()
    if any(t in p for t in ("vt", "vi", "v.")):
        out.add("v")
    if re.search(r"\bn\.", p):
        out.add("n")
    if "adj" in p:
        out.update(("a", "s"))
    if "adv" in p:
        out.add("r")
    return out


def canonical_wn_pos(p: str) -> str:
    return "a" if p == "s" else p


def load_wordbanks():
    t4 = WORDS_JS.read_text(encoding="utf-8")
    c_marker = "WORDS_DATA_COMPACT = "
    c_idx = t4.find(c_marker)
    if c_idx >= 0:
        payload, _ = json.JSONDecoder().raw_decode(t4, c_idx + len(c_marker))
        defaults = payload.get("defaults") or {}
        parts = payload.get("parts") or []
        groups = payload.get("groups") or []
        roots = payload.get("roots") or []
        w4 = []
        for src in payload["words"]:
            obj = {k: (list(v) if isinstance(v, list) else v) for k, v in defaults.items()}
            obj.update(src)
            if isinstance(obj.get("part"), int):
                obj["part"] = parts[obj["part"]]
            if isinstance(obj.get("group"), int):
                obj["group"] = groups[obj["group"]]
            if isinstance(obj.get("root"), int):
                obj["root"] = roots[obj["root"]]
            w4.append(obj)
    else:
        w4 = parse_js_json(WORDS_JS, "WORDS_DATA = ")
    c6_compact = parse_js_json(CET6_JS, "window.CET6_DATA_COMPACT = ")
    c6 = c6_compact["words"]

    w4_set = {w["word"].strip().lower() for w in w4 if w.get("word")}
    c6_set = {w["word"].strip().lower() for w in c6 if w.get("word")}
    union = w4_set | c6_set
    delta_eff = {
        w["word"].strip().lower()
        for w in c6
        if w.get("word") and w["word"].strip().lower() not in w4_set and not w.get("isBasic", False)
    }

    wb_pos: dict[str, set[str]] = defaultdict(set)
    for item in w4:
        lw = item["word"].strip().lower()
        wb_pos[lw].update(map_wordbank_pos(item.get("pos", "")))
    for item in c6:
        lw = item["word"].strip().lower()
        wb_pos[lw].update(map_wordbank_pos(item.get("pos", "")))

    return union, w4_set, c6_set, delta_eff, wb_pos


def load_ecdict_freq() -> dict[str, int]:
    """Return effective frequency rank (lower positive = more common)."""
    freq: dict[str, int] = {}
    if not ECDICT_CSV.exists():
        print(f"[warn] ECDICT not found at {ECDICT_CSV}; ranking without frq")
        return freq
    with open(ECDICT_CSV, "r", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        for row in reader:
            w = (row.get("word") or "").strip().lower()
            if not w:
                continue
            try:
                frq = int(row.get("frq") or 0)
            except ValueError:
                frq = 0
            try:
                bnc = int(row.get("bnc") or 0)
            except ValueError:
                bnc = 0
            if frq > 0:
                eff = frq
            elif bnc > 0:
                eff = bnc + 1000  # slight preference for frq over bnc-only
            else:
                eff = 0
            if eff > 0 and (w not in freq or eff < freq[w]):
                freq[w] = eff
    print(f"[ecdict] Loaded frequency ranks for {len(freq):,} words")
    return freq


def is_simple_inflection(a: str, b: str) -> bool:
    """Reject trivial inflectional pairs if they ever appear as derivation."""
    if a == b:
        return True
    s, l = (a, b) if len(a) < len(b) else (b, a)
    if l in (s + "s", s + "es", s + "d", s + "ed"):
        return True
    if s.endswith("y") and l in (s[:-1] + "ies", s[:-1] + "ied"):
        return True
    if len(l) == len(s) + 3 and l == s + s[-1] + "ed":
        return True
    return False


def parse_oewn(gz_path: pathlib.Path, union: set[str]):
    """
    Streaming parse of OEWN 2024 XML (memory-light, ~4-6s total):
      Read Synsets (filter jargon, gather POS) + build
      sense_id -> (lemma, pos, synset_id, is_lowercase)
      and record SenseRelation edges (antonym, derivation, similar).
    """
    sense_info: dict[str, tuple[str, str, str, bool]] = {}
    # synset_id -> (pos, is_jargon)
    synset_meta: dict[str, tuple[str, bool]] = {}
    synset_lemmas: dict[str, list[tuple[str, str, bool]]] = defaultdict(list)
    word_senses: dict[str, list[tuple[str, str, str, int]]] = defaultdict(list)
    # raw edges: list of (src_sense_id, rel_type, tgt_sense_id)
    raw_edges: list[tuple[str, str, str]] = []
    # map entry_id -> lemma for fast reference (if needed)
    n_entries = 0
    n_synsets = 0

    print(f"[oewn] Streaming {gz_path} ...")
    with gzip.open(gz_path, "rb") as f:
        for event, elem in ET.iterparse(f, events=("end",)):
            tag = elem.tag
            if tag == "LexicalEntry":
                n_entries += 1
                lemma_el = elem.find("Lemma")
                if lemma_el is not None:
                    wf = lemma_el.get("writtenForm", "")
                    pos = lemma_el.get("partOfSpeech", "")
                    lw = wf.lower()
                    is_lc = (wf == lw) and bool(BARE_WORD_RE.match(lw))
                    # Track sense index per (lemma, canon_pos) — OEWN preserves SemCor frequency order
                    pos_sense_counter: dict[str, int] = defaultdict(int)
                    for s_el in elem.findall("Sense"):
                        sid = s_el.get("id", "")
                        syn_id = s_el.get("synset", "")
                        if not sid or not syn_id:
                            continue
                        cpos = canonical_wn_pos(pos)
                        sidx = pos_sense_counter[cpos]
                        pos_sense_counter[cpos] += 1
                        sense_info[sid] = (lw, pos, syn_id, is_lc)
                        if is_lc:
                            synset_lemmas[syn_id].append((lw, pos, lw in union))
                            if lw in union:
                                word_senses[lw].append((sid, pos, syn_id, sidx))
                        for sr in s_el.findall("SenseRelation"):
                            rtype = sr.get("relType", "")
                            if rtype in ("antonym", "derivation", "similar"):
                                tgt = sr.get("target", "")
                                if tgt:
                                    # Keep edge if src is in union (we also collect reverse when tgt is in union!)
                                    raw_edges.append((sid, rtype, tgt))
                elem.clear()
            elif tag == "Synset":
                n_synsets += 1
                syn_id = elem.get("id", "")
                pos = elem.get("partOfSpeech", "")
                defn_el = elem.find("Definition")
                defn = defn_el.text or "" if defn_el is not None else ""
                is_jargon = bool(JARGON_DEF_RE.search(defn))
                # Also skip overly obscure taxonomy lexfiles
                lexfile = elem.get("lexfile", "")
                if lexfile in ("noun.plant", "noun.animal") and JARGON_DEF_RE.search(defn):
                    is_jargon = True
                synset_meta[syn_id] = (pos, is_jargon)
                elem.clear()

    print(
        f"[oewn] Parsed {n_entries:,} entries, {n_synsets:,} synsets, "
        f"{len(sense_info):,} senses, {len(word_senses):,}/{len(union):,} union words matched"
    )
    return sense_info, synset_meta, synset_lemmas, word_senses, raw_edges


def build_relations():
    gz_path = ensure_oewn_cached()
    union, w4_set, c6_set, delta_eff, wb_pos = load_wordbanks()
    freq = load_ecdict_freq()
    sense_info, synset_meta, synset_lemmas, word_senses, raw_edges = parse_oewn(gz_path, union)

    # Pre-build bidirectional adjacency strictly involving union words
    ant_cands: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    deriv_cands: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    similar_cands: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))

    for src_id, rtype, tgt_id in raw_edges:
        s_info = sense_info.get(src_id)
        t_info = sense_info.get(tgt_id)
        if not s_info or not t_info:
            continue
        sw, spos, ssyn, s_lc = s_info
        tw, tpos, tsyn, t_lc = t_info
        if not (s_lc and t_lc) or sw == tw:
            continue
        s_in = sw in union
        t_in = tw in union
        if not (s_in or t_in):
            continue
        # Skip jargon synsets
        s_meta = synset_meta.get(ssyn)
        t_meta = synset_meta.get(tsyn)
        if (s_meta and s_meta[1]) or (t_meta and t_meta[1]):
            continue

        if rtype == "antonym":
            if s_in:
                ant_cands[sw][tw].add(tpos)
            if t_in:
                ant_cands[tw][sw].add(spos)
        elif rtype == "derivation":
            if s_in:
                deriv_cands[sw][tw].add(tpos)
            if t_in:
                deriv_cands[tw][sw].add(spos)
        elif rtype == "similar":
            # Only use similar between adjectives when strictly in-bank
            if spos in ("a", "s") and tpos in ("a", "s"):
                if s_in and t_in:
                    similar_cands[sw][tw].add(tpos)
                if t_in and s_in:
                    similar_cands[tw][sw].add(spos)

    def frq_score(w: str) -> int:
        f = freq.get(w, 0)
        return f if f > 0 else 999999

    def is_acceptable_out_of_bank(w: str, rel: str) -> bool:
        """For out-of-bank words, require common ECDICT frequency so zero jargon leaks."""
        f = freq.get(w, 0)
        if f <= 0:
            return False
        if rel == "synonym":
            return f <= 12000
        if rel == "antonym":
            return f <= 20000
        if rel == "derivation":
            return f <= 25000
        return False

    def shared_prefix_len(a: str, b: str) -> int:
        n = min(len(a), len(b))
        i = 0
        while i < n and a[i] == b[i]:
            i += 1
        return i

    relations: dict[str, dict] = {}
    stats = Counter()

    for word in sorted(union):
        senses = word_senses.get(word, [])
        wn_pos_set = {canonical_wn_pos(p) for _, p, _, _ in senses}
        preferred_pos = wb_pos.get(word, set()) or wn_pos_set
        preferred_canon = {canonical_wn_pos(p) for p in preferred_pos}

        # --- Synonyms: same-synset members first, prioritizing primary senses ---
        syn_pool: dict[str, tuple[bool, bool, int, int, int]] = {}
        # value: (not same_pos, not in_bank, sense_bucket, source_tier, frq)
        for sid, pos, syn_id, sidx in senses:
            meta = synset_meta.get(syn_id)
            if meta and meta[1]:
                continue  # skip jargon synset
            c_pos = canonical_wn_pos(pos)
            same_pos_sense = c_pos in preferred_canon if preferred_canon else True
            sense_bucket = 0 if sidx <= 1 else (1 if sidx <= 3 else 2)
            for cand, cand_pos, cand_in in synset_lemmas.get(syn_id, []):
                if cand == word:
                    continue
                if not cand_in and not is_acceptable_out_of_bank(cand, "synonym"):
                    continue
                if is_simple_inflection(word, cand):
                    continue
                if cand in deriv_cands.get(word, {}):
                    continue
                c_same_pos = (canonical_wn_pos(cand_pos) in preferred_canon) if preferred_canon else same_pos_sense
                key = (not c_same_pos, not cand_in, sense_bucket, 0, frq_score(cand))
                if cand not in syn_pool or key < syn_pool[cand]:
                    syn_pool[cand] = key

        # Count high-quality in-bank synset synonyms
        in_bank_syn_count = sum(1 for v in syn_pool.values() if not v[1])
        # For adjectives, supplement with strictly in-bank `similar` edges if fewer than 3
        if in_bank_syn_count < 3 and word in similar_cands:
            for cand, c_poses in similar_cands[word].items():
                if cand in syn_pool or cand == word:
                    continue
                if is_simple_inflection(word, cand) or cand in deriv_cands.get(word, {}):
                    continue
                if cand in ant_cands.get(word, {}):
                    continue
                c_same_pos = any(canonical_wn_pos(cp) in preferred_canon for cp in c_poses) if preferred_canon else True
                syn_pool[cand] = (not c_same_pos, False, 1, 1, frq_score(cand))

        # Remove any antonym overlap from synonyms just in case
        word_ants_all = set(ant_cands.get(word, {}).keys())
        ranked_syns = [
            w for w, _ in sorted(syn_pool.items(), key=lambda kv: (kv[1], kv[0]))
            if w not in word_ants_all
        ][:MAX_SYNONYMS]

        # --- Antonyms: strictly WN curated antonym edges, bidirectional ---
        ant_pool: dict[str, tuple[bool, bool, int]] = {}
        for cand, c_poses in ant_cands.get(word, {}).items():
            if cand == word:
                continue
            cand_in = cand in union
            if not cand_in and not is_acceptable_out_of_bank(cand, "antonym"):
                continue
            c_same_pos = any(canonical_wn_pos(cp) in preferred_canon for cp in c_poses) if preferred_canon else True
            ant_pool[cand] = (not c_same_pos, not cand_in, frq_score(cand))
        ranked_ants = [
            w for w, _ in sorted(ant_pool.items(), key=lambda kv: (kv[1], kv[0]))
        ][:MAX_ANTONYMS]

        # --- Derivatives: strictly WN curated derivation edges, bidirectional ---
        deriv_pool: dict[str, tuple[bool, int]] = {}
        for cand, c_poses in deriv_cands.get(word, {}).items():
            if cand == word or is_simple_inflection(word, cand):
                continue
            cand_in = cand in union
            if not cand_in and not is_acceptable_out_of_bank(cand, "derivation"):
                continue
            deriv_pool[cand] = (not cand_in, frq_score(cand))
        ranked_derivs = [
            w for w, _ in sorted(deriv_pool.items(), key=lambda kv: (kv[1], kv[0]))
        ][:MAX_DERIVATIVES]

        # --- Base candidates for morphology inheritance ---
        base_pool: list[tuple[tuple, dict]] = []
        word_is_derived_pos = any(
            word.endswith(suf)
            for suf in (
                "tion", "sion", "ation", "ition", "ment", "ness", "ity", "ty",
                "ance", "ence", "ancy", "ency", "al", "ial", "ical", "ic",
                "ive", "ative", "ous", "ious", "eous", "able", "ible", "ful",
                "less", "ize", "ise", "ify", "ly", "er", "or", "ist", "ism",
                "ship", "hood", "dom", "age", "ure", "ery", "ary", "ory", "y",
                "ing", "ed", "ant", "ent",
            )
        )
        for cand, c_poses in deriv_cands.get(word, {}).items():
            if cand == word or is_simple_inflection(word, cand):
                continue
            cand_in = cand in union
            if not cand_in:
                continue
            # Allow strictly shorter OR stem-replacing same-length (e.g. anonymous->anonymity, shake->shaky)
            plen = shared_prefix_len(word, cand)
            min_prefix = max(3, min(len(word), len(cand)) - 3)
            if plen < min_prefix:
                continue
            if len(cand) > len(word):
                continue
            if len(cand) == len(word) and not word_is_derived_pos:
                continue
            best_pos = min(
                (canonical_wn_pos(p) for p in c_poses),
                key=lambda p: POS_PRIORITY_FOR_BASE.get(p, 9),
                default="",
            )
            # Prefer strictly shorter base over same-length
            len_penalty = 0 if len(cand) < len(word) else 1
            # Reject derived-looking noun/adj as base of simpler verb/adj
            cand_ends_heavy = cand.endswith(("tion", "sion", "ment", "ness", "ity", "ing", "ed", "ly"))
            score = (
                1 if cand_ends_heavy else 0,
                len_penalty,
                POS_PRIORITY_FOR_BASE.get(best_pos, 9),
                len(cand),
                frq_score(cand),
                cand,
            )
            base_pool.append((score, {"word": cand, "pos": best_pos, "in_bank": True}))
        base_candidates = [item for _, item in sorted(base_pool, key=lambda x: x[0])[:MAX_BASE_CANDS]]

        relations[word] = {
            "synonyms": ranked_syns,
            "antonyms": ranked_ants,
            "derivatives": ranked_derivs,
            "base_candidates": base_candidates,
            "pos": sorted(wn_pos_set),
        }

        if ranked_syns:
            stats["union_syn"] += 1
            if word in delta_eff:
                stats["delta_syn"] += 1
        if ranked_ants:
            stats["union_ant"] += 1
            if word in delta_eff:
                stats["delta_ant"] += 1
        if ranked_derivs:
            stats["union_deriv"] += 1
            if word in delta_eff:
                stats["delta_deriv"] += 1
        if base_candidates:
            stats["union_base"] += 1
            if word in delta_eff:
                stats["delta_base"] += 1
        if senses:
            stats["union_matched"] += 1

    # Self-checks: 0 self-refs, 0 duplicates, 0 syn/ant overlap
    self_refs = 0
    dups = 0
    syn_ant_overlap = 0
    out_of_bank_syns = 0
    total_syns = 0
    for w, entry in relations.items():
        for fld in ("synonyms", "antonyms", "derivatives"):
            lst = entry[fld]
            if w in lst:
                self_refs += 1
            if len(lst) != len(set(lst)):
                dups += 1
        if set(entry["synonyms"]) & set(entry["antonyms"]):
            syn_ant_overlap += 1
        for s in entry["synonyms"]:
            total_syns += 1
            if s not in union:
                out_of_bank_syns += 1

    assert self_refs == 0, f"Found {self_refs} self-refs!"
    assert dups == 0, f"Found {dups} duplicates!"
    assert syn_ant_overlap == 0, f"Found {syn_ant_overlap} syn/ant overlaps!"

    out_payload = {
        "meta": {
            "source": "Open English WordNet 2024 (CC-BY-4.0)",
            "source_url": OEWN_URL,
            "union_size": len(union),
            "delta_eff_size": len(delta_eff),
            "union_matched": stats["union_matched"],
            "coverage_union": {
                "synonyms": stats["union_syn"],
                "antonyms": stats["union_ant"],
                "derivatives": stats["union_deriv"],
                "base_candidates": stats["union_base"],
            },
            "coverage_delta_eff": {
                "synonyms": stats["delta_syn"],
                "antonyms": stats["delta_ant"],
                "derivatives": stats["delta_deriv"],
                "base_candidates": stats["delta_base"],
            },
            "in_bank_synonym_ratio": round(1 - out_of_bank_syns / max(1, total_syns), 4),
            "checks": {
                "self_refs": self_refs,
                "duplicates": dups,
                "syn_ant_overlap": syn_ant_overlap,
            },
        },
        "relations": relations,
    }

    OUT_JSON.write_text(json.dumps(out_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[done] Wrote {OUT_JSON} ({OUT_JSON.stat().st_size:,} bytes)")
    print(f"  Union ({len(union)}): matched={stats['union_matched']}, "
          f"syn={stats['union_syn']} ({stats['union_syn']/len(union)*100:.1f}%), "
          f"ant={stats['union_ant']} ({stats['union_ant']/len(union)*100:.1f}%), "
          f"deriv={stats['union_deriv']} ({stats['union_deriv']/len(union)*100:.1f}%), "
          f"base={stats['union_base']} ({stats['union_base']/len(union)*100:.1f}%)")
    nd = len(delta_eff)
    print(f"  Delta_eff ({nd}): "
          f"syn={stats['delta_syn']} ({stats['delta_syn']/nd*100:.1f}%), "
          f"ant={stats['delta_ant']} ({stats['delta_ant']/nd*100:.1f}%), "
          f"deriv={stats['delta_deriv']} ({stats['delta_deriv']/nd*100:.1f}%), "
          f"base={stats['delta_base']} ({stats['delta_base']/nd*100:.1f}%)")
    print(f"  In-bank synonym ratio: {out_payload['meta']['in_bank_synonym_ratio']*100:.1f}%")
    print(f"  Checks: self_refs={self_refs}, duplicates={dups}, syn_ant_overlap={syn_ant_overlap}")

    # Random 15-item sample from delta_eff with at least one relation
    rng = random.Random(42)
    sample_pool = [
        w for w in sorted(delta_eff)
        if relations[w]["synonyms"] or relations[w]["antonyms"] or relations[w]["derivatives"]
    ]
    print("\n--- Random 15-item sample (delta_eff) ---")
    for w in rng.sample(sample_pool, min(15, len(sample_pool))):
        r = relations[w]
        print(f"  {w}: syn={r['synonyms']} ant={r['antonyms']} deriv={r['derivatives']} base={[b['word'] for b in r['base_candidates']]}")


if __name__ == "__main__":
    build_relations()
