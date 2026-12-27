#!/usr/bin/env python3
"""Audit root/group/etymology quality across words_data.js and cet6_words_data.js.

Writes root_audit_report.json and prints a concise PASS/FAIL summary.
Exit code: 0 if all hard gates pass, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random
import re
import sys
from collections import Counter
from typing import Any

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
CET4_FILE = ROOT_DIR / "words_data.js"
CET6_FILE = ROOT_DIR / "cet6_words_data.js"
REPORT_FILE = ROOT_DIR / "root_audit_report.json"

BOILERPLATE_PHRASE = "由原始生活画面逐步沉淀出抽象稳定的核心语义"
EXPECTED_CET4_COUNT = 3137

GARBLE_PATTERNS: list[tuple[str, str]] = [
    ("一是", r"一是"),
    ("0 me", r"0\s*me"),
    ("sepante", r"sepante"),
    ("kight", r"kight"),
    ("closg", r"closg"),
    ("tome-,tort", r"tome-,tort"),
    ("刁", r"刁"),
    ("潲", r"潲"),
    ("鹐", r"鹐"),
    ("鹍", r"鹍"),
    ("•i-", r"•i-"),
    ("•ol-", r"•ol-"),
    ("№", r"№"),
    ("ß", r"ß"),
    ("牛种族", r"牛种族"),
    ("高，感", r"高，感"),
    ("蚁，仃", r"蚁，仃"),
    ("尾，", r"尾，"),
    ("火轻", r"火轻"),
    ("产昔", r"产昔"),
    ("OI'I", r"OI'I"),
    ("leading_raw_eq", r"^[【\s]*="),
    ("letter_bucket", r"大纲字母"),
]
GARBLE_RE = re.compile("|".join(f"(?:{p})" for _, p in GARBLE_PATTERNS))

KNOWN_OCR_TYPOS = [
    "aceerd",
    "acqtllre",
    "comprlse",
    "processton",
    "stlbmission",
]

# Known valid English words that match broad l[bcfgkmpqvwxz] OCR heuristics
VALID_L_CONS_WORDS = {
    "ailment",
    "album",
    "algebra",
    "almighty",
    "alphabet",
    "balcony",
    "behalf",
    "bulb",
    "bulge",
    "bulk",
    "calcium",
    "calculus",
    "calm",
    "chalk",
    "culminate",
    "culmination",
    "derailment",
    "dissolve",
    "elbow",
    "evolve",
    "film",
    "folk",
    "folklore",
    "fulfil",
    "fulfill",
    "golf",
    "gulf",
    "half",
    "halve",
    "helmet",
    "help",
    "helpful",
    "helpless",
    "indulge",
    "indulgence",
    "indulgent",
    "installment",
    "involve",
    "malpractice",
    "milk",
    "milky",
    "overwhelm",
    "overwhelming",
    "palm",
    "pilgrim",
    "pilgrimage",
    "pulp",
    "realm",
    "resolve",
    "revolve",
    "salmon",
    "salvage",
    "salvation",
    "sculpt",
    "sculpture",
    "self",
    "selfish",
    "shelf",
    "silk",
    "silver",
    "skillful",
    "solvable",
    "solve",
    "stalk",
    "sulfur",
    "sulphur",
    "talk",
    "twelve",
    "valve",
    "velvet",
    "volcano",
    "vulgar",
    "walk",
    "welfare",
    "wilful",
    "wolf",
    "yolk",
}

VALID_SHORT_WORDS = {
    "a",
    "am",
    "an",
    "as",
    "at",
    "be",
    "by",
    "do",
    "go",
    "he",
    "if",
    "in",
    "is",
    "it",
    "me",
    "my",
    "no",
    "of",
    "on",
    "or",
    "ox",
    "so",
    "to",
    "up",
    "us",
    "we",
}

PREFIX_FALSE_POSITIVE_RULES: list[tuple[str, list[str]]] = [
    ("re-", ["rectification", "recorder", "rectify"]),
    ("de-", ["decimal", "deadlock", "delicacy"]),
    ("in-", ["increase", "inaugurate", "indigenous"]),
    ("ab-", ["abide", "abundant"]),
]


def load_words_data(path: pathlib.Path) -> tuple[list[dict[str, Any]], str]:
    txt = path.read_text(encoding="utf-8")
    m_compact = re.search(r"WORDS_DATA_COMPACT\s*=\s*(\{)", txt)
    if m_compact:
        payload, _ = json.JSONDecoder().raw_decode(txt, m_compact.start(1))
        defaults = payload.get("defaults") or {}
        parts = payload.get("parts") or []
        groups = payload.get("groups") or []
        roots = payload.get("roots") or []
        out: list[dict[str, Any]] = []
        for src in payload["words"]:
            obj = {k: (list(v) if isinstance(v, list) else v) for k, v in defaults.items()}
            obj.update(src)
            if isinstance(obj.get("part"), int):
                obj["part"] = parts[obj["part"]]
            if isinstance(obj.get("group"), int):
                obj["group"] = groups[obj["group"]]
            if isinstance(obj.get("root"), int):
                obj["root"] = roots[obj["root"]]
            out.append(obj)
        return out, txt
    m = re.search(r"WORDS_DATA\s*=\s*(\[)", txt)
    if not m:
        raise ValueError(f"Could not find WORDS_DATA array in {path}")
    data, _ = json.JSONDecoder().raw_decode(txt, m.start(1))
    if not isinstance(data, list):
        raise ValueError(f"WORDS_DATA in {path} is not a list")
    return data, txt


def load_cet6_packs(path: pathlib.Path) -> tuple[dict[str, dict[str, Any]], str]:
    txt = path.read_text(encoding="utf-8")
    m_compact = re.search(r"window\.CET6_DATA_COMPACT\s*=\s*(\{)", txt)
    if m_compact:
        compact, _ = json.JSONDecoder().raw_decode(txt, m_compact.start(1))
        defaults = compact.get("defaults") or {}
        words_pool = compact.get("words") or []
        expanded_pool = []
        for src in words_pool:
            w = dict(defaults)
            w.update(src)
            for lf in ("derivatives", "confusables", "examRefs", "synonyms", "antonyms"):
                w[lf] = list(w.get(lf) or [])
            expanded_pool.append(w)
        packs: dict[str, dict[str, Any]] = {}
        for pid, pmeta in (compact.get("packs") or {}).items():
            packs[pid] = {
                "id": pmeta["id"],
                "name": pmeta["name"],
                "track": pmeta.get("track", "cet6"),
                "isTotal": bool(pmeta.get("isTotal", False)),
                "words": [expanded_pool[i] for i in pmeta["ids"]],
            }
        return packs, txt

    m = re.search(r"window\.CET6_VOCABULARY_PACKS\s*=\s*(\{)", txt)
    if not m:
        raise ValueError(f"Could not find window.CET6_VOCABULARY_PACKS in {path}")
    data, _ = json.JSONDecoder().raw_decode(txt, m.start(1))
    if not isinstance(data, dict):
        raise ValueError(f"CET6_VOCABULARY_PACKS in {path} is not a dict")
    return data, txt


def is_prefix_group(group: str, prefix: str) -> bool:
    """Return True if group label classifies a word into the given prefix bucket."""
    if not group:
        return False
    stem = prefix.rstrip("-")
    # Matches labels like:
    #   【re- 返回/一再家族】
    #   【81. re- / de- ...】
    #   【81. re- 再次/返回】
    #   【in- / im- 向内/否定家族】
    #   【前缀 re- ...】
    # Avoid matching roots like 【rect / reg ...】 or 【cre ...】
    pat = re.compile(rf"(?:^|[【\s/·\d\.])({re.escape(stem)}-)($|[\s/·\],】])", re.I)
    return bool(pat.search(group))


def find_garble_matches(text: str) -> list[str]:
    if not text:
        return []
    hits = []
    for label, pat in GARBLE_PATTERNS:
        if re.search(pat, text):
            hits.append(label)
    return hits


def scan_suspicious_headwords(words: list[dict[str, Any]]) -> dict[str, list[str]]:
    hits: dict[str, list[str]] = {
        "qtl": [],
        "sston": [],
        "tll": [],
        "acee": [],
        "ii_or_lll": [],
        "leading_l_cons": [],
        "l_cons_non_whitelist": [],
        "rl_or_vlv_or_slb": [],
        "no_vowel_3let": [],
        "suspicious_short_fragment": [],
        "non_alpha_or_digit": [],
    }
    for entry in words:
        w = (entry.get("word") or "").strip()
        wl = w.lower()
        if re.search(r"qtl", wl):
            hits["qtl"].append(w)
        if re.search(r"sston", wl):
            hits["sston"].append(w)
        if re.search(r"tll", wl):
            hits["tll"].append(w)
        if re.search(r"acee", wl):
            hits["acee"].append(w)
        if re.search(r"ii|lll", wl):
            hits["ii_or_lll"].append(w)
        if re.search(r"^l[^aeiouy]", wl):
            hits["leading_l_cons"].append(w)
        if re.search(r"l[bcfgkmpqvwxz]", wl) and wl not in VALID_L_CONS_WORDS:
            hits["l_cons_non_whitelist"].append(w)
        if re.search(r"rlse|vlv|slb", wl):
            hits["rl_or_vlv_or_slb"].append(w)
        if len(wl) == 3 and not re.search(r"[aeiouy]", wl):
            hits["no_vowel_3let"].append(w)
        if 1 <= len(wl) <= 2 and wl not in VALID_SHORT_WORDS:
            hits["suspicious_short_fragment"].append(w)
        if re.search(r"[^a-zA-Z\s\-']", w):
            hits["non_alpha_or_digit"].append(w)
    return {k: sorted(set(v)) for k, v in hits.items()}


def pack_metrics(words: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(words)
    with_analysis = sum(1 for w in words if (w.get("analysis") or "").strip())
    with_root = sum(1 for w in words if (w.get("root") or "").strip())
    with_group = sum(1 for w in words if (w.get("group") or "").strip())
    unique_groups = sorted({(w.get("group") or "").strip() for w in words if (w.get("group") or "").strip()})
    ungrouped = sum(1 for w in words if "未归族" in (w.get("group") or ""))
    analysis_types = Counter((w.get("analysis_type") or "").strip() or "(empty)" for w in words)
    mnemonic_types = Counter((w.get("mnemonic_type") or "").strip() or "(empty)" for w in words)
    return {
        "total": total,
        "unique_groups": len(unique_groups),
        "ungrouped_count": ungrouped,
        "with_group": with_group,
        "with_group_pct": round(100.0 * with_group / total, 2) if total else 0.0,
        "with_root": with_root,
        "with_root_pct": round(100.0 * with_root / total, 2) if total else 0.0,
        "with_analysis": with_analysis,
        "analysis_coverage_pct": round(100.0 * with_analysis / total, 2) if total else 0.0,
        "analysis_type_distribution": dict(analysis_types.most_common()),
        "mnemonic_type_distribution": dict(mnemonic_types.most_common()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit CET-4/CET-6 root & etymology quality.")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for 30-sample draw.")
    parser.add_argument("--samples", type=int, default=30, help="Number of 派生/构词 samples to emit.")
    parser.add_argument("--report", type=pathlib.Path, default=REPORT_FILE, help="Output JSON report path.")
    args = parser.parse_args()

    seed = args.seed if args.seed is not None else random.randint(1, 10_000_000)
    rng = random.Random(seed)

    cet4_words, cet4_raw = load_words_data(CET4_FILE)
    cet6_packs, cet6_raw = load_cet6_packs(CET6_FILE)
    cet6_all = cet6_packs["cet6_all"]["words"]
    cet6_by_word = {(w.get("word") or "").strip().lower(): w for w in cet6_all}
    cet4_by_word = {(w.get("word") or "").strip().lower(): w for w in cet4_words}

    # 1. CET-4 count + boilerplate checks
    cet4_count = len(cet4_words)
    cet4_count_ok = cet4_count == EXPECTED_CET4_COUNT
    cet4_bp = sorted(w["word"] for w in cet4_words if BOILERPLATE_PHRASE in (w.get("analysis") or ""))
    cet6_bp = sorted(w["word"] for w in cet6_all if BOILERPLATE_PHRASE in (w.get("analysis") or ""))
    cet6_bp_by_pack = {
        pid: sum(1 for w in p["words"] if BOILERPLATE_PHRASE in (w.get("analysis") or ""))
        for pid, p in cet6_packs.items()
    }

    # 2. OCR-garbled group / root checks
    cet4_garbled_groups: dict[str, dict[str, Any]] = {}
    for w in cet4_words:
        g = w.get("group") or ""
        matches = find_garble_matches(g)
        if matches:
            rec = cet4_garbled_groups.setdefault(g, {"rules": matches, "count": 0, "examples": []})
            rec["count"] += 1
            if len(rec["examples"]) < 5:
                rec["examples"].append(w["word"])

    cet6_garbled_groups: dict[str, dict[str, Any]] = {}
    cet6_garbled_roots: dict[str, dict[str, Any]] = {}
    for w in cet6_all:
        g = w.get("group") or ""
        gm = find_garble_matches(g)
        if gm:
            rec = cet6_garbled_groups.setdefault(g, {"rules": gm, "count": 0, "examples": []})
            rec["count"] += 1
            if len(rec["examples"]) < 5:
                rec["examples"].append(w["word"])
        r = w.get("root") or ""
        rm = find_garble_matches(r)
        if rm:
            rec = cet6_garbled_roots.setdefault(r, {"rules": rm, "count": 0, "examples": []})
            rec["count"] += 1
            if len(rec["examples"]) < 5:
                rec["examples"].append(w["word"])

    # 3. Known OCR typo headwords + suspicious pattern scan
    known_typos_present = sorted(
        w["word"] for w in cet6_all if (w.get("word") or "").strip().lower() in KNOWN_OCR_TYPOS
    )
    suspicious_headwords = scan_suspicious_headwords(cet6_all)
    suspicious_nonempty = {k: v for k, v in suspicious_headwords.items() if v}
    suspicious_union = sorted({w for vs in suspicious_nonempty.values() for w in vs})

    # 4. Prefix-fallback false positives
    prefix_fp_results: list[dict[str, Any]] = []
    for prefix, target_words in PREFIX_FALSE_POSITIVE_RULES:
        for tw in target_words:
            entry = cet6_by_word.get(tw)
            grp = (entry.get("group") or "") if entry else ""
            bad = bool(entry and is_prefix_group(grp, prefix))
            prefix_fp_results.append(
                {
                    "word": tw,
                    "forbidden_prefix": prefix,
                    "present_in_cet6_all": entry is not None,
                    "group": grp,
                    "root": (entry.get("root") or "") if entry else "",
                    "is_false_positive": bad,
                }
            )
    prefix_fp_failures = [r for r in prefix_fp_results if r["is_false_positive"]]

    # 5. cet6_polysemy analysis coverage == 100%
    poly_words = cet6_packs["cet6_polysemy"]["words"]
    poly_missing = sorted(w["word"] for w in poly_words if not (w.get("analysis") or "").strip())
    poly_pct = round(100.0 * (len(poly_words) - len(poly_missing)) / len(poly_words), 2) if poly_words else 0.0

    # 6. Top-level localStorage side effects check
    cet6_has_localstorage = "localStorage" in cet6_raw

    # 7. Pack metrics
    cet4_metrics = pack_metrics(cet4_words)
    pack_stats = {pid: pack_metrics(p["words"]) for pid, p in cet6_packs.items()}
    unique_cet6_groups = sorted({(w.get("group") or "").strip() for w in cet6_all if (w.get("group") or "").strip()})

    # 8. Random sample of 派生 / 构词 entries in cet6_all
    # Prefer entries not copied verbatim from CET-4 (newly generated / CET-6 specific)
    delta_words_set = {(w.get("word") or "").strip().lower() for w in cet6_packs["cet6_delta"]["words"]}
    xwd_words_set = {(w.get("word") or "").strip().lower() for w in cet6_packs["cet6_xwd_roots"]["words"]}
    candidate_pool: list[dict[str, Any]] = []
    fallback_pool: list[dict[str, Any]] = []
    for w in cet6_all:
        atype = (w.get("analysis_type") or "").strip()
        analysis = (w.get("analysis") or "").strip()
        if not analysis or atype not in {"派生", "构词"}:
            continue
        wl = (w.get("word") or "").strip().lower()
        c4 = cet4_by_word.get(wl)
        is_new_or_changed = (c4 is None) or ((c4.get("analysis") or "").strip() != analysis)
        item = {
            "word": w["word"],
            "pos": w.get("pos", ""),
            "meaning": (w.get("meaning") or "")[:90],
            "group": w.get("group", ""),
            "root": w.get("root", ""),
            "analysis_type": atype,
            "mnemonic_type": w.get("mnemonic_type", ""),
            "analysis": analysis,
            "in_delta": wl in delta_words_set,
            "in_xwd": wl in xwd_words_set,
            "is_new_or_changed": is_new_or_changed,
        }
        if is_new_or_changed:
            candidate_pool.append(item)
        else:
            fallback_pool.append(item)

    pool_for_draw = candidate_pool if len(candidate_pool) >= args.samples else (candidate_pool + fallback_pool)
    sample_count = min(args.samples, len(pool_for_draw))
    samples = rng.sample(pool_for_draw, sample_count) if sample_count else []

    # New hard gates: zero mechanical middle-clause fluff, zero hollow prefix boilerplate, zero bare root-only entries
    middle_fluff_re = re.compile(
        r"->\s*(?:"
        r"沿着“[^”]*”的方向去实施“[^”]*”这一核心动作|"
        r"从“[^”]*”这一原始画面逐步引申演变为现代通用语义|"
        r"把“[^”]*”与“[^”]*”两个直观意象拼合联结起来|"
        r"实施“[^”]*”这一行为后所形成的过程或结果|"
        r"由“[^”]*”与“[^”]*”共同凝结而成的具体事物或概念|"
        r"带有“[^”]*”相关属性、特征或倾向的|"
        r"呈现“[^”]*”所勾勒出的核心特征|"
        r"推动事物进入或呈现出“[^”]*”的状态|"
        r"呈现出“[^”]*”的抽象性质或状态|"
        r"专门从事或承担“[^”]*”角色的人或主体|"
        r"具备能够被“[^”]*”或值得“[^”]*”的特质|"
        r"承载或体现“[^”]*”特征的实体或概念|"
        r"由“[^”]*”这一核心意象引申拓展出具体词义|"
        r"以“[^”]*”的方式或状态表现出来|"
        r"专门用来完成“[^”]*”功能的器具或装置"
        r")\s*->"
    )
    hollow_prefix_re = re.compile(r"含前缀\s+[^，,]+，结合词干演变而来")
    bare_root_re = re.compile(r"^词根\s+[^（]+（[^）]+）(?:\s*->\s*[^。]+)?。$")
    cet4_mid_fluff = [w["word"] for w in cet4_words if middle_fluff_re.search(w.get("analysis") or "")]
    cet6_mid_fluff = [w["word"] for w in cet6_by_word.values() if middle_fluff_re.search(w.get("analysis") or "")]
    cet6_hollow_pre = [w["word"] for w in cet6_by_word.values() if hollow_prefix_re.search(w.get("analysis") or "")]
    cet6_bare_root = [w["word"] for w in cet6_by_word.values() if bare_root_re.match((w.get("analysis") or "").strip())]

    # P0 OCR / paren / IPA-leak / merged-headword anti-regression hard gates
    def _has_unmatched_parens(s: str) -> bool:
        return s.count("(") != s.count(")") or s.count("（") != s.count("）") or s.count("〔") != s.count("〕")

    ipa_leak_re = re.compile(
        r"厂\s*[a-zA-Z0]|吓\s*t|巾\s*l\)|陋\s*p/|用田\s*p|刀田\s*[dI]|夷《|"
        r"ide010|0\s*rrla|bjalant|meubelalz|dsepedarz|sm\s*0\s*asan|d3ens|Oet1k|retraspekt|prokslmet|skeptlk|saoba|ftema"
    )
    merged_hw_re = re.compile(
        r"colonel\s+Tk|encyclop\(a\)edia|appal\(l\)\s+p\s*/|ce\s+n\s+s\s+。\s+r|logistic\(al\)；"
    )
    cet6_unm_mean = [w["word"] for w in cet6_by_word.values() if _has_unmatched_parens(str(w.get("meaning") or ""))]
    cet6_unm_ana = [w["word"] for w in cet6_by_word.values() if _has_unmatched_parens(str(w.get("analysis") or ""))]
    cet6_ipa_leak = [w["word"] for w in cet6_by_word.values() if ipa_leak_re.search(str(w.get("meaning") or ""))]
    cet6_merged_hw = [w["word"] for w in cet6_by_word.values() if merged_hw_re.search(str(w.get("meaning") or ""))]

    corrupt_ph_re = re.compile(r"[є^\\]|[aəɒɔʌɑj]j")
    bad_phonetics = [
        w["word"]
        for w in list(cet4_words) + list(cet6_by_word.values())
        if corrupt_ph_re.search(str(w.get("phonetic") or ""))
    ]

    # Checks summary
    checks = {
        "cet4_count_3137": cet4_count_ok,
        "zero_boilerplate_cet4": len(cet4_bp) == 0,
        "zero_boilerplate_cet6": len(cet6_bp) == 0,
        "zero_middle_fluff_cet4": len(cet4_mid_fluff) == 0,
        "zero_middle_fluff_cet6": len(cet6_mid_fluff) == 0,
        "zero_hollow_prefix_cet6": len(cet6_hollow_pre) == 0,
        "zero_bare_root_cet6": len(cet6_bare_root) == 0,
        "zero_unmatched_parens_meaning_cet6": len(cet6_unm_mean) == 0,
        "zero_unmatched_parens_analysis_cet6": len(cet6_unm_ana) == 0,
        "zero_ipa_leak_in_meaning_cet6": len(cet6_ipa_leak) == 0,
        "zero_merged_headword_in_meaning_cet6": len(cet6_merged_hw) == 0,
        "zero_corrupt_phonetics": len(bad_phonetics) == 0,
        "zero_garbled_groups_cet4": len(cet4_garbled_groups) == 0,
        "zero_garbled_groups_cet6": len(cet6_garbled_groups) == 0,
        "zero_garbled_roots_cet6": len(cet6_garbled_roots) == 0,
        "zero_known_ocr_typos": len(known_typos_present) == 0,
        "zero_prefix_false_positives": len(prefix_fp_failures) == 0,
        "polysemy_100pct_analysis": len(poly_missing) == 0,
        "cet6_no_localstorage": not cet6_has_localstorage,
    }
    all_hard_passed = all(checks.values())

    report = {
        "seed": seed,
        "overall_status": "PASS" if all_hard_passed else "FAIL",
        "checks": checks,
        "warnings": {
            "suspicious_ocr_headwords_count": len(suspicious_union),
            "suspicious_ocr_headwords": suspicious_nonempty,
        },
        "cet4": {
            "count": cet4_count,
            "expected_count": EXPECTED_CET4_COUNT,
            "boilerplate_count": len(cet4_bp),
            "boilerplate_words": cet4_bp,
            "garbled_groups_count": len(cet4_garbled_groups),
            "garbled_groups": cet4_garbled_groups,
            "metrics": cet4_metrics,
        },
        "cet6": {
            "has_localstorage": cet6_has_localstorage,
            "boilerplate_count_cet6_all": len(cet6_bp),
            "boilerplate_words_cet6_all": cet6_bp,
            "boilerplate_by_pack": cet6_bp_by_pack,
            "garbled_groups_count": len(cet6_garbled_groups),
            "garbled_groups": cet6_garbled_groups,
            "garbled_roots_count": len(cet6_garbled_roots),
            "garbled_roots": cet6_garbled_roots,
            "known_ocr_typos_present": known_typos_present,
            "prefix_false_positives": prefix_fp_results,
            "polysemy_total": len(poly_words),
            "polysemy_analysis_pct": poly_pct,
            "polysemy_missing_analysis": poly_missing,
            "unique_groups_cet6_all": unique_cet6_groups,
            "packs": pack_stats,
        },
        "sample_pool_stats": {
            "new_or_changed_deriv_count": len(candidate_pool),
            "total_deriv_or_morph_count": len(candidate_pool) + len(fallback_pool),
            "sampled_count": len(samples),
        },
        "random_samples_deriv_morph": samples,
    }

    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    # Concise CLI summary
    print(f"=== ROOT & ETYMOLOGY AUDIT ({report['overall_status']}) | seed={seed} ===")
    for k, ok in checks.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {k}")
    print(f"  [WARN] suspicious_ocr_headwords: {len(suspicious_union)} -> {suspicious_union[:20]}")
    print()
    print(
        f"CET-4: total={cet4_count}, unique_groups={cet4_metrics['unique_groups']}, "
        f"analysis={cet4_metrics['with_analysis']}/{cet4_count} ({cet4_metrics['analysis_coverage_pct']}%), "
        f"boilerplate={len(cet4_bp)}, garbled_groups={len(cet4_garbled_groups)}"
    )
    print(f"  CET-4 analysis_type: {cet4_metrics['analysis_type_distribution']}")
    print()
    for pid in ["cet6_all", "cet6_delta", "cet6_xwd_roots", "cet6_core_dayan", "cet6_polysemy", "cet6_writing"]:
        st = pack_stats[pid]
        print(
            f"  {pid:16s}: total={st['total']:4d}, unique_groups={st['unique_groups']:3d}, "
            f"ungrouped={st['ungrouped_count']:4d}, "
            f"analysis={st['with_analysis']:4d}/{st['total']:4d} ({st['analysis_coverage_pct']:6.2f}%), "
            f"root={st['with_root']:4d} ({st['with_root_pct']:6.2f}%)"
        )
    print(f"  cet6_all analysis_type: {pack_stats['cet6_all']['analysis_type_distribution']}")
    print(f"  cet6_all mnemonic_type: {pack_stats['cet6_all']['mnemonic_type_distribution']}")
    print()
    print(
        f"Samples: {len(samples)} random 派生/构词 entries "
        f"(from {len(candidate_pool)} new/changed CET-6 entries; report -> {args.report.name})"
    )
    if known_typos_present:
        print(f"Known OCR typos still present: {known_typos_present}")
    if prefix_fp_failures:
        print(f"Prefix FP failures: {[(r['word'], r['forbidden_prefix'], r['group']) for r in prefix_fp_failures]}")
    if poly_missing:
        print(f"Polysemy missing analysis: {poly_missing}")

    return 0 if all_hard_passed else 1


if __name__ == "__main__":
    sys.exit(main())
