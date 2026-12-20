#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Batch-fetch genuine English Wiktionary etymology wikitext (50 words/request)
for ONLY the remaining `待补` words in cet6_delta_eff, and parse Wiktionary
etymology templates into concise Chinese word-origin lines.

Output:
  C:/Users/Administrator/.gemini/antigravity/brain/0227b8cd-6c13-40d4-988b-61c71d140822/scratch/wiktionary_etymology_cet6.json
Raw wikitext cache (for instant idempotent re-parsing):
  C:/Users/Administrator/.gemini/antigravity/brain/0227b8cd-6c13-40d4-988b-61c71d140822/scratch/wiktionary_raw_cache.json
"""
from __future__ import annotations

import json
import pathlib
import re
import time
import urllib.parse
import urllib.request
from collections import Counter
from typing import Any

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
CET6_JS = WORKSPACE / "cet6_words_data.js"
RAW_CACHE = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\wiktionary_raw_cache.json"
)
ECDICT_CSV = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\ecdict.csv"
)
OUT_JSON = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\wiktionary_etymology_cet6.json"
)

# All 80 affixes appearing in Wiktionary 构词演变 entries -> concise Chinese gloss
AFFIX_GLOSS_ZH: dict[str, str] = {
    # Prefixes
    "a-": "在/向/加强",
    "al-": "全/全部",
    "ana-": "向上/回/再",
    "be-": "使/处于/加强",
    "di-": "二/双",
    "dia-": "穿过/对话",
    "em-": "使/进入",
    "en-": "使/进入",
    "ferro-": "铁",
    "for-": "远离/禁止/彻底",
    "fore-": "在前/预先",
    "hemi-": "半",
    "in-": "向内/否定",
    "mid-": "中间",
    "off-": "脱离/离开",
    "on-": "在…上/继续",
    "per-": "贯穿/彻底",
    "physio-": "生理/自然",
    "pro-": "向前/支持",
    "stereo-": "立体",
    "tri-": "三",
    "up-": "向上",
    # Suffixes
    "-age": "状态/集合",
    "-al": "…的/行为",
    "-an": "…的/人",
    "-ance": "状态/行为",
    "-ar": "…的/人",
    "-ate": "使…/…的",
    "-dom": "领域/状态",
    "-ed": "已…的/具有",
    "-el": "小/工具",
    "-en": "使变…/…制",
    "-ent": "…的/者",
    "-er": "…者/器具",
    "-ern": "…方的",
    "-ery": "场所/行为",
    "-ess": "女性",
    "-et": "小…",
    "-ever": "无论…",
    "-ey": "有…特质",
    "-ful": "充满…的",
    "-i": "复数/属",
    "-ian": "…的/专家",
    "-ible": "可…的",
    "-ic": "…的",
    "-illion": "大数单位",
    "-ine": "…的/物质",
    "-ing": "正在…/动名词",
    "-ish": "略带…的",
    "-ism": "主义/现象",
    "-ist": "…者/派",
    "-ity": "性质/状态",
    "-ium": "元素/场所",
    "-ive": "具有…性质",
    "-le": "反复/小/器具",
    "-less": "无…的",
    "-log": "言/学说",
    "-logical": "…学的",
    "-logue": "言说/记录",
    "-ly": "…地/…的",
    "-man": "…人",
    "-mate": "伴侣/同伴",
    "-more": "更…",
    "-ness": "性质/状态",
    "-on": "粒子/单元",
    "-ous": "充满…的",
    "-proof": "防…的",
    "-red": "状态/集合",
    "-ry": "场所/行为",
    "-s": "复数/副词",
    "-some": "易…的/令人…",
    "-ster": "…者",
    "-t": "结果/抽象名词",
    "-ter": "…者/器具",
    "-th": "状态/次序",
    "-tic": "…的",
    "-ty": "性质/状态",
    "-ward": "向…方向",
    "-ware": "器具/制品",
    "-y": "…的/状态",
}

# Fallback short glosses for historical/rare English stems not in ECDICT
EXTRA_STEM_GLOSS_ZH: dict[str, str] = {
    "bide": "等待，停留",
    "bere": "大麦(古词)",
    "ell": "前臂/古长度单位",
    "bow": "弯曲/弓",
    "lore": "传统知识",
    "ware": "警惕/制品",
    "kin": "亲属，同类",
    "loft": "高处，阁楼",
    "awk": "反方向的/笨拙",
    "tray": "托盘/古法语“出卖”",
    "adays": "在白天(古词)",
    "romant": "浪漫/罗曼司",
    "sprink": "洒/喷",
    "alūmen": "明矾",
    "alumen": "明矾",
}

_ECDICT_GLOSS_CACHE: dict[str, str] = {}


def load_ecdict_short_glosses() -> dict[str, str]:
    global _ECDICT_GLOSS_CACHE
    if _ECDICT_GLOSS_CACHE:
        return _ECDICT_GLOSS_CACHE
    import csv as _csv
    cache: dict[str, str] = {}
    if ECDICT_CSV.exists():
        with open(ECDICT_CSV, "r", encoding="utf-8", newline="") as f:
            for row in _csv.DictReader(f):
                wl = (row.get("word") or "").strip().lower()
                tr = (row.get("translation") or "").strip()
                if wl and tr and wl not in cache and wl.isalpha() and len(wl) <= 22:
                    # Quick compact gloss (first sense, max 8 chars)
                    line = tr.replace("\\n", "\n").splitlines()[0]
                    line = re.sub(r"^(?:[a-zA-Z]{1,6}\.\s*)+", "", line)
                    line = re.sub(r"\[[^\]]+\]\s*", "", line)
                    line = re.sub(r"[（(][^）)]*[）)]", "", line)
                    first = re.split(r"[，,;；]", line)[0].strip()
                    if first and len(first) <= 10:
                        cache[wl] = first
    _ECDICT_GLOSS_CACHE = cache
    return cache


def gloss_component(token: str) -> str:
    """Attach concise Chinese meaning to an affix or English component word."""
    raw = (token or "").strip()
    if not raw:
        return raw
    # Strip Wiktionary #Etymology_1 / #Adverb anchors
    raw = raw.split("#")[0].strip()
    if "," in raw:
        raw = raw.split(",")[0].strip()
    low = raw.lower()
    if low in AFFIX_GLOSS_ZH:
        return f"{raw}({AFFIX_GLOSS_ZH[low]})"
    if low in EXTRA_STEM_GLOSS_ZH:
        return f"{raw}({EXTRA_STEM_GLOSS_ZH[low]})"
    # Try exact lookup in ECDICT
    ec = load_ecdict_short_glosses()
    if low in ec:
        return f"{raw}({ec[low]})"
    # Try stripped hyphen if e.g. 'a-' or '-ward' missed
    stripped = low.strip("-")
    if stripped in EXTRA_STEM_GLOSS_ZH:
        return f"{raw}({EXTRA_STEM_GLOSS_ZH[stripped]})"
    if stripped in ec and not (raw.startswith("-") or raw.endswith("-")):
        return f"{raw}({ec[stripped]})"
    return raw


def clean_inline_en_gloss(g: str) -> str:
    s = (g or "").strip()
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\[\[[^|\]]*\|?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[\[.*$", "", s)  # drop any truncated unclosed wikilink
    s = s.replace("]]", "").replace("[[", "")
    s = s.split("#")[0]
    s = re.sub(r"'''?", "", s)
    s = re.sub(r"\{\{[^}]*\}\}", "", s)
    s = s.strip(" ,.;:()\"'")
    if not s or "=" in s or len(s) > 36:
        return ""
    # Trim verbose lists to first concise meaning
    first = re.split(r"[;,]", s)[0].strip()
    if len(first) > 26:
        first = " ".join(first.split()[:4])
    return first

# Wiktionary ISO / custom language codes -> concise Chinese
LANG_CODE_ZH: dict[str, str] = {
    "ang": "古英语",
    "enm": "中古英语",
    "en": "英语",
    "fro": "古法语",
    "frm": "中古法语",
    "fr": "法语",
    "xno": "盎格鲁-诺曼语",
    "la": "拉丁语",
    "la-med": "中世纪拉丁语",
    "la-lat": "晚期拉丁语",
    "la-vul": "通俗拉丁语",
    "la-new": "新拉丁语",
    "grc": "古希腊语",
    "el": "希腊语",
    "non": "古诺尔斯语",
    "gmw-pro": "原始西日耳曼语",
    "gem-pro": "原始日耳曼语",
    "ine-pro": "原始印欧语",
    "de": "德语",
    "gmh": "中古高地德语",
    "goh": "古高地德语",
    "nds": "低地德语",
    "nl": "荷兰语",
    "dum": "中古荷兰语",
    "it": "意大利语",
    "es": "西班牙语",
    "pt": "葡萄牙语",
    "ar": "阿拉伯语",
    "fa": "波斯语",
    "sa": "梵语",
    "hi": "印地语",
    "he": "希伯来语",
    "ja": "日语",
    "zh": "汉语",
    "ru": "俄语",
    "tr": "土耳其语",
    "sco": "苏格兰语",
    "gd": "苏格兰盖尔语",
    "ga": "爱尔兰语",
    "cy": "威尔士语",
    "sga": "古爱尔兰语",
    "sv": "瑞典语",
    "da": "丹麦语",
    "no": "挪威语",
    "cs": "捷克语",
    "pl": "波兰语",
    "hu": "匈牙利语",
    "ms": "马来语",
    "ta": "泰米尔语",
    "yi": "意第绪语",
    "fi": "芬兰语",
    "is": "冰岛语",
    "ca": "加泰罗尼亚语",
    "oc": "奥克语",
    "pro": "古普罗旺斯语",
    "mul": "跨语言",
    "ML.": "中世纪拉丁语",
    "LL.": "晚期拉丁语",
    "VL.": "通俗拉丁语",
    "NL.": "新拉丁语",
    "OF.": "古法语",
    "MF.": "中古法语",
    "OE.": "古英语",
    "ME.": "中古英语",
}

SKIP_LANGS = {"ine-pro", "gem-pro", "gmw-pro"}  # skip ultra-abstract PIE unless nothing else exists

# Priority for picking meaningful origin language hops
LANG_NICE_RANK = {
    "la": 0, "grc": 0, "ang": 0, "ar": 0, "non": 0, "fro": 1, "fr": 1, "it": 1,
    "es": 1, "pt": 1, "de": 1, "nl": 1, "la-med": 1, "la-lat": 1, "la-new": 1,
    "la-vul": 1, "frm": 2, "xno": 2, "enm": 3, "sa": 1, "fa": 1, "ja": 1, "zh": 1,
    "ru": 1, "tr": 1, "he": 1, "hi": 1, "sco": 2, "ga": 2, "gd": 2, "cy": 2,
    "sv": 2, "da": 2, "no": 2, "dum": 2, "gmh": 2, "goh": 2, "el": 1,
}

# Brief English->Chinese hints only ignored; keep clean glosses short or omit English gloss
_TPL_RE = re.compile(r"\{\{([^{}]+)\}\}")
_CJK_BAD = re.compile(r"[\x00-\x1f\x7f<>]")


def get_pending_words() -> tuple[list[str], dict[str, str]]:
    txt = CET6_JS.read_text(encoding="utf-8")
    compact, _ = json.JSONDecoder().raw_decode(txt, re.search(r"window\.CET6_DATA_COMPACT\s*=\s*(\{)", txt).start(1))
    defaults = compact.get("defaults") or {}
    pool = [dict(defaults, **src) for src in compact["words"]]
    delta_eff = [pool[i] for i in compact["packs"]["cet6_delta"]["ids"] if not pool[i].get("isBasic")]
    pending = []
    meanings = {}
    for w in delta_eff:
        hw = w["word"].strip().lower()
        meanings[hw] = str(w.get("meaning") or "")
        if not str(w.get("analysis") or "").strip() or w.get("analysis_type") == "待补":
            pending.append(hw)
    return sorted(set(pending)), meanings


def clean_target_gloss(meaning: str, max_len: int = 12) -> str:
    s = (meaning or "").strip()
    if not s:
        return ""
    s = re.sub(r"^(?:[a-zA-Z]{1,6}\.\s*(?:[&/]\s*[a-zA-Z]{1,6}\.)*\s*)+", "", s)
    s = re.sub(r"\s+(?:adj|adv|prep|conj|pron|num|art|int|interj|vt|vi|n|v)\.?$", "", s, flags=re.I)
    s = re.sub(r"[（(][^）)]*[）)]", "", s)
    s = re.sub(r"\[[^\]]*\]", "", s)
    parts = [p.strip() for p in re.split(r"[；;，,]", s) if p.strip()]
    out = "，".join(parts[:2]) if parts else ""
    if len(out) > max_len:
        out = parts[0][:max_len]
    return out.strip("，；、。")


def zh_lang(code: str) -> str:
    c = (code or "").strip()
    if c in LANG_CODE_ZH:
        return LANG_CODE_ZH[c]
    cl = c.lower()
    if cl in LANG_CODE_ZH:
        return LANG_CODE_ZH[cl]
    if cl.startswith("la"):
        return "拉丁语"
    if cl.startswith("grc") or cl.startswith("gkm"):
        return "古希腊语"
    if cl.startswith("fr"):
        return "法语"
    if cl.startswith("de") or cl.startswith("gmh") or cl.startswith("goh"):
        return "德语"
    if cl.startswith("en"):
        return "古英语"
    return ""


def clean_term(t: str) -> str:
    s = (t or "").strip()
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\[\[[^|\]]*\|?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[\[.*$", "", s)  # drop any truncated unclosed wikilink
    s = s.replace("]]", "").replace("[[", "")
    s = s.split("#")[0]
    s = re.sub(r"'''?", "", s)
    s = s.split("#")[0]  # strip #Etymology_1 / #Adverb anchors
    if "," in s:
        s = s.split(",")[0]
    s = s.strip(" ,.;:()\"'")
    if not s or s == "-" or len(s) > 28:
        return ""
    if _CJK_BAD.search(s):
        return ""
    # Skip template params like alt=... or t=...
    if "=" in s:
        return ""
    return s


def extract_etym_section(wt: str) -> str:
    if not wt:
        return ""
    m_en = re.search(r"(?m)^==\s*English\s*==\s*\n([\s\S]*?)(?=\n==[^=]|\Z)", wt)
    if not m_en:
        return ""
    en_sec = m_en.group(1)
    # Pick first Etymology section (or Etymology 1)
    m_et = re.search(r"(?m)^===+\s*Etymology[^\n]*\n([\s\S]*?)(?=\n===|\Z)", en_sec)
    if not m_et:
        return ""
    text = m_et.group(1)
    # Remove <ref>...</ref> and HTML comments
    text = re.sub(r"<ref[^>]*>[\s\S]*?</ref>", "", text)
    text = re.sub(r"<ref[^>]*/>", "", text)
    text = re.sub(r"<!--[\s\S]*?-->", "", text)
    return text.strip()[:900]


def fetch_batches(words: list[str], raw_cache: dict[str, str]) -> dict[str, str]:
    todo = [w for w in words if w not in raw_cache]
    if not todo:
        print(f"[wikt] All {len(words)} words already cached.")
        return raw_cache
    batch_size = 50
    total_batches = (len(todo) + batch_size - 1) // batch_size
    print(f"[wikt] Fetching {len(todo)} words in {total_batches} batches of {batch_size} ...")
    t0 = time.perf_counter()
    fetched = 0
    for bi in range(total_batches):
        chunk = todo[bi * batch_size : (bi + 1) * batch_size]
        params = urllib.parse.urlencode({
            "action": "query",
            "titles": "|".join(chunk),
            "prop": "revisions",
            "rvprop": "content",
            "rvslots": "main",
            "format": "json",
            "formatversion": "2",
            "redirects": "1",
        })
        url = f"https://en.wiktionary.org/w/api.php?{params}"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "MorphoVocabStudyTool/1.0 (personal offline vocabulary study)"},
        )
        ok = False
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=25) as r:
                    data = json.loads(r.read().decode("utf-8"))
                # Track redirects & normalization
                norm_map = {n["to"]: n["from"] for n in data.get("query", {}).get("normalized", [])}
                redir_map = {rd["to"]: rd["from"] for rd in data.get("query", {}).get("redirects", [])}
                for pg in data.get("query", {}).get("pages", []):
                    title = pg.get("title", "")
                    revs = pg.get("revisions") or []
                    wt = revs[0].get("slots", {}).get("main", {}).get("content", "") if revs else ""
                    et_sec = extract_etym_section(wt)
                    raw_cache[title.lower()] = et_sec
                    if title in redir_map:
                        raw_cache[redir_map[title].lower()] = et_sec
                    if title in norm_map:
                        raw_cache[norm_map[title].lower()] = et_sec
                for w in chunk:
                    raw_cache.setdefault(w, "")
                fetched += len(chunk)
                ok = True
                break
            except Exception as e:
                err_s = str(e)
                wait_s = 6.0 * (attempt + 1) if "429" in err_s else 2.0 * (attempt + 1)
                print(f"  [retry {attempt+1}] batch {bi+1}/{total_batches} ({err_s[:45]}), sleep {wait_s:.0f}s")
                time.sleep(wait_s)
        if not ok:
            # Don't poison cache with "" on transient 429 failure
            pass
        if (bi + 1) % 5 == 0 or bi == total_batches - 1:
            RAW_CACHE.write_text(json.dumps(raw_cache, ensure_ascii=False), encoding="utf-8")
            print(f"  progress: {bi+1}/{total_batches} batches ({fetched}/{len(todo)} words) in {time.perf_counter()-t0:.1f}s")
        time.sleep(2.2)
    return raw_cache


def parse_etymology(word: str, et_sec: str, meaning: str) -> dict[str, str] | None:
    if not et_sec:
        return None
    target_gloss = clean_target_gloss(meaning)
    tail = f" -> {target_gloss}。" if target_gloss else "。"

    # Collect parsed templates
    tpls = _TPL_RE.findall(et_sec)
    if not tpls:
        return None

    # 1. Onomatopoeic check
    for raw in tpls:
        name = raw.split("|")[0].strip().lower()
        if name in {"onomatopoeic", "onom", "imitative"}:
            return {
                "analysis": f"拟声造词，摹仿相关自然或动作声响演变而来{tail}",
                "analysis_type": "拟声",
                "originLang": "拟声",
            }

    # 2. Explicit compound / blend / portmanteau
    for raw in tpls:
        parts = [p.strip() for p in raw.split("|")]
        name = parts[0].lower()
        if name in {"compound", "com", "blend", "portmanteau"} and len(parts) >= 4:
            if parts[1].lower() == "en":
                ws = [clean_term(p) for p in parts[2:] if not p.startswith(("t", "alt", "nocat", "pos", "gloss", "tr", "lit", "id")) and "=" not in p]
                ws = [x for x in ws if x and x.lower() != word and not x.startswith("-")]
                if len(ws) >= 2:
                    kind = "混合词" if name in {"blend", "portmanteau"} else "合成词"
                    return {
                        "analysis": f"{kind}：{gloss_component(ws[0])} + {gloss_component(ws[1])}{tail}",
                        "analysis_type": "复合",
                        "originLang": "英语",
                    }

    # 3. Clipping / back-formation
    for raw in tpls:
        parts = [p.strip() for p in raw.split("|")]
        name = parts[0].lower()
        if name in {"clipping", "clip", "back-formation", "back-form", "bf"} and len(parts) >= 3:
            if parts[1].lower() == "en":
                src = clean_term(parts[2])
                if src and src.lower() != word:
                    kind = "截短词" if name in {"clipping", "clip"} else "逆构词"
                    return {
                        "analysis": f"{kind}：由 {gloss_component(src)} 简化/逆构而来{tail}",
                        "analysis_type": "词源",
                        "originLang": "英语",
                    }

    # 4. Etymon template fallback: {{etymon|en|:bor|la-med:algebra|tree=1}}
    etymon_hops: list[tuple[str, str, str]] = []
    for raw in tpls:
        parts = [p.strip() for p in raw.split("|")]
        if parts[0].lower() == "etymon":
            for p in parts[2:]:
                if ":" in p and not p.startswith(":") and "=" not in p:
                    lc, tm = p.split(":", 1)
                    zl = zh_lang(lc)
                    ct = clean_term(tm)
                    if zl and ct and lc.lower() not in SKIP_LANGS:
                        etymon_hops.append((lc.lower(), zl, ct))

    # 5. Affix / suffix / prefix English morphology (e.g. {{af|en|a-|shore}} or {{suffix|en|care|less}})
    for raw in tpls:
        parts = [p.strip() for p in raw.split("|")]
        name = parts[0].lower()
        if name in {"af", "affix", "suf", "suffix", "pre", "prefix", "confix"} and len(parts) >= 4:
            if parts[1].lower() == "en":
                items = [clean_term(p) for p in parts[2:] if "=" not in p]
                c_items = [x for x in items if x and len(x) <= 20]
                if len(c_items) >= 2 and name in {"af", "affix", "confix"}:
                    return {
                        "analysis": f"构词演变：{gloss_component(c_items[0])} + {gloss_component(c_items[1])}{tail}",
                        "analysis_type": "构词",
                        "originLang": "英语",
                    }
                if name in {"pre", "prefix"} and len(c_items) >= 2:
                    p0 = c_items[0] if c_items[0].endswith("-") else c_items[0] + "-"
                    return {
                        "analysis": f"构词演变：{gloss_component(p0)} + {gloss_component(c_items[1])}{tail}",
                        "analysis_type": "构词",
                        "originLang": "英语",
                    }
                if name in {"suf", "suffix"} and len(c_items) >= 2:
                    s1 = c_items[1] if c_items[1].startswith("-") else "-" + c_items[1]
                    return {
                        "analysis": f"构词演变：{gloss_component(c_items[0])} + {gloss_component(s1)}{tail}",
                        "analysis_type": "构词",
                        "originLang": "英语",
                    }

    # 6. Collect historical lineage hops: {{inh|...}}, {{bor|...}}, {{der|...}}, {{lbor|...}}, {{slbor|...}}, {{m|...}}
    hops: list[tuple[int, str, str, str, str, str]] = []  # (order_idx, rel, lang_code, zh_lang, term, en_gloss)
    seen_pairs: set[tuple[str, str]] = set()
    for idx, raw in enumerate(tpls):
        parts = [p.strip() for p in raw.split("|")]
        name = parts[0].lower().rstrip("+")
        if name not in {"inh", "bor", "der", "lbor", "slbor", "m", "mention", "cognate", "cog", "uder"}:
            continue
        if name in {"cog", "cognate"}:
            continue
        en_gloss = ""
        # Extract named t=/gloss= if present
        for p in parts:
            if p.startswith(("t=", "gloss=")):
                en_gloss = clean_inline_en_gloss(p.split("=", 1)[1])
                break
        pos_parts = [p for p in parts if "=" not in p]
        if name in {"m", "mention"}:
            if len(pos_parts) < 3:
                continue
            lc = pos_parts[1].strip()
            tm = clean_term(pos_parts[3] if len(pos_parts) >= 4 and pos_parts[3] else pos_parts[2])
            if not en_gloss and len(pos_parts) >= 5 and pos_parts[4]:
                en_gloss = clean_inline_en_gloss(pos_parts[4])
        else:
            if len(pos_parts) < 4:
                continue
            lc = pos_parts[2].strip()
            tm = clean_term(pos_parts[4] if len(pos_parts) >= 5 and pos_parts[4] else pos_parts[3])
            if not en_gloss and len(pos_parts) >= 6 and pos_parts[5]:
                en_gloss = clean_inline_en_gloss(pos_parts[5])
        if not tm or tm.lower() == word or lc.lower() in SKIP_LANGS or lc.lower() == "en":
            continue
        zl = zh_lang(lc)
        if not zl:
            continue
        key = (zl, tm.lower())
        if key in seen_pairs:
            continue
        seen_pairs.add(key)
        hops.append((idx, name, lc.lower(), zl, tm, en_gloss))

    if not hops and etymon_hops:
        lc, zl, ct = etymon_hops[0]
        return {
            "analysis": f"源自{zl} {ct}{tail}",
            "analysis_type": "词源",
            "originLang": zl,
        }
    if not hops:
        return None

    def is_stem_stub(t: str) -> bool:
        return t.endswith("-") or t.startswith("-")

    clean_hops = [h for h in hops if not is_stem_stub(h[4])] or hops
    bridge = None
    root_hop = None
    for h in clean_hops:
        _, rel, lc, zl, tm, gl = h
        if bridge is None and zl in {"中古英语", "古法语", "中古法语", "盎格鲁-诺曼语", "法语"}:
            bridge = h
        if root_hop is None and zl in {"拉丁语", "中世纪拉丁语", "晚期拉丁语", "通俗拉丁语", "新拉丁语", "古希腊语", "古英语", "古诺尔斯语", "阿拉伯语", "意大利语", "西班牙语", "德语", "荷兰语", "梵语", "波斯语", "日语", "汉语", "俄语"}:
            root_hop = h

    def fmt_term(h: tuple[int, str, str, str, str, str], with_gloss: bool = True) -> str:
        t_str = h[4]
        g_str = h[5]
        if with_gloss and g_str:
            return f"{t_str}（原义: {g_str}）"
        return t_str

    if root_hop and bridge and root_hop[3] != bridge[3]:
        text = f"源自{root_hop[3]} {fmt_term(root_hop)}，经{bridge[3]} {bridge[4]} 进入英语{tail}"
        origin_lang = root_hop[3]
    elif root_hop:
        verb = "借自" if root_hop[1] in {"bor", "lbor", "slbor"} else "源自"
        text = f"{verb}{root_hop[3]} {fmt_term(root_hop)}{tail}"
        origin_lang = root_hop[3]
    else:
        first = clean_hops[0]
        verb = "借自" if first[1] in {"bor", "lbor", "slbor"} else "源自"
        text = f"{verb}{first[3]} {fmt_term(first)}{tail}"
        origin_lang = first[3]

    if len(text) > 96:
        best = root_hop or clean_hops[0]
        text = f"源自{best[3]} {fmt_term(best, with_gloss=True)}{tail}"
        if len(text) > 96:
            text = f"源自{best[3]} {best[4]}{tail}"
        origin_lang = best[3]

    return {
        "analysis": text,
        "analysis_type": "词源",
        "originLang": origin_lang,
    }


def main() -> int:
    pending, meanings = get_pending_words()
    raw_cache: dict[str, str] = {}
    if RAW_CACHE.exists():
        raw_cache = json.loads(RAW_CACHE.read_text(encoding="utf-8"))
    target_words = sorted(set(pending) | set(raw_cache.keys()))
    print(f"[wikt] Pending in cet6_delta_eff: {len(pending)} | Total w/ cache: {len(target_words)}")
    raw_cache = fetch_batches(target_words, raw_cache)
    RAW_CACHE.write_text(json.dumps(raw_cache, ensure_ascii=False), encoding="utf-8")

    # Fill meanings map for ALL cached words from cet6_words_data.js
    txt = CET6_JS.read_text(encoding="utf-8")
    compact, _ = json.JSONDecoder().raw_decode(txt, re.search(r"window\.CET6_DATA_COMPACT\s*=\s*(\{)", txt).start(1))
    defaults = compact.get("defaults") or {}
    for src in compact["words"]:
        hw = str(src.get("word", "")).strip().lower()
        if hw:
            meanings.setdefault(hw, str(src.get("meaning") or defaults.get("meaning") or ""))

    origins: dict[str, dict[str, str]] = {}
    type_dist: Counter[str] = Counter()
    lang_dist: Counter[str] = Counter()
    unmatched: list[str] = []

    for w in target_words:
        parsed = parse_etymology(w, raw_cache.get(w, ""), meanings.get(w, ""))
        if parsed:
            origins[w] = parsed
            type_dist[parsed["analysis_type"]] += 1
            lang_dist[parsed["originLang"]] += 1
        else:
            unmatched.append(w)

    payload = {
        "meta": {
            "source": "English Wiktionary Action API (CC-BY-SA)",
            "requested_words": len(target_words),
            "matched_origins": len(origins),
            "coverage_pct": round(len(origins) / len(pending) * 100, 1) if pending else 0,
            "unmatched_count": len(unmatched),
            "type_dist": dict(type_dist),
            "top_origin_langs": lang_dist.most_common(15),
        },
        "origins": origins,
        "unmatched_sample": unmatched[:40],
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(payload["meta"], ensure_ascii=False, indent=2))
    print(f"[wikt] Saved -> {OUT_JSON} ({OUT_JSON.stat().st_size/1024:.1f} KB)")
    for s in ["abide", "abolish", "abort", "algebra", "album", "alas", "ale", "aloft", "amiable", "akin", "abreast", "adolescent", "agony", "aide", "ail", "deafen", "diesel", "dialog", "unilateral"]:
        if s in origins:
            print(f"  SAMPLE {s:12s} [{origins[s]['analysis_type']}] {origins[s]['analysis']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
