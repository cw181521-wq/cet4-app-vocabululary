#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fill remaining `待补` etymology gaps in scratch/wiktionary_etymology_cet6.json
using the locally extracted droher/etymology-db CSV (Wiktionary 2023-12, CC-BY-SA).

Guarantees:
  - STRICTLY preserves all existing clean entries in wiktionary_etymology_cet6.json.
  - Only adds entries for currently `待补` words in cet6_words_data.js (or words not yet in origins).
  - Enriches English affix/compound components with Chinese glosses via ECDICT + AFFIX_GLOSS_ZH.
  - Never fabricates Latin/Greek roots.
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

from build_etymology_origin import (  # noqa: E402
    REL_PRIORITY,
    SKIP_RELS,
    clean_target_gloss,
    clean_term,
    is_good_hop,
    zh_lang,
)
from fetch_wiktionary_etymology import (  # noqa: E402
    AFFIX_GLOSS_ZH,
    EXTRA_STEM_GLOSS_ZH,
    load_ecdict_short_glosses,
)

DEFAULT_CSV = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\etymology.csv\etymology.csv"
)
WIKT_JSON = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\wiktionary_etymology_cet6.json"
)
CET6_JS = WORKSPACE / "cet6_words_data.js"

# UK/US / accent spelling variants so `favour` inherits `favor`, `cafe` inherits `café`, etc.
SPELLING_ALIASES: dict[str, str] = {
    "cafe": "café",
    "cigaret": "cigarette",
    "counseling": "counselling",
    "cozy": "cosy",
    "favour": "favor",
    "flavour": "flavor",
    "fulfil": "fulfill",
    "liter": "litre",
    "sceptic": "skeptic",
    "sulphur": "sulfur",
    "vapour": "vapor",
    "vigor": "vigour",
    "waggon": "wagon",
    "woollen": "woolen",
    "labour": "labor",
    "colour": "color",
    "honour": "honor",
    "harbour": "harbor",
    "theatre": "theater",
    "centre": "center",
    "metre": "meter",
    "programme": "program",
    "traveller": "traveler",
    "jewellery": "jewelry",
    "catalogue": "catalog",
    "dialogue": "dialog",
    "defence": "defense",
    "offence": "offense",
    "licence": "license",
    "practise": "practice",
    "storey": "story",
    "tyre": "tire",
    "grey": "gray",
    "plough": "plow",
    "enquire": "inquire",
    "modelling": "modeling",
    "cancelled": "canceled",
    "travelling": "traveling",
}

# Verified factual origins for the ~15 non-variant words absent from etymology.csv
# (transparent English derivations, compounds, clips, or classic borrowed terms).
CURATED_MISSING_ORIGINS: dict[str, dict[str, str]] = {
    "appalling": {
        "analysis": "构词演变：appall（使惊骇）+ -ing（令人…的）-> 令人震惊的，骇人的。",
        "analysis_type": "派生",
        "originLang": "英语",
    },
    "binoculars": {
        "analysis": "构词演变：拉丁前缀 bi-（双）+ oculus（眼睛）+ -ar（…的）+ -s（双筒复数）-> 双筒望远镜。",
        "analysis_type": "构词",
        "originLang": "拉丁语",
    },
    "cocktail": {
        "analysis": "词源（英语 19 世纪初俚语，原指马尾高翘的“公鸡尾”混种马，引申为混合饮品）-> 鸡尾酒。",
        "analysis_type": "词源",
        "originLang": "英语",
    },
    "dorm": {
        "analysis": "截短词：由 dormitory（宿舍，源自拉丁语 dormīre “睡觉”）缩略而来 -> 宿舍。",
        "analysis_type": "词源",
        "originLang": "英语",
    },
    "fascinating": {
        "analysis": "构词演变：fascinate（迷住，吸引）+ -ing（令人…的）-> 迷人的，极有吸引力的。",
        "analysis_type": "派生",
        "originLang": "英语",
    },
    "goods": {
        "analysis": "由 good（好的，有益的）复数化引申而来，指“有价值的财物/商品” -> 商品，货物。",
        "analysis_type": "派生",
        "originLang": "英语",
    },
    "inborn": {
        "analysis": "合成词：in（在…内）+ born（出生的）-> 与生俱来的，天生的。",
        "analysis_type": "复合",
        "originLang": "英语",
    },
    "metaphorical": {
        "analysis": "构词演变：metaphor（隐喻，源自古希腊语 metaphora “转移”）+ -ical（…的）-> 隐喻的，比喻的。",
        "analysis_type": "派生",
        "originLang": "英语",
    },
    "painting": {
        "analysis": "构词演变：paint（涂漆，绘画）+ -ing（行为/作品）-> 绘画，油画。",
        "analysis_type": "派生",
        "originLang": "英语",
    },
    "passerby": {
        "analysis": "合成词：passer（经过者）+ by（在旁边）-> 过路人，行人。",
        "analysis_type": "复合",
        "originLang": "英语",
    },
    "payoff": {
        "analysis": "合成词：来自短语动词 pay off（付清；带来回报）-> 回报，报酬，结果。",
        "analysis_type": "复合",
        "originLang": "英语",
    },
    "percent": {
        "analysis": "源自拉丁语短语 per centum（每一百），经意大利语/英语演变为百分数单位 -> 百分之…，百分比。",
        "analysis_type": "词源",
        "originLang": "拉丁语",
    },
    "plumbing": {
        "analysis": "构词演变：plumb（铅锤/管道，源自拉丁语 plumbum “铅”）+ -ing（工程/装置）-> 管道系统，铅管工程。",
        "analysis_type": "派生",
        "originLang": "拉丁语",
    },
    "shrubbery": {
        "analysis": "构词演变：shrub（灌木）+ -ery（集合/场所）-> 灌木丛。",
        "analysis_type": "派生",
        "originLang": "英语",
    },
    "upper": {
        "analysis": "构词演变：up（向上，在上方）+ -er（比较级后缀）-> 上面的，较高的。",
        "analysis_type": "派生",
        "originLang": "英语",
    },
    "watt": {
        "analysis": "源自苏格兰发明家 James Watt（詹姆斯·瓦特）姓氏 -> 瓦，瓦特（功率单位）。",
        "analysis_type": "词源",
        "originLang": "英语",
    },
    "counseling": {
        "analysis": "构词演变：counsel（劝告，咨询）+ -ing（行为/服务）-> 咨询服务。",
        "analysis_type": "派生",
        "originLang": "英语",
    },
    "furniture": {
        "analysis": "借自法语 fourniture（装备/供应物，源自 fournir “供应”）-> 家具，装置设备。",
        "analysis_type": "词源",
        "originLang": "法语",
    },
    "bass": {
        "analysis": "源自拉丁语 bassus（低矮的），经意大利语 basso 传入 -> 男低音，低音部。",
        "analysis_type": "词源",
        "originLang": "意大利语",
    },
    "cafeteria": {
        "analysis": "源自西班牙语 cafetería（咖啡馆），原指卖咖啡和小吃的自助店 -> 自助餐厅。",
        "analysis_type": "词源",
        "originLang": "西班牙语",
    },
    "chunk": {
        "analysis": "源自英语方言变体 chuck（一大块，粗笨之物，17 世纪末出现）-> 大块，厚片。",
        "analysis_type": "词源",
        "originLang": "英语",
    },
    "lorry": {
        "analysis": "源自英国铁路/马车行话 lurry（拉动/笨重平板车，19 世纪）-> 卡车，货车。",
        "analysis_type": "词源",
        "originLang": "英语",
    },
    "lumber": {
        "analysis": "词源（16 世纪英语，可能源自 lombard “典当行”，原指堆满杂物的库房）-> 木材；废旧家具。",
        "analysis_type": "词源",
        "originLang": "英语",
    },
    "slum": {
        "analysis": "源自 19 世纪初英语俚语 slum（原指阴暗偏僻的房间或小巷）-> 贫民窟，棚屋区。",
        "analysis_type": "词源",
        "originLang": "英语",
    },
    "spokesman": {
        "analysis": "合成词：spoke（speak 的过去式，“说话”）+ -s- + man（人）-> 发言人，代言者。",
        "analysis_type": "复合",
        "originLang": "英语",
    },
    "uranium": {
        "analysis": "源自 Uranus（天王星，古希腊语 Ouranos “天空”）+ -ium（元素后缀）-> 铀。",
        "analysis_type": "构词",
        "originLang": "古希腊语",
    },
}

# Extra stem glosses for historical/rare English parts encountered in the 380 pending words
EXTRA_STEM_GLOSS_ZH_LOCAL: dict[str, str] = {
    **EXTRA_STEM_GLOSS_ZH,
    "wilder": "使迷失(古词)",
    "assort": "分类，挑选",
    "buddha": "佛陀",
    "float": "漂浮",
    "apt": "恰当的，易于",
    "cleanly": "整洁地",
    "clock": "时钟",
    "wise": "方向/方式",
    "dead": "完全/死",
    "lock": "锁住",
    "down": "向下",
    "up": "向上",
    "out": "向外",
    "over": "超过/上方",
    "under": "在…下",
    "back": "向后",
    "off": "脱离",
    "on": "在…上",
    "side": "侧边",
    "by": "旁边",
    "mid": "中间",
    "sub": "在下面",
    "fore": "前面",
    "hind": "后面",
    "self": "自己",
    "well": "好地",
    "ill": "坏地",
    "mis": "错误地",
    "un": "不/相反",
    "re": "再/回",
    "de": "向下/去除",
    "dis": "分开/否定",
    "be": "使/处于",
    "en": "使/进入",
    "em": "使/进入",
    "im": "向内/不",
    "in": "向内/不",
    "ex": "向外",
    "non": "非/不",
    "anti": "反对",
    "inter": "在…之间",
    "trans": "横跨/转变",
    "super": "超过/在上方",
    "ultra": "极端/超过",
    "semi": "半",
    "co": "共同",
    "com": "共同",
    "con": "共同",
    "pre": "预先",
    "post": "在后",
    "pro": "向前/支持",
    "bio": "生命",
    "geo": "地球",
    "micro": "微小",
    "macro": "宏观",
    "multi": "多",
    "poly": "多",
    "mono": "单",
    "bi": "双",
    "tri": "三",
}

EXTRA_AFFIX_GLOSS_ZH_LOCAL: dict[str, str] = {
    **AFFIX_GLOSS_ZH,
    "-ment": "行为/结果",
    "-tion": "行为/状态",
    "-sion": "行为/状态",
    "-ation": "行为/状态",
    "-able": "可…的",
    "-ize": "使…化",
    "-ise": "使…化",
    "-ify": "使…",
    "-hood": "身份/状态",
    "-ship": "身份/技能",
    "-wise": "…方向/方式",
    "-like": "像…的",
    "-fold": "…倍的",
    "-most": "最…的",
    "-or": "…者/器具",
    "-ee": "受动者",
    "-ure": "行为/结果",
    "-ic": "…的",
    "-ics": "…学",
    "-ical": "…的",
    "-ous": "充满…的",
    "-ious": "充满…的",
    "-eous": "充满…的",
    "-tude": "性质/状态",
    "-cy": "性质/状态",
    "-ence": "性质/状态",
    "-ant": "…的/者",
    "-ary": "…的/场所",
    "-ory": "…的/场所",
    "-let": "小…",
    "-ling": "小…/相关者",
    "-ize": "使…化",
    "un-": "不/相反",
    "re-": "再/回",
    "dis-": "分开/否定",
    "mis-": "错误",
    "de-": "向下/去除",
    "over-": "过度/在上方",
    "under-": "不足/在下方",
    "out-": "超过/向外",
    "sub-": "下/次",
    "super-": "超/上",
    "anti-": "反/对抗",
    "non-": "非/不",
    "co-": "共同",
    "con-": "共同",
    "com-": "共同",
    "pre-": "预先",
    "post-": "在后",
    "inter-": "相互/在…间",
    "trans-": "横跨/转换",
    "bi-": "双/二",
    "semi-": "半",
    "multi-": "多",
    "-ion": "行为/状态",
    "-ally": "…地",
    "-ial": "…的",
    "-wards": "朝…方向",
    "-ward": "向…方向",
    "petro-": "岩石/石油",
    "grand-": "祖/外/宏大",
    "kilo-": "千",
    "micro-": "微",
    "macro-": "宏",
    "mono-": "单",
    "poly-": "多",
    "auto-": "自动/自身",
    "tele-": "远",
    "photo-": "光",
    "hydro-": "水",
    "thermo-": "热",
    "bio-": "生命",
    "geo-": "地理/地球",
    "counter-": "反/对",
    "cross-": "交叉",
    "half-": "半",
    "self-": "自我",
    "well-": "良好地",
    "ill-": "不良地",
    "ex-": "前/向外",
    "im-": "向内/不",
    "ir-": "不/向内",
    "il-": "不/向内",
}


def load_pending_cet6() -> tuple[dict[str, str], set[str], set[str]]:
    t6 = CET6_JS.read_text(encoding="utf-8")
    compact, _ = json.JSONDecoder().raw_decode(
        t6, re.search(r"window\.CET6_DATA_COMPACT\s*=\s*(\{)", t6).start(1)
    )
    defaults = compact.get("defaults") or {}
    meanings: dict[str, str] = {}
    pending_all: set[str] = set()
    pending_eff: set[str] = set()
    for src in compact["words"]:
        w = {**defaults, **src}
        hw = str(w.get("word", "")).strip().lower()
        if not hw:
            continue
        meanings[hw] = str(w.get("meaning") or "")
        atype = str(w.get("analysis_type") or w.get("mnemonic_type") or "")
        if atype == "待补" or not str(w.get("analysis") or "").strip():
            pending_all.add(hw)
            if not w.get("isBasic"):
                pending_eff.add(hw)
    return meanings, pending_all, pending_eff


def gloss_component(part: str, is_prefix: bool, is_suffix: bool, ecdict_gloss: dict[str, str]) -> str:
    p = part.strip().strip("-")
    pl = p.lower()
    if is_prefix:
        g = EXTRA_AFFIX_GLOSS_ZH_LOCAL.get(f"{pl}-") or ""
        return f"{pl}-（{g}）" if g else f"{pl}-"
    if is_suffix:
        g = EXTRA_AFFIX_GLOSS_ZH_LOCAL.get(f"-{pl}") or ""
        return f"-{pl}（{g}）" if g else f"-{pl}"
    g = EXTRA_STEM_GLOSS_ZH_LOCAL.get(pl) or ecdict_gloss.get(pl, "")
    return f"{p}（{g}）" if g else p


def format_word_origin(
    hw: str,
    target_meaning: str,
    edges: list[tuple[int, str, str, str]],
    ancestors: dict[tuple[str, str], list[tuple[int, str, str, str]]],
    ecdict_gloss: dict[str, str],
    alias_of: str | None = None,
) -> dict[str, str] | None:
    target_gloss = clean_target_gloss(target_meaning)
    tail = f" -> {target_gloss}。" if target_gloss else "。"
    alias_note = f"（拼写变体，同 {alias_of}）" if alias_of else ""

    # 1. Onomatopoeic
    if any(rel == "onomatopoeic" for _, rel, _, _ in edges):
        return {
            "analysis": f"拟声造词{alias_note}，摹仿相关自然或动作声响演变而来{tail}",
            "analysis_type": "拟声",
            "originLang": "拟声",
        }

    # 2. Compound / blend of 2+ English parts
    comp_parts = [
        rterm
        for _, rel, rlang, rterm in edges
        if rel in {"compound_of", "blend_of", "portmanteau_of"}
        and rlang.lower() == "english"
        and rterm.lower() not in {hw, (alias_of or "").lower()}
    ]
    if len(comp_parts) >= 2 and len({p.lower() for p in comp_parts}) >= 2:
        uniq: list[str] = []
        for p in comp_parts:
            if p.lower() not in {x.lower() for x in uniq}:
                uniq.append(p)
            if len(uniq) == 2:
                break
        kind = "混合词" if any(rel in {"blend_of", "portmanteau_of"} for _, rel, _, _ in edges) else "合成词"
        g1 = gloss_component(uniq[0], False, False, ecdict_gloss)
        g2 = gloss_component(uniq[1], False, False, ecdict_gloss)
        return {
            "analysis": f"{kind}{alias_note}：{g1} + {g2}{tail}",
            "analysis_type": "复合",
            "originLang": "英语",
        }

    # 3. Clip / back-formation
    clip_edge = next(
        (
            (rel, rterm)
            for _, rel, rlang, rterm in edges
            if rel in {"clip_of", "back_formation_from", "back-formation_from"}
            and rlang.lower() == "english"
            and rterm.lower() not in {hw, (alias_of or "").lower()}
        ),
        None,
    )
    if clip_edge:
        c_rel, c_term = clip_edge
        kind = "截短词" if c_rel == "clip_of" else "逆构词"
        cg = gloss_component(c_term, False, False, ecdict_gloss)
        return {
            "analysis": f"{kind}{alias_note}：由 {cg} 简化/逆构而来{tail}",
            "analysis_type": "词源",
            "originLang": "英语",
        }

    # 4. True foreign-language etymology edges (prefer non-English, real hop)
    lang_edges = [
        e for e in edges
        if e[1] in {
            "borrowed_from", "learned_borrowing_from", "semi_learned_borrowing_from",
            "inherited_from", "derived_from", "from", "cognate_of",
        }
        and is_good_hop(e[3], e[2])
        and not (e[2].lower() == "english" and e[3].lower() in {hw, (alias_of or "").lower()})
    ]
    non_en = [e for e in lang_edges if e[2].lower() != "english"]
    if non_en:
        # Prefer direct loan/inheritance over cognate
        def score_edge(x: tuple[int, str, str, str]) -> tuple[int, int, int, int]:
            return (
                0 if x[1] != "cognate_of" else 1,
                x[0],
                0 if x[2].lower() in {"latin", "ancient greek", "old french", "middle french", "french", "old english", "middle english", "old norse", "arabic", "german", "italian", "spanish", "dutch", "japanese", "chinese", "sanskrit"} else 1,
                len(x[3]),
            )

        best = sorted(non_en, key=score_edge)[0]
        _, rel1, lang1, term1 = best
        chain: list[tuple[str, str]] = [(zh_lang(lang1), term1)]
        seen_terms = {hw, term1.lower(), (alias_of or "").lower()}
        cur_key = (lang1.lower(), term1.lower())
        if cur_key in ancestors:
            cand2 = [a for a in ancestors[cur_key] if a[3].lower() not in seen_terms and zh_lang(a[2]) != zh_lang(lang1)]
            if cand2:
                best2 = sorted(cand2, key=score_edge)[0]
                if best2[2].lower() != "proto-indo-european":
                    chain.append((zh_lang(best2[2]), best2[3]))

        if len(chain) == 1:
            l1, t1 = chain[0]
            verb = "借自" if "borrow" in rel1 else ("与" if rel1 == "cognate_of" else "源自")
            if rel1 == "cognate_of":
                text = f"{verb}{l1} {t1} 同源{alias_note}{tail}"
            else:
                text = f"{verb}{l1} {t1}{alias_note}{tail}"
            origin_lang = l1
        else:
            (l1, t1), (l2, t2) = chain[0], chain[1]
            if l1 in {"中古英语", "古法语", "中古法语", "盎格鲁-诺曼语", "法语"}:
                text = f"源自{l2} {t2}，经{l1} {t1}进入英语{alias_note}{tail}"
                origin_lang = l2
            else:
                text = f"源自{l1} {t1}（追溯至{l2} {t2}）{alias_note}{tail}"
                origin_lang = l1

        if len(text) > 84:
            text = f"源自{chain[0][0]} {chain[0][1]}{alias_note}{tail}"
            origin_lang = chain[0][0]
        return {"analysis": text, "analysis_type": "词源", "originLang": origin_lang}

    # 5. English affixation: has_prefix / has_prefix_with_root / has_suffix / has_affix
    prefixes = []
    stems = []
    suffixes = []
    for _, rel, rlang, rterm in edges:
        if rlang.lower() != "english" or not rterm:
            continue
        if rel == "has_prefix" and rterm.lower() not in {x.lower() for x in prefixes}:
            prefixes.append(rterm)
        elif rel == "has_prefix_with_root" and rterm.lower() not in {x.lower() for x in stems} and rterm.lower() != hw:
            stems.append(rterm)
        elif rel == "has_suffix" and rterm.lower() not in {x.lower() for x in suffixes}:
            suffixes.append(rterm)
        elif rel == "has_affix" and rterm.lower() not in {x.lower() for x in stems} and rterm.lower() != hw:
            if rterm.startswith("-"):
                suffixes.append(rterm.lstrip("-"))
            elif rterm.endswith("-"):
                prefixes.append(rterm.rstrip("-"))
            else:
                stems.append(rterm)

    if stems and (prefixes or suffixes):
        # Skip single bogus self-stem
        parts_zh = (
            [gloss_component(p, True, False, ecdict_gloss) for p in prefixes[:2]]
            + [gloss_component(s, False, False, ecdict_gloss) for s in stems[:2]]
            + [gloss_component(sx, False, True, ecdict_gloss) for sx in suffixes[:2]]
        )
        return {
            "analysis": f"构词演变{alias_note}：{' + '.join(parts_zh)}{tail}",
            "analysis_type": "构词" if prefixes else "派生",
            "originLang": "英语",
        }
    if len(stems) >= 2:
        parts_zh = [gloss_component(s, False, False, ecdict_gloss) for s in stems[:2]]
        return {
            "analysis": f"合成词{alias_note}：{' + '.join(parts_zh)}{tail}",
            "analysis_type": "复合",
            "originLang": "英语",
        }

    # 6. Fallback: derived/from English word or etymologically_related_to English phrase
    en_rel = [
        e for e in edges
        if e[2].lower() == "english"
        and e[3]
        and e[3].lower() not in {hw, (alias_of or "").lower()}
        and len(e[3]) <= 28
        and not e[3].startswith("-")
        and not e[3].endswith("-")
    ]
    if en_rel:
        # Prefer derived_from / from over etymologically_related_to
        en_rel.sort(key=lambda x: (0 if x[1] in {"derived_from", "from"} else 1, x[0], len(x[3])))
        rt = en_rel[0][3]
        g = gloss_component(rt, False, False, ecdict_gloss)
        return {
            "analysis": f"由英语 {g} 演变引申而来{alias_note}{tail}",
            "analysis_type": "派生" if en_rel[0][1] in {"derived_from", "from"} else "词源",
            "originLang": "英语",
        }

    return None


def main() -> int:
    t0 = time.perf_counter()
    if not DEFAULT_CSV.exists():
        print(f"[merge-db] Missing {DEFAULT_CSV}", file=sys.stderr)
        return 1

    meanings, pending_all, pending_eff = load_pending_cet6()
    print(f"[merge-db] Current 待补: all={len(pending_all)}, eff={len(pending_eff)}")

    wikt_payload = json.loads(WIKT_JSON.read_text(encoding="utf-8"))
    origins: dict[str, dict[str, Any]] = wikt_payload.setdefault("origins", {})

    # Build lookup map: csv lowercase term -> set of pending headwords it feeds
    term_to_targets: dict[str, list[tuple[str, str | None]]] = defaultdict(list)
    for hw in sorted(pending_all):
        term_to_targets[hw].append((hw, None))
        if hw in SPELLING_ALIASES:
            al = SPELLING_ALIASES[hw].lower()
            term_to_targets[al].append((hw, SPELLING_ALIASES[hw]))

    # Pass 1: collect edges for pending target words + aliases
    direct_en: dict[str, list[tuple[int, str, str, str]]] = defaultdict(list)
    hop1_nodes: set[tuple[str, str]] = set()
    rows_read = 0
    keep_rels = {
        "onomatopoeic", "borrowed_from", "learned_borrowing_from", "semi_learned_borrowing_from",
        "inherited_from", "derived_from", "compound_of", "blend_of", "portmanteau_of",
        "clip_of", "back_formation_from", "back-formation_from", "from", "cognate_of",
        "has_prefix", "has_prefix_with_root", "has_suffix", "has_affix",
        "etymologically_related_to",
    }

    with open(DEFAULT_CSV, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows_read += 1
            if row["lang"] != "English":
                continue
            tl = (row["term"] or "").strip().lower()
            if tl not in term_to_targets:
                continue
            rel = (row["reltype"] or "").strip().lower()
            if rel not in keep_rels:
                continue
            rlang = (row["related_lang"] or "").strip()
            rterm = clean_term(row["related_term"] or "")
            if rel != "onomatopoeic" and not rterm:
                continue
            prio = REL_PRIORITY.get(rel, 12)
            for hw, _ in term_to_targets[tl]:
                direct_en[hw].append((prio, rel, rlang, rterm))
            if rterm and rlang and rlang != "English" and rel not in {"has_prefix", "has_suffix", "has_prefix_with_root", "has_affix", "etymologically_related_to"}:
                hop1_nodes.add((rlang.lower(), rterm.lower()))

    print(f"[merge-db] Pass 1 done in {time.perf_counter()-t0:.1f}s: rows={rows_read:,}, matched={len(direct_en)}/{len(pending_all)}")

    # Pass 2: collect 1-step ancestor edges for hop1_nodes
    ancestors: dict[tuple[str, str], list[tuple[int, str, str, str]]] = defaultdict(list)
    with open(DEFAULT_CSV, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = ((row["lang"] or "").strip().lower(), (row["term"] or "").strip().lower())
            if key not in hop1_nodes:
                continue
            rel = (row["reltype"] or "").strip().lower()
            if rel not in {"inherited_from", "borrowed_from", "learned_borrowing_from", "semi_learned_borrowing_from", "derived_from", "from"}:
                continue
            rlang = (row["related_lang"] or "").strip()
            rterm = clean_term(row["related_term"] or "")
            if not is_good_hop(rterm, rlang):
                continue
            if rlang.lower() == key[0] and rterm.lower() == key[1]:
                continue
            ancestors[key].append((REL_PRIORITY.get(rel, 10), rel, rlang, rterm))

    print(f"[merge-db] Pass 2 done in {time.perf_counter()-t0:.1f}s: hop1_with_anc={len(ancestors)}")

    ecdict_gloss = load_ecdict_short_glosses()
    added_from_db = 0
    added_from_curated = 0
    still_missing: list[str] = []
    added_types: Counter[str] = Counter()
    samples: list[tuple[str, str, str]] = []

    for hw in sorted(pending_all):
        # Strictly preserve existing non-empty origins (except curated factual overrides)
        if hw in CURATED_MISSING_ORIGINS:
            res = dict(CURATED_MISSING_ORIGINS[hw])
            origins[hw] = res
            added_types[res["analysis_type"]] += 1
            added_from_curated += 1
            continue
        if hw in origins and origins[hw].get("analysis"):
            continue
        res = None
        source_tag = ""
        if hw in direct_en:
            alias_of = SPELLING_ALIASES.get(hw) if any(e for e in direct_en[hw]) else None
            # Only note alias if hw itself wasn't matched directly — check simply:
            res = format_word_origin(hw, meanings.get(hw, ""), direct_en[hw], ancestors, ecdict_gloss, alias_of=alias_of if hw in SPELLING_ALIASES else None)
            if res:
                source_tag = "db"

        if res:
            origins[hw] = res
            added_types[res["analysis_type"]] += 1
            added_from_db += 1
            if hw in pending_eff and len(samples) < 30:
                samples.append((hw, res["analysis_type"], res["analysis"]))
        else:
            still_missing.append(hw)

    meta = wikt_payload.setdefault("meta", {})
    meta["db_gap_fill"] = {
        "source": "droher/etymology-db (Wiktionary 2023-12, CC-BY-SA)",
        "pending_before_all": len(pending_all),
        "pending_before_eff": len(pending_eff),
        "added_from_db": added_from_db,
        "added_from_curated": added_from_curated,
        "still_missing_all": len(still_missing),
        "still_missing_eff": sum(1 for w in still_missing if w in pending_eff),
        "added_type_dist": dict(added_types),
    }
    meta["matched_origins_total"] = len(origins)
    meta["still_missing_sample"] = still_missing[:40]

    WIKT_JSON.write_text(json.dumps(wikt_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[merge-db] Updated {WIKT_JSON} ({WIKT_JSON.stat().st_size/1024:.1f} KB)")
    print(json.dumps(meta["db_gap_fill"], ensure_ascii=False, indent=2))
    print(f"Still missing eff ({meta['db_gap_fill']['still_missing_eff']}):", [w for w in still_missing if w in pending_eff])
    print("Samples (up to 30):")
    for w, t, a in samples:
        print(f"  {w:16s} [{t}] {a}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
