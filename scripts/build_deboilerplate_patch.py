#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build deterministic scripts/deboilerplate_patch.json to deeply upgrade:
  1. All 112 hollow-prefix entries (`含前缀 X，结合词干演变而来`)
  2. All 604 bare-root entries (`词根 X -> 释义`) into real `前缀 + 词根 + 后缀`
     or genuine Wiktionary origin chains (NO fake splits, NO fluff!)
  3. Specific factual/OCR fixes (`according`, `account`, `dove`, `flatter`, `stranger`)

Uses local scratch/etymology.csv/etymology.csv (Wiktionary 2023-12, CC-BY-SA)
plus scripts/canonical_roots.py + ECDICT + safe affix glosses (zero standalone collisions).
"""
from __future__ import annotations

import csv
import json
import pathlib
import re
import sys
import time
from collections import Counter, defaultdict
from typing import Any

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE / "scripts"))

from build_etymology_origin import REL_PRIORITY, clean_target_gloss, clean_term, is_good_hop, zh_lang  # noqa: E402
from fetch_wiktionary_etymology import AFFIX_GLOSS_ZH, EXTRA_STEM_GLOSS_ZH, load_ecdict_short_glosses  # noqa: E402
import canonical_roots as cr  # noqa: E402

CSV_PATH = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\etymology.csv\etymology.csv"
)
OUT_JSON = WORKSPACE / "scripts" / "deboilerplate_patch.json"
CET6_JS = WORKSPACE / "cet6_words_data.js"

# Comprehensive safe prefix & suffix gloss tables (never fall back to ECDICT for affixes!)
SAFE_PREFIX_ZH: dict[str, str] = {
    "a": "在/向/加强/否定", "ab": "远离/脱离", "abs": "远离/脱离", "ac": "朝向/加强",
    "ad": "朝向/加强", "af": "朝向/加强", "ag": "朝向/加强", "al": "朝向/全",
    "am": "向/围绕", "ambi": "两侧/双", "an": "无/否定", "ana": "向上/再",
    "ante": "在前/预先", "anti": "反对/对抗", "ap": "朝向/加强", "ar": "朝向/加强",
    "as": "朝向/加强", "at": "朝向/加强", "auto": "自己/自动", "be": "使/处于/加强",
    "bene": "善/好", "bi": "二/双", "bio": "生命", "circum": "围绕/周围",
    "co": "共同/一起", "col": "共同/加强", "com": "共同/加强", "con": "共同/加强",
    "contra": "反对/相对", "cor": "共同/加强", "counter": "反/对抗", "de": "向下/离开/去除",
    "di": "二/双/分开", "dia": "穿过/对话", "dif": "分开/否定", "dis": "分开/否定",
    "dys": "不良/困难", "e": "向外/出", "ec": "向外/出", "ef": "向外/出",
    "em": "使/进入", "en": "使/进入", "endo": "内部", "epi": "在…上/附",
    "equi": "相等", "eu": "良好", "ex": "向外/前", "extra": "超过/外部",
    "for": "远离/禁止", "fore": "在前/预先", "geo": "地球/地理", "grand": "祖/宏大",
    "hemi": "半", "hetero": "异/不同", "homo": "同", "hydro": "水",
    "hyper": "过度/超", "hypo": "在…下/低", "il": "不/向内", "im": "不/向内",
    "in": "向内/不", "infra": "在…下", "inter": "在…间/相互", "intra": "内部",
    "intro": "向内", "ir": "不/向内", "iso": "相等", "kilo": "千",
    "macro": "宏观/大", "mal": "坏/恶", "mega": "大/百万", "meta": "变化/超越",
    "micro": "微小", "mid": "中间", "milli": "千分之一", "mini": "小",
    "mis": "错误", "mono": "单", "multi": "多", "neo": "新",
    "non": "非/不", "ob": "反对/面对", "oc": "反对/面对", "of": "反对/面对",
    "off": "脱离/离开", "omni": "全/全部", "on": "在…上", "op": "反对/面对",
    "out": "向外/超过", "over": "过度/在上方", "pan": "全/泛", "para": "在旁/辅助",
    "per": "贯穿/彻底", "peri": "周围", "petro": "岩石/石油", "phil": "爱",
    "phono": "声音", "photo": "光", "poly": "多", "post": "在后",
    "pre": "预先/在前", "pro": "向前/支持", "proto": "原始/首要", "pseudo": "假/伪",
    "psycho": "心理", "re": "再/回/反", "retro": "向后/追溯", "se": "分开/脱离",
    "self": "自己", "semi": "半", "stereo": "立体", "sub": "在下面/次",
    "suc": "在下面", "suf": "在下面", "sug": "在下面", "sup": "在下面",
    "super": "超过/在上方", "supra": "在…之上", "sur": "超过/在上方", "sus": "在下面",
    "sym": "共同/一起", "syn": "共同/一起", "tele": "远", "thermo": "热",
    "trans": "横跨/转移", "tri": "三", "ultra": "极端/超过", "un": "不/相反",
    "under": "在下面/不足", "uni": "单/统一", "up": "向上", "vice": "副/代理",
    "well": "良好", "with": "向后/反对",
}

SAFE_SUFFIX_ZH: dict[str, str] = {
    "ability": "可…性", "able": "可…的", "acity": "性质/状态", "acious": "充满…的",
    "acy": "性质/状态", "age": "状态/集合/费用", "al": "…的/行为", "ally": "…地",
    "an": "…的/人", "ance": "性质/状态", "ancy": "性质/状态", "ant": "…的/者",
    "ar": "…的/人", "arian": "…者/派", "arium": "场所", "ary": "…的/场所",
    "ate": "使…/…的/物", "ation": "行为/状态", "ative": "具有…性质", "ator": "…者/器具",
    "atory": "…的/场所", "ce": "性质/状态", "cy": "性质/状态", "dom": "领域/状态",
    "ed": "已…的", "ee": "受动者", "eer": "从事…者", "el": "小/器具",
    "en": "使变…/…制", "ence": "性质/状态", "ency": "性质/状态", "ent": "…的/者",
    "er": "…者/器具", "ern": "…方的", "ery": "场所/行为/集合", "ese": "…语/人",
    "esque": "像…的", "ess": "女性", "est": "最…", "et": "小…",
    "ette": "小…", "ey": "有…特质", "fold": "…倍的", "ful": "充满…的",
    "hood": "身份/状态", "ia": "病症/领域/状态", "ial": "…的", "ian": "…的/专家",
    "ibility": "可…性", "ible": "可…的", "ic": "…的", "ical": "…的",
    "ically": "…地", "ics": "…学", "id": "…的", "ide": "…化物",
    "ify": "使…化", "ile": "易于…的/…的", "in": "物质/状态", "ine": "…的/物质",
    "ing": "行为/正在…", "ion": "行为/状态", "ious": "充满…的", "eous": "充满…的",
    "ise": "使…化", "ish": "略带…的", "ism": "主义/现象", "ist": "…者/派",
    "istic": "…特征的", "ite": "…物/人", "ition": "行为/状态", "itious": "充满…的",
    "itive": "具有…性质", "itude": "性质/状态", "ity": "性质/状态", "ium": "元素/场所",
    "ive": "具有…性质", "ize": "使…化", "ization": "…化过程", "le": "反复/小/器具",
    "less": "无…的", "let": "小…", "like": "像…的", "ling": "小…/相关者",
    "ly": "…地/…的", "man": "…人", "ment": "行为/结果", "mony": "状态/行为",
    "most": "最…的", "ness": "性质/状态", "on": "粒子/单元", "or": "…者/器具",
    "ory": "…的/场所", "ose": "多…的/糖类", "osity": "性质/程度", "ous": "充满…的",
    "proof": "防…的", "ry": "场所/行为/集合", "s": "复数/副词", "ship": "身份/技能",
    "sion": "行为/状态", "some": "易…的/令人…", "ster": "…者", "t": "结果/抽象名词",
    "ter": "…者/器具", "th": "状态/次序", "tic": "…的", "tion": "行为/状态",
    "tive": "具有…性质", "tor": "…者/器具", "tory": "…的/场所", "tude": "性质/状态",
    "ty": "性质/状态", "ule": "小…", "ure": "行为/结果", "ward": "向…方向",
    "wards": "朝…方向", "ware": "器具/制品", "wise": "…方向/方式", "y": "…的/状态",
    "yer": "从事…者", "e": "动词/名词尾音",
}

for k, v in AFFIX_GLOSS_ZH.items():
    if k.startswith("-"):
        SAFE_SUFFIX_ZH.setdefault(k.lstrip("-"), v)
    elif k.endswith("-"):
        SAFE_PREFIX_ZH.setdefault(k.rstrip("-"), v)

# Specific factual/OCR bug fixes
SPECIFIC_MEANING_FIXES: dict[str, str] = {
    "according": "按照…所说；根据；视…而定",
    "account": "叙述，说明；解释；账户，账目",
    "dove": "鸽子；（dive 的过去式）",
    "flatter": "奉承，讨好，使高兴；（flat 的比较级）",
}

SPECIFIC_ANALYSIS_FIXES: dict[str, dict[str, str]] = {
    "dove": {
        "analysis": "名词义“鸽子”源自古英语 dūfe（原义“潜水鸟”），经中古英语 dove 进入英语；动词义为 dive 的过去式。",
        "analysis_type": "词源",
    },
    "flatter": {
        "analysis": "动词义“奉承/讨好”源自古法语 flater（轻拍/安抚），经中古英语 flateren 进入英语；形容词比较级义为 flat + -er。",
        "analysis_type": "词源",
    },
    "stranger": {
        "analysis": "构词演变：strange（陌生的，源自古法语 estrange）+ -er（人）-> 陌生人，门外汉。",
        "analysis_type": "派生",
    },
    "according": {
        "analysis": "构词演变：ac-（朝向）+ cord（心，拉丁语 cor/cordis）+ -ing -> 本义“心意一致”，引申为“按照，根据”。",
        "analysis_type": "构词",
    },
    "account": {
        "analysis": "构词演变：ac-（朝向/强调）+ count（计算，源自拉丁语 computāre）-> 计算报告，叙述，账目。",
        "analysis_type": "构词",
    },
}

# Longest prefixes/suffixes first for clean deterministic root bracketing
SORTED_PREFIXES = sorted(
    [p for p in SAFE_PREFIX_ZH if len(p) >= 2 and p not in {"be", "co", "di", "em", "en", "in", "re", "un", "de", "ex", "im", "il", "ir", "ob", "op", "se", "al", "an", "ac", "ad", "af", "ag", "ap", "ar", "as", "at"} or len(p) >= 2],
    key=lambda x: (-len(x), x),
)
# Careful prefixes that match real English Latinate words
BRACKET_PREFIXES = sorted(
    [
        "counter", "circum", "contra", "super", "supra", "hyper", "inter", "intra", "intro",
        "multi", "trans", "under", "micro", "macro", "photo", "hydro", "thermo", "aero",
        "anti", "auto", "bene", "equi", "extra", "fore", "hypo", "meta", "mono", "omni",
        "over", "para", "peri", "poly", "post", "semi", "tele", "vice",
        "abs", "com", "con", "cor", "col", "dis", "dif", "mis", "non", "out", "per", "pre",
        "pro", "sub", "suc", "suf", "sug", "sup", "sur", "sus", "sym", "syn", "tri", "uni",
        "ab", "ac", "ad", "af", "ag", "al", "an", "ap", "ar", "as", "at", "be", "bi", "co",
        "de", "di", "em", "en", "ex", "il", "im", "in", "ir", "ob", "oc", "of", "op", "re",
        "se", "un", "up", "a", "e",
    ],
    key=lambda x: (-len(x), x),
)
SAFE_PREFIX_ZH.setdefault("aero", "空气/飞行")

BRACKET_SUFFIXES = sorted(
    [
        "ization", "ically", "ability", "ibility", "acious", "ation", "ative", "atory",
        "ition", "itious", "itive", "acity", "osity", "erian", "arian", "arium", "ement",
        "iness", "ingly", "istic",
        "able", "ible", "ment", "ness", "ship", "sion", "tion", "tude", "uous", "ious",
        "eous", "ance", "ancy", "ence", "ency", "ical", "ward", "wise", "less", "hood",
        "ify", "ize", "ise", "ive", "ous", "ory", "ary", "ant", "ent", "ate", "ure",
        "age", "dom", "eer", "ess", "est", "ful", "ial", "ian", "ics", "ine", "ing",
        "ion", "ish", "ism", "ist", "ite", "ity", "ium", "let", "ling", "ory", "tor",
        "al", "an", "ar", "cy", "ed", "ee", "el", "en", "er", "et", "ey", "ic",
        "id", "le", "ly", "or", "ry", "th", "ty", "y",
    ],
    key=lambda x: (-len(x), x),
)


def parse_root_variants(root_field: str) -> tuple[list[str], str]:
    """Extract lowercase root tokens and core Chinese gloss from `root` field like `flu / flux / fluid 流/流动/溢出`."""
    rf = str(root_field or "").strip()
    if not rf:
        return [], ""
    m = re.match(r"^([a-zA-Z\s/\-]+?)\s+([\u4e00-\u9fff].*)$", rf)
    if m:
        toks = [t.strip().strip("-").lower() for t in re.split(r"[/,]", m.group(1)) if t.strip().strip("-").isalpha()]
        gloss = m.group(2).strip()
    else:
        toks = [t.strip().strip("-").lower() for t in re.split(r"[/,]", rf) if t.strip().strip("-").isalpha()]
        gloss = ""
    # Prefer longer token first for accurate matching
    toks = sorted(set(t for t in toks if len(t) >= 2), key=lambda x: (-len(x), x))
    return toks, gloss


def try_bracket_word(word: str, root_toks: list[str], root_gloss: str) -> tuple[str, str] | None:
    """
    Honestly bracket `word` into `[prefix-] + root + [-suffix]` ONLY when
    the prefix and suffix are genuine known affixes matching exact character boundaries.
    """
    hw = word.lower()
    if "-" in hw or len(hw) < 4:
        return None
    for rt in root_toks:
        start = 0
        while True:
            idx = hw.find(rt, start)
            if idx == -1:
                break
            start = idx + 1
            pre = hw[:idx]
            suf = hw[idx + len(rt):]
            # Validate prefix
            if pre:
                if pre not in SAFE_PREFIX_ZH:
                    continue
                # Avoid bogus single-letter `a-` / `e-` unless >=2 chars after or clearly Latinate
                if pre in {"a", "e"} and idx == 1 and rt[0] not in {"b", "c", "d", "f", "g", "j", "l", "m", "n", "p", "r", "s", "t", "v"}:
                    continue
                if pre == "a" and len(suf) == 0 and hw in {"act", "age", "aid", "aim", "air", "arm", "art", "ask"}:
                    continue
            # Validate suffix (allow exact match with e/y/t/s/ss linking or single known suffix)
            suf_clean = suf
            if suf and suf not in SAFE_SUFFIX_ZH:
                # Handle doubled consonant like `tt` / `nn` / `mm` / `ss` before suffix
                if len(suf) >= 2 and suf[0] == rt[-1] and suf[1:] in SAFE_SUFFIX_ZH:
                    suf_clean = suf[1:]
                elif suf == "e":
                    suf_clean = "e"
                elif suf == "s":
                    suf_clean = "s"
                else:
                    continue
            # Require at least one affix to improve over bare `词根 X`
            if not pre and not suf_clean:
                continue
            # Skip silent trailing `e` alone if it looks weird
            if not pre and suf_clean == "e" and len(rt) <= 3:
                continue
            parts = []
            if pre:
                parts.append(f"{pre}-（{SAFE_PREFIX_ZH[pre]}）")
            parts.append(f"{rt}（{root_gloss}）" if root_gloss else rt)
            if suf_clean and suf_clean != "e":
                parts.append(f"-{suf_clean}（{SAFE_SUFFIX_ZH[suf_clean]}）")
            if len(parts) >= 2:
                atype = "构词" if pre else "派生"
                return " + ".join(parts), atype
    return None


def gloss_part(part: str, is_pre: bool, is_suf: bool, ecdict_gloss: dict[str, str]) -> str:
    p = part.strip().strip("-")
    pl = p.lower()
    if is_pre:
        g = SAFE_PREFIX_ZH.get(pl, "")
        return f"{pl}-（{g}）" if g else f"{pl}-"
    if is_suf:
        g = SAFE_SUFFIX_ZH.get(pl, "")
        return f"-{pl}（{g}）" if g else f"-{pl}"
    g = EXTRA_STEM_GLOSS_ZH.get(pl) or ecdict_gloss.get(pl, "")
    return f"{p}（{g}）" if g else p


def format_from_db(
    hw: str,
    meaning: str,
    edges: list[tuple[int, str, str, str]],
    ancestors: dict[tuple[str, str], list[tuple[int, str, str, str]]],
    ecdict_gloss: dict[str, str],
) -> tuple[str, str] | None:
    tg = clean_target_gloss(meaning)
    tail = f" -> {tg}。" if tg else "。"

    # 1. Affixation from Wiktionary (`has_prefix` / `has_prefix_with_root` / `has_suffix`)
    pres, stems, sufs = [], [], []
    for _, rel, rl, rt in edges:
        if rl.lower() != "english" or not rt:
            continue
        if rel == "has_prefix" and rt.lower() not in {x.lower() for x in pres}:
            pres.append(rt)
        elif rel == "has_prefix_with_root" and rt.lower() not in {x.lower() for x in stems} and rt.lower() != hw:
            stems.append(rt)
        elif rel == "has_suffix" and rt.lower() not in {x.lower() for x in sufs}:
            sufs.append(rt)
    if stems and (pres or sufs):
        parts = (
            [gloss_part(p, True, False, ecdict_gloss) for p in pres[:2]]
            + [gloss_part(s, False, False, ecdict_gloss) for s in stems[:2]]
            + [gloss_part(sx, False, True, ecdict_gloss) for sx in sufs[:2]]
        )
        # Ensure at least one stem has a Chinese gloss or foreign link below is better
        if any("（" in x for x in parts):
            atype = "构词" if pres else "派生"
            return f"{' + '.join(parts)}{tail}", atype

    # 2. Compound / blend
    comp_parts = [rt for _, rel, rl, rt in edges if rel in {"compound_of", "blend_of", "portmanteau_of"} and rl.lower() == "english" and rt.lower() != hw]
    uniq = []
    for p in comp_parts:
        if p.lower() not in {x.lower() for x in uniq}:
            uniq.append(p)
        if len(uniq) == 2:
            break
    if len(uniq) == 2:
        g1 = gloss_part(uniq[0], False, False, ecdict_gloss)
        g2 = gloss_part(uniq[1], False, False, ecdict_gloss)
        return f"合成词：{g1} + {g2}{tail}", "复合"

    # 3. Genuine non-English origin chain (prefer Latin/Greek/Old French/Old English)
    lang_edges = [
        e for e in edges
        if e[1] in {"borrowed_from", "learned_borrowing_from", "semi_learned_borrowing_from", "inherited_from", "derived_from", "from"}
        and e[2].lower() != "english"
        and is_good_hop(e[3], e[2])
    ]
    if lang_edges:
        def score(x):
            return (
                x[0],
                0 if x[2].lower() in {"latin", "ancient greek", "old french", "middle french", "french", "old english", "middle english", "old norse", "arabic", "german", "italian", "spanish", "dutch"} else 1,
                len(x[3]),
            )
        _, rel1, lang1, term1 = sorted(lang_edges, key=score)[0]
        l1 = zh_lang(lang1)
        chain = [(l1, term1)]
        cur_key = (lang1.lower(), term1.lower())
        if cur_key in ancestors:
            cand2 = [a for a in ancestors[cur_key] if a[3].lower() not in {hw, term1.lower()} and zh_lang(a[2]) != l1 and a[2].lower() != "proto-indo-european"]
            if cand2:
                _, _, lang2, term2 = sorted(cand2, key=score)[0]
                chain.append((zh_lang(lang2), term2))
        if len(chain) == 2:
            (la, ta), (lb, tb) = chain
            if la in {"中古英语", "古法语", "中古法语", "盎格鲁-诺曼语", "法语"}:
                return f"源自{lb} {tb}，经{la} {ta}进入英语{tail}", "词源"
            return f"源自{la} {ta}（追溯至{lb} {tb}）{tail}", "词源"
        verb = "借自" if "borrow" in rel1 else "源自"
        return f"{verb}{l1} {term1}{tail}", "词源"

    # 4. Clip / back-formation
    clip = next(((r, t) for _, r, rl, t in edges if r in {"clip_of", "back_formation_from", "back-formation_from"} and rl.lower() == "english" and t.lower() != hw), None)
    if clip:
        kind = "截短词" if clip[0] == "clip_of" else "逆构词"
        return f"{kind}：由 {gloss_part(clip[1], False, False, ecdict_gloss)} 演变而来{tail}", "词源"

    return None


def main() -> int:
    t0 = time.perf_counter()
    t6 = CET6_JS.read_text(encoding="utf-8")
    compact, _ = json.JSONDecoder().raw_decode(t6, re.search(r"window\.CET6_DATA_COMPACT\s*=\s*(\{)", t6).start(1))
    defaults = compact.get("defaults") or {}
    w6 = [{**defaults, **s} for s in compact["words"]]

    hollow_words = {}
    bare_root_words = {}
    for x in w6:
        hw = str(x.get("word") or "").strip().lower()
        a = str(x.get("analysis") or "").strip()
        if re.search(r"含前缀\s+[^，,]+，结合词干演变而来", a):
            hollow_words[hw] = x
        elif re.match(r"^词根\s+[^（]+（[^）]+）(?:\s*->\s*[^。]+)?。$", a):
            bare_root_words[hw] = x

    targets = set(hollow_words.keys()) | set(bare_root_words.keys())
    print(f"[deboil] hollow={len(hollow_words)}, bare_root={len(bare_root_words)}, union={len(targets)}")

    # Pass 1: etymology.csv edges for targets
    keep_rels = {
        "has_prefix", "has_prefix_with_root", "has_suffix", "compound_of", "blend_of",
        "portmanteau_of", "borrowed_from", "learned_borrowing_from", "semi_learned_borrowing_from",
        "inherited_from", "derived_from", "from", "clip_of", "back_formation_from", "back-formation_from",
    }
    direct_en: dict[str, list[tuple[int, str, str, str]]] = defaultdict(list)
    hop1_nodes: set[tuple[str, str]] = set()
    with open(CSV_PATH, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["lang"] != "English":
                continue
            tl = (row["term"] or "").strip().lower()
            if tl not in targets:
                continue
            rel = (row["reltype"] or "").strip().lower()
            if rel not in keep_rels:
                continue
            rl = (row["related_lang"] or "").strip()
            rt = clean_term(row["related_term"] or "")
            if not rt:
                continue
            direct_en[tl].append((REL_PRIORITY.get(rel, 12), rel, rl, rt))
            if rl and rl != "English" and rel not in {"has_prefix", "has_suffix", "has_prefix_with_root"}:
                hop1_nodes.add((rl.lower(), rt.lower()))

    # Pass 2: 1-step ancestor edges for hop1_nodes
    ancestors: dict[tuple[str, str], list[tuple[int, str, str, str]]] = defaultdict(list)
    with open(CSV_PATH, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = ((row["lang"] or "").strip().lower(), (row["term"] or "").strip().lower())
            if key not in hop1_nodes:
                continue
            rel = (row["reltype"] or "").strip().lower()
            if rel not in {"inherited_from", "borrowed_from", "learned_borrowing_from", "semi_learned_borrowing_from", "derived_from", "from"}:
                continue
            rl = (row["related_lang"] or "").strip()
            rt = clean_term(row["related_term"] or "")
            if not is_good_hop(rt, rl) or (rl.lower() == key[0] and rt.lower() == key[1]):
                continue
            ancestors[key].append((REL_PRIORITY.get(rel, 10), rel, rl, rt))

    print(f"[deboil] Scanned etymology.csv in {time.perf_counter()-t0:.1f}s (matched={len(direct_en)}/{len(targets)})")

    ecdict_gloss = load_ecdict_short_glosses()
    upgrades: dict[str, dict[str, str]] = dict(SPECIFIC_ANALYSIS_FIXES)
    stats = Counter()

    # 1. Upgrade ALL 112 hollow-prefix words (prefer Wiktionary origin/affixation!)
    for hw in sorted(hollow_words.keys()):
        if hw in upgrades:
            continue
        x = hollow_words[hw]
        meaning = str(x.get("meaning") or "")
        # Clean OCR in target gloss
        meaning = meaning.replace("公开谴贝", "公开谴责").replace("非常咼兴", "非常高兴")
        res = format_from_db(hw, meaning, direct_en.get(hw, []), ancestors, ecdict_gloss)
        if res:
            upgrades[hw] = {"analysis": res[0], "analysis_type": res[1]}
            stats["hollow_db_upgraded"] += 1
        else:
            stats["hollow_left"] += 1

    # 2. Upgrade ALL 604 bare-root words (prefer honest root bracketing -> Wiktionary affix/origin!)
    for hw in sorted(bare_root_words.keys()):
        if hw in upgrades:
            continue
        x = bare_root_words[hw]
        meaning = str(x.get("meaning") or "")
        tg = clean_target_gloss(meaning)
        tail = f" -> {tg}。" if tg else "。"
        rtoks, rgloss = parse_root_variants(str(x.get("root") or ""))
        br = try_bracket_word(hw, rtoks, rgloss)
        if br:
            # Prefer bracketed `前缀 + 词根 + 后缀` when exact root matches!
            upgrades[hw] = {"analysis": f"{br[0]}{tail}", "analysis_type": br[1]}
            stats["bare_root_bracketed"] += 1
            continue
        res = format_from_db(hw, meaning, direct_en.get(hw, []), ancestors, ecdict_gloss)
        if res:
            # If we have a real Chinese root meaning and the DB result is Latin/French origin, append root note cleanly when helpful
            txt, atype = res
            if atype == "词源" and rtoks and rgloss and "源自" in txt and rtoks[0] not in txt.lower():
                txt = txt.replace(tail, f"（同根 {rtoks[0]}：{rgloss}）{tail}")
            upgrades[hw] = {"analysis": txt, "analysis_type": atype}
            stats["bare_root_db_upgraded"] += 1
        else:
            stats["bare_root_kept_atomic"] += 1

    payload = {
        "meta": {
            "stats": dict(stats),
            "total_upgrades": len(upgrades),
        },
        "meaning_fixes": SPECIFIC_MEANING_FIXES,
        "analysis_upgrades": upgrades,
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[deboil] Saved {OUT_JSON} ({OUT_JSON.stat().st_size/1024:.1f} KB)")
    print(json.dumps(payload["meta"], ensure_ascii=False, indent=2))
    print("\nSample hollow upgrades (12):")
    for hw in sorted(hollow_words)[:12]:
        print(f"  {hw:16s} [{upgrades.get(hw,{}).get('analysis_type','')}] {upgrades.get(hw,{}).get('analysis','(unmatched)')}")
    print("\nSample bare-root upgrades (18):")
    for hw in sorted(bare_root_words)[:18]:
        print(f"  {hw:16s} [{upgrades.get(hw,{}).get('analysis_type','')}] {upgrades.get(hw,{}).get('analysis','(atomic)')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
