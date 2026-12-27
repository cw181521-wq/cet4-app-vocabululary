#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fast (<5s), idempotent root/etymology refactor script (NO re-OCR needed).

Inputs & Outputs (in-place, preserving JS wrappers & zero localStorage side effects in CET-6):
  - words_data.js: replaces ONLY the 47 boilerplate analysis entries (and analysis_type/mnemonic_type).
    Preserves exact count (3,137), all other 3,090 entries, and the top-level JS wrapper untouched.
  - cet6_words_data.js:
    a. Normalizes/merges/removes OCR typo headwords & garbage fragments via canonical_roots.
    b. Resolves ALL group & root fields via canonical_roots.resolve_group() (ZERO garbled banners).
    c. Propagates updated CET-4 etymologies from words_data.js to overlapping CET-6 words.
    d. Applies canonical_roots.POLYSEMY_ANALYSIS_FIXES to all 6 missing cet6_polysemy words.
    e. Runs morpho_analyzer.analyze_word() conservatively on empty-analysis entries.
    f. Rebuilds all 6 packs cleanly with accurate analysis_type & mnemonic_type tags.
"""
from __future__ import annotations

import copy
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

WORKSPACE = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = WORKSPACE / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import canonical_roots as cr  # noqa: E402
import morpho_analyzer as ma  # noqa: E402

WORDS_JS = WORKSPACE / "words_data.js"
CET6_JS = WORKSPACE / "cet6_words_data.js"

WORDS_MARKER = '(typeof window !== "undefined" ? window : global).WORDS_DATA = '
WORDS_COMPACT_MARKER = '(typeof window !== "undefined" ? window : global).WORDS_DATA_COMPACT = '
CET6_PACKS_MARKER = "window.CET6_VOCABULARY_PACKS = "

VALID_ANALYSIS_TYPES = {"构词", "词源", "派生", "引申", "拟声", "词根"}
EXPECTED_CET4_COUNT = 3137

# Local copy of garble guard to keep curated '+' root strings strictly safe
_GARBLE_GUARD_RE = re.compile(
    r"(一是|0\s*me|sepante|kight|closg|tome-,tort|刁|潲|鹐|鹍|•i-|•ol-|№|ß|牛种族|高，感|蚁，仃|尾，|火轻|产昔|OI'I|^\s*=|大纲字母|阼|打礦|分男二|讠十|讠卖|钅仑|篁拿|另夕卜|卫\s*P|扌\s*T|盯|仺)"
)


def _expand_words_compact(payload: dict[str, Any]) -> list[dict[str, Any]]:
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
    return out


def load_words_data() -> tuple[str, list[dict[str, Any]]]:
    raw = WORDS_JS.read_text(encoding="utf-8")
    c_idx = raw.find(WORDS_COMPACT_MARKER)
    if c_idx >= 0:
        payload, _ = json.JSONDecoder().raw_decode(raw, c_idx + len(WORDS_COMPACT_MARKER))
        if not isinstance(payload, dict) or not isinstance(payload.get("words"), list):
            raise RuntimeError("words_data.js compact payload is invalid")
        prefix = raw[:c_idx] + WORDS_MARKER
        return prefix, _expand_words_compact(payload)
    idx = raw.find(WORDS_MARKER)
    if idx < 0:
        raise RuntimeError(f"Marker not found in {WORDS_JS}: {WORDS_MARKER!r}")
    prefix = raw[: idx + len(WORDS_MARKER)]
    body = raw[idx + len(WORDS_MARKER) :].strip()
    if body.endswith(";"):
        body = body[:-1]
    data = json.loads(body)
    if not isinstance(data, list):
        raise RuntimeError("words_data.js payload is not a list")
    return prefix, data


def refactor_cet4() -> tuple[dict[str, dict[str, Any]], dict[str, int]]:
    prefix, words = load_words_data()
    if len(words) != EXPECTED_CET4_COUNT:
        raise RuntimeError(f"Expected {EXPECTED_CET4_COUNT} CET-4 entries, got {len(words)}")

    replaced = 0
    already_clean = 0
    untouched = 0
    snapshot_before = [copy.deepcopy(w) for w in words]

    for entry in words:
        hw = str(entry.get("word", "")).strip().lower()
        if hw in ma.CET4_BOILERPLATE_FIXES:
            fix = ma.CET4_BOILERPLATE_FIXES[hw]
            new_analysis = fix["analysis"]
            new_type = fix["analysis_type"]
            old_analysis = str(entry.get("analysis", ""))
            old_type = str(entry.get("analysis_type", ""))
            changed = (old_analysis != new_analysis) or (old_type != new_type)
            entry["analysis"] = new_analysis
            entry["analysis_type"] = new_type
            if "mnemonic_type" in entry or changed:
                # Only update mnemonic_type if the field exists in the schema
                if "mnemonic_type" in entry:
                    entry["mnemonic_type"] = new_type
            if changed:
                replaced += 1
            else:
                already_clean += 1
        else:
            untouched += 1

    # Verify non-target entries are byte-equivalent dicts
    for before, after in zip(snapshot_before, words):
        hw = str(before.get("word", "")).strip().lower()
        if hw not in ma.CET4_BOILERPLATE_FIXES and before != after:
            raise RuntimeError(f"Unexpected mutation in non-boilerplate CET-4 entry: {hw}")
        if ma.BOILERPLATE_PHRASE in str(after.get("analysis", "")):
            raise RuntimeError(f"Boilerplate phrase leaked in CET-4 entry: {hw}")

    serialized = json.dumps(words, ensure_ascii=False, indent=2)
    # Round-trip check
    round_trip = json.loads(serialized)
    if len(round_trip) != EXPECTED_CET4_COUNT:
        raise RuntimeError("JSON round-trip count mismatch for words_data.js")

    WORDS_JS.write_text(prefix + serialized + ";\n", encoding="utf-8")

    cet4_map = {str(w.get("word", "")).strip().lower(): w for w in words if w.get("word")}
    return cet4_map, {
        "total": len(words),
        "replaced": replaced,
        "already_clean": already_clean,
        "untouched": untouched,
    }


def _merge_entry_into(target: dict[str, Any], src: dict[str, Any]) -> None:
    """Merge useful non-empty fields from an OCR-typo entry into its canonical target."""
    for field in ("phonetic", "phoneticUk", "phoneticUs", "collocation", "sentenceEn", "sentenceCn"):
        if not target.get(field) and src.get(field):
            target[field] = src[field]

    if not target.get("meaning") and src.get("meaning"):
        target["meaning"] = src["meaning"]
        if not target.get("pos") and src.get("pos"):
            target["pos"] = src["pos"]

    if not target.get("mnemonicAlt") and src.get("mnemonicAlt"):
        target["mnemonicAlt"] = src["mnemonicAlt"]

    if not target.get("analysis") and src.get("analysis"):
        target["analysis"] = src["analysis"]
        if src.get("analysis_type") in VALID_ANALYSIS_TYPES:
            target["analysis_type"] = src["analysis_type"]

    if src.get("isUnexpected"):
        target["isUnexpected"] = True
    if src.get("freq", 0) > target.get("freq", 0):
        target["freq"] = src["freq"]

    for list_field in ("derivatives", "confusables", "synonyms", "antonyms", "examRefs"):
        src_vals = src.get(list_field) or []
        if src_vals and not target.get(list_field):
            target[list_field] = src_vals

    # Upgrade sourceTag when combining Layer A and Layer B
    t_tag = target.get("sourceTag", "")
    s_tag = src.get("sourceTag", "")
    if {t_tag, s_tag} in ({"layerA", "layerB"}, {"layerA+B", "layerB"}, {"layerA+B", "layerA"}):
        target["sourceTag"] = "layerA+B"
    elif s_tag == "layerA+B":
        target["sourceTag"] = "layerA+B"


def _is_curated_root_breakdown(root_str: str) -> bool:
    """Preserve curated morphological breakdowns like 'ac-(强调) + com-(共同) + mod(尺度) + -ate'."""
    if not root_str or "+" not in root_str:
        return False
    if _GARBLE_GUARD_RE.search(root_str):
        return False
    return True


def _normalize_mnemonic_type(entry: dict[str, Any]) -> str:
    if entry.get("analysis"):
        a_type = str(entry.get("analysis_type", "")).strip()
        return a_type if a_type in VALID_ANALYSIS_TYPES else "构词"
    if entry.get("mnemonicAlt"):
        return "谐音"
    return "待补"


def refactor_cet6(cet4_map: dict[str, dict[str, Any]]) -> dict[str, Any]:
    raw = CET6_JS.read_text(encoding="utf-8")
    idx = raw.find(CET6_PACKS_MARKER)
    if idx < 0:
        raise RuntimeError(f"Marker not found in {CET6_JS}: {CET6_PACKS_MARKER!r}")
    prefix = raw[: idx + len(CET6_PACKS_MARKER)]
    if "localStorage" in prefix:
        raise RuntimeError("Unexpected localStorage reference in cet6_words_data.js header!")

    body = raw[idx + len(CET6_PACKS_MARKER) :].strip()
    if body.endswith(";"):
        body = body[:-1]
    packs: dict[str, dict[str, Any]] = json.loads(body)

    orig_all = packs["cet6_all"]["words"]
    orig_xwd_order = [str(w.get("word", "")).strip().lower() for w in packs.get("cet6_xwd_roots", {}).get("words", [])]

    by_word: dict[str, dict[str, Any]] = {}
    for w in orig_all:
        hw = str(w.get("word", "")).strip().lower()
        if not hw:
            continue
        if hw in by_word:
            _merge_entry_into(by_word[hw], w)
        else:
            by_word[hw] = w

    # (a) Drop garbage fragments & normalize/merge OCR typo headwords
    dropped_garbage = 0
    for g in list(cr.DROP_GARBAGE_WORDS):
        gl = g.lower()
        if gl in by_word:
            del by_word[gl]
            dropped_garbage += 1

    typos_fixed = 0
    typos_merged = 0
    typos_renamed = 0
    for typo, target in cr.KNOWN_OCR_TYPO_FIXES.items():
        tl = typo.lower()
        tgt = target.lower()
        if tl not in by_word:
            continue
        src_entry = by_word.pop(tl)
        typos_fixed += 1
        if tgt in by_word:
            _merge_entry_into(by_word[tgt], src_entry)
            typos_merged += 1
        else:
            src_entry["word"] = tgt
            by_word[tgt] = src_entry
            typos_renamed += 1

    # Rebuild xwd_order with typo mapping & garbage removal, preserving order & deduping
    new_xwd_order: list[str] = []
    seen_xwd: set[str] = set()
    for hw in orig_xwd_order:
        if hw in cr.DROP_GARBAGE_WORDS:
            continue
        mapped = cr.KNOWN_OCR_TYPO_FIXES.get(hw, hw).lower()
        if mapped in cr.DROP_GARBAGE_WORDS or mapped not in by_word or mapped in seen_xwd:
            continue
        seen_xwd.add(mapped)
        new_xwd_order.append(mapped)

    # Build known_words dictionary for conservative base-word derivation
    known_words: dict[str, dict[str, Any]] = {}
    for hw, e in by_word.items():
        if e.get("meaning"):
            known_words[hw] = {"meaning": e["meaning"], "pos": e.get("pos", "")}
    for hw, e in cet4_map.items():
        if e.get("meaning"):
            # Prefer clean verified CET-4 meanings
            known_words[hw] = {"meaning": e["meaning"], "pos": e.get("pos", "")}

    # (b)+(c)+(d)+(e) Resolve groups/roots, propagate CET-4 etymologies, fix polysemy, run morpho_analyzer
    c4_propagated = 0
    polysemy_fixed = 0
    boilerplate_fixed = 0
    morpho_filled = 0
    morpho_types: Counter[str] = Counter()
    ungrouped_count = 0

    for hw, entry in by_word.items():
        c4 = cet4_map.get(hw)
        if c4:
            entry["examLevel"] = "cet4+cet6"
        else:
            entry["examLevel"] = "cet6"

        # Propagate CET-4 analysis (including all 47 boilerplate fixes!)
        old_analysis = str(entry.get("analysis") or "").strip()
        has_boilerplate = ma.BOILERPLATE_PHRASE in old_analysis
        if c4 and c4.get("analysis"):
            c4_analysis = str(c4["analysis"]).strip()
            c4_type = str(c4.get("analysis_type") or "构词").strip()
            if (not old_analysis) or has_boilerplate or (hw in ma.CET4_BOILERPLATE_FIXES):
                if old_analysis != c4_analysis or entry.get("analysis_type") != c4_type:
                    c4_propagated += 1
                    if has_boilerplate:
                        boilerplate_fixed += 1
                entry["analysis"] = c4_analysis
                entry["analysis_type"] = c4_type if c4_type in VALID_ANALYSIS_TYPES else "构词"
        elif has_boilerplate and hw in ma.CET4_BOILERPLATE_FIXES:
            fix = ma.CET4_BOILERPLATE_FIXES[hw]
            entry["analysis"] = fix["analysis"]
            entry["analysis_type"] = fix["analysis_type"]
            boilerplate_fixed += 1

        # Apply canonical_roots.resolve_group()
        c4_grp = str((c4 or {}).get("group") or "").strip()
        raw_grp = str(entry.get("group") or "").strip()
        orig_root = str(entry.get("root") or "").strip()

        clean_grp, clean_root = cr.resolve_group(
            hw,
            c4_group=c4_grp,
            xwd_group=raw_grp,
            analysis=str(entry.get("analysis") or ""),
            root_hint=orig_root,
        )
        entry["group"] = clean_grp
        if _is_curated_root_breakdown(orig_root):
            entry["root"] = orig_root
        else:
            entry["root"] = clean_root

        # Apply POLYSEMY_ANALYSIS_FIXES (authoritative for all 6 missing cet6_polysemy words)
        if hw in cr.POLYSEMY_ANALYSIS_FIXES:
            pfix = cr.POLYSEMY_ANALYSIS_FIXES[hw]
            entry["analysis"] = pfix["analysis"]
            entry["analysis_type"] = pfix["analysis_type"]
            entry["root"] = pfix["root"]
            entry["group"] = pfix["group"]
            polysemy_fixed += 1

        # Run conservative morpho_analyzer on empty-analysis entries AND refresh
        # previously morpho-generated entries (never touching CET-4, curated '→', or polysemy fixes!)
        cur_analysis = str(entry.get("analysis") or "").strip()
        cur_type = str(entry.get("analysis_type") or "").strip()
        is_c4_backed = bool(c4 and c4.get("analysis"))
        is_morpho_generated = (
            not is_c4_backed
            and hw not in cr.POLYSEMY_ANALYSIS_FIXES
            and hw not in ma.CET4_BOILERPLATE_FIXES
            and (
                cur_type == "派生"
                or (cur_type == "构词" and "->" in cur_analysis and "→" not in cur_analysis)
            )
        )
        if not cur_analysis or is_morpho_generated:
            res = ma.analyze_word(
                hw,
                str(entry.get("meaning") or ""),
                str(entry.get("pos") or ""),
                known_words,
                root_hint=str(entry.get("root") or ""),
            )
            if res is not None and res.get("analysis"):
                if entry.get("analysis") != res["analysis"] or entry.get("analysis_type") != res["analysis_type"]:
                    morpho_filled += 1
                    morpho_types[res["analysis_type"]] += 1
                entry["analysis"] = res["analysis"]
                entry["analysis_type"] = res["analysis_type"]
            else:
                entry["analysis"] = ""
                entry["analysis_type"] = "待补"
        else:
            # Ensure valid non-empty analysis_type
            if cur_type not in VALID_ANALYSIS_TYPES:
                entry["analysis_type"] = "构词"

        entry["mnemonic_type"] = _normalize_mnemonic_type(entry)

        if entry["group"] == cr.UNGROUPED_LABEL:
            ungrouped_count += 1

        # Final safety assertion: zero boilerplate leaks in CET-6
        if ma.BOILERPLATE_PHRASE in str(entry.get("analysis") or ""):
            raise RuntimeError(f"Boilerplate phrase leaked in CET-6 entry: {hw}")

    # (f) Rebuild all 6 packs cleanly (preserve pack metadata & order)
    cet6_all = sorted(by_word.values(), key=lambda x: str(x["word"]).lower())
    cet6_delta = [w for w in cet6_all if w["examLevel"] == "cet6"]
    cet6_xwd_roots = [by_word[hw] for hw in new_xwd_order if hw in by_word]
    cet6_core_dayan = [
        w for w in cet6_all if w.get("sourceTag") in {"layerA", "layerA+B"} or w.get("isUnexpected")
    ]
    cet6_polysemy = [w for w in cet6_all if w.get("isUnexpected")]
    cet6_writing = [w for w in cet6_all if w.get("writingUpgrade") or w.get("register") == "formal"]

    new_packs = {
        "cet6_all": {
            "id": "cet6_all",
            "name": packs.get("cet6_all", {}).get("name", "CET-6 六级全量融合词库"),
            "track": "cet6",
            "isTotal": True,
            "words": cet6_all,
        },
        "cet6_delta": {
            "id": "cet6_delta",
            "name": packs.get("cet6_delta", {}).get("name", "CET-6 六级增量词（剔除四级重叠）"),
            "track": "cet6",
            "isTotal": False,
            "words": cet6_delta,
        },
        "cet6_xwd_roots": {
            "id": "cet6_xwd_roots",
            "name": packs.get("cet6_xwd_roots", {}).get("name", "CET-6 高频词根核心精编（新文道词根族）"),
            "track": "cet6",
            "isTotal": False,
            "words": cet6_xwd_roots,
        },
        "cet6_core_dayan": {
            "id": "cet6_core_dayan",
            "name": packs.get("cet6_core_dayan", {}).get("name", "CET-6 高频精编核心词（含助记/真题）"),
            "track": "cet6",
            "isTotal": False,
            "words": cet6_core_dayan,
        },
        "cet6_polysemy": {
            "id": "cet6_polysemy",
            "name": packs.get("cet6_polysemy", {}).get("name", "CET-6 学术熟词生义专项"),
            "track": "cet6",
            "isTotal": False,
            "words": cet6_polysemy,
        },
        "cet6_writing": {
            "id": "cet6_writing",
            "name": packs.get("cet6_writing", {}).get("name", "CET-6 写作/翻译升阶正式词"),
            "track": "cet6",
            "isTotal": False,
            "words": cet6_writing,
        },
    }

    serialized = json.dumps(new_packs, ensure_ascii=False, separators=(",", ":"))
    # Round-trip check
    rt = json.loads(serialized)
    assert len(rt["cet6_all"]["words"]) == len(cet6_all)

    out_text = prefix + serialized + ";\n"
    if "localStorage" in out_text[: len(prefix)]:
        raise RuntimeError("localStorage leaked into cet6_words_data.js header!")
    CET6_JS.write_text(out_text, encoding="utf-8")

    # Summary stats
    def _cov(lst: list[dict[str, Any]]) -> str:
        n = len(lst)
        has = sum(1 for w in lst if w.get("analysis"))
        return f"{has}/{n} ({(100.0 * has / n):.1f}%)" if n else "0/0"

    return {
        "orig_all": len(orig_all),
        "new_all": len(cet6_all),
        "dropped_garbage": dropped_garbage,
        "typos_fixed": typos_fixed,
        "typos_merged": typos_merged,
        "typos_renamed": typos_renamed,
        "c4_propagated": c4_propagated,
        "boilerplate_fixed": boilerplate_fixed,
        "polysemy_fixed": polysemy_fixed,
        "morpho_filled": morpho_filled,
        "morpho_types": dict(morpho_types),
        "unique_groups": len({w["group"] for w in cet6_all}),
        "ungrouped": ungrouped_count,
        "coverage": {
            "cet6_all": _cov(cet6_all),
            "cet6_delta": _cov(cet6_delta),
            "cet6_xwd_roots": _cov(cet6_xwd_roots),
            "cet6_core_dayan": _cov(cet6_core_dayan),
            "cet6_polysemy": _cov(cet6_polysemy),
            "cet6_writing": _cov(cet6_writing),
        },
        "analysis_type_dist": dict(Counter(w["analysis_type"] for w in cet6_all)),
        "mnemonic_type_dist": dict(Counter(w["mnemonic_type"] for w in cet6_all)),
    }


def main() -> int:
    t0 = time.perf_counter()
    cet4_map, c4_stats = refactor_cet4()
    c6_stats = refactor_cet6(cet4_map)
    elapsed = time.perf_counter() - t0

    print(f"=== Root & Etymology Refactor Complete ({elapsed:.2f}s) ===")
    print(f"[CET-4 words_data.js] {c4_stats}")
    print(
        f"[CET-6 cet6_words_data.js] {c6_stats['orig_all']} -> {c6_stats['new_all']} words "
        f"(dropped={c6_stats['dropped_garbage']}, typos_fixed={c6_stats['typos_fixed']} "
        f"[merged={c6_stats['typos_merged']}, renamed={c6_stats['typos_renamed']}])"
    )
    print(
        f"  c4_propagated={c6_stats['c4_propagated']}, boilerplate_fixed={c6_stats['boilerplate_fixed']}, "
        f"polysemy_fixed={c6_stats['polysemy_fixed']}, morpho_filled={c6_stats['morpho_filled']} {c6_stats['morpho_types']}"
    )
    print(f"  unique_groups={c6_stats['unique_groups']}, ungrouped={c6_stats['ungrouped']}")
    print(f"  coverage: {c6_stats['coverage']}")
    print(f"  analysis_type: {c6_stats['analysis_type_dist']}")
    print(f"  mnemonic_type: {c6_stats['mnemonic_type_dist']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
