#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deterministic builder for high-precision reading paraphrase clusters.

Reads:
  - cet6_words_data.js (cet6_exam_5300)
  - words_data.js (3,137 CET-4 core words)

Writes:
  - paraphrase_clusters.js defining window.MORPHO_PARAPHRASE_CLUSTERS = {
      clusters: [ { id, label, words: [...] } ],
      wordToClusters: { "<word>": [id, ...] }
    }
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
from collections import Counter, defaultdict
from typing import Any

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS_DIR = WORKSPACE / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_roots as ar  # noqa: E402

OUT_JS = WORKSPACE / "paraphrase_clusters.js"

# Overly generic / polysemous hubs that produce noisy hairball clusters
GENERIC_STOP_WORDS = {
    "a", "an", "the", "be", "do", "have", "make", "get", "go", "come", "take", "give",
    "put", "set", "run", "keep", "use", "say", "tell", "see", "look", "find", "know",
    "good", "bad", "big", "small", "old", "new", "long", "short", "high", "low", "hot",
    "cold", "right", "left", "well", "hard", "fast", "slow", "true", "real", "free",
    "full", "open", "close", "nice", "fine", "fair", "sure", "safe", "easy", "busy",
    "way", "thing", "time", "day", "year", "man", "men", "woman", "person", "people",
    "part", "place", "point", "line", "form", "hand", "head", "body", "face", "eye",
    "side", "case", "type", "kind", "sort", "bit", "lot", "end", "top", "front", "back",
    "down", "out", "off", "over", "up", "home", "room", "life", "world", "word", "work",
    "play", "show", "turn", "move", "hold", "call", "fall", "rise", "lead", "mean",
    "mind", "base", "mark", "post", "note", "fact", "idea", "plan", "step", "rate",
    "rank", "rule", "sign", "spot", "term", "test", "view", "area", "pass", "stay",
    "stop", "start", "leave", "bring", "carry", "reach", "check", "touch", "serve",
    "bear", "beat", "catch", "drop", "fill", "fix", "hear", "hit", "lay", "let", "live",
    "meet", "need", "pay", "read", "seem", "talk", "try", "want", "win", "ask", "add",
    "act", "air", "art", "bar", "box", "car", "cut", "draw", "even", "just", "more",
    "most", "much", "very", "like", "same", "such", "some", "each", "both", "half",
    "other", "first", "last", "next", "past", "best", "main", "own", "odd", "one", "two",
    "light", "dark", "clean", "clear", "plain", "round", "flat", "deep", "wide", "poor",
    "rich", "wild", "dead", "sick", "glad", "kind", "dear", "warm", "cool", "soft",
    "loud", "thin", "thick", "heavy", "quiet", "quick", "early", "late", "still",
    "issue", "matter", "sense", "power", "force", "value", "level", "order", "state",
    "break", "pull", "push", "pick", "send", "stand", "wait", "walk", "eat", "sit",
    "spend", "cost", "earn", "buy", "sell", "loss", "lose", "fail", "miss", "save",
    "help", "care", "hope", "wish", "love", "hate", "fear", "hurt", "kill", "die",
    "fire", "land", "game", "team", "book", "page", "news", "film", "song", "food",
    "water", "wind", "rain", "snow", "heat", "cold", "name", "number", "group", "class",
    "house", "door", "wall", "road", "town", "city", "tree", "star", "moon", "sun",
    "dog", "cat", "bird", "fish", "red", "blue", "green", "black", "white", "gold",
    "yes", "no", "not", "all", "any", "few", "yet", "now", "here", "there", "when",
    "what", "who", "how", "why", "where", "which", "while", "into", "from", "with",
    "about", "after", "under", "above", "below", "between", "through", "across",
    "away", "along", "around", "again", "once", "soon", "ever", "never", "always",
    "often", "only", "also", "then", "than", "this", "that", "these", "those",
    "little", "great", "large", "small", "young", "able", "ready", "wrong", "whole",
    "second", "third", "single", "double", "common", "normal", "simple", "direct",
    "public", "social", "local", "human", "total", "final", "major", "minor", "short",
    "strong", "weak", "sharp", "rough", "smooth", "fresh", "empty", "heavy", "sweet",
    "dry", "wet", "raw", "bare", "pure", "neat", "tidy", "tight", "loose", "still",
    "piece", "share", "stock", "grade", "stage", "scale", "range", "shift", "shape",
    "space", "place", "track", "train", "drive", "ride", "press", "touch", "count",
    "match", "cover", "block", "frame", "board", "stick", "strip", "sheet", "plate",
    "glass", "paper", "stone", "metal", "money", "price", "worth", "score", "bound",
    "mount", "stand", "pitch", "plant", "sound", "voice", "noise", "light", "shade",
    "flash", "spark", "burst", "crash", "crack", "snap", "clip", "slip", "slide",
    "swing", "twist", "bend", "fold", "wrap", "pack", "lock", "shut", "tie", "knot",
    "hang", "lift", "raise", "lower", "roll", "spin", "flow", "pour", "wash", "wipe",
    "blow", "burn", "cook", "grow", "feed", "wear", "tear", "rip", "dig", "cut",
    "saw", "mix", "stir", "shake", "press", "rub", "tap", "pat", "nod", "wave",
    "throw", "toss", "fling", "cast", "shot", "shoot", "aim", "hit", "strike", "kick",
    "jump", "leap", "rush", "dash", "run", "race", "chase", "hunt", "hide", "seek",
    "watch", "stare", "gaze", "peep", "scan", "read", "write", "draw", "paint", "print",
    "copy", "sign", "date", "file", "list", "sort", "pack", "load", "dump", "drop",
    "pop", "tip", "top", "dip", "fit", "suit", "pair", "link", "join", "bind",
    "deal", "gift", "lend", "rent", "hire", "fund", "bill", "fine", "tax", "fee",
    "win", "lose", "beat", "tied", "draw", "quit", "rest", "wake", "sleep", "dream",
}

# Known UK/US or trivial orthographic variant pairs to exclude from paraphrase edges
SPELLING_PAIRS = {
    ("favour", "favor"), ("honour", "honor"), ("colour", "color"), ("centre", "center"),
    ("practise", "practice"), ("vapour", "vapor"), ("labour", "labor"), ("behaviour", "behavior"),
    ("neighbour", "neighbor"), ("humour", "humor"), ("vigour", "vigor"), ("rigour", "rigor"),
    ("analyse", "analyze"), ("realise", "realize"), ("organise", "organize"), ("criticise", "criticize"),
    ("recognise", "recognize"), ("summarise", "summarize"), ("emphasise", "emphasize"),
    ("apologise", "apologize"), ("catalogue", "catalog"), ("dialogue", "dialog"),
    ("programme", "program"), ("theatre", "theater"), ("fibre", "fiber"), ("metre", "meter"),
    ("litre", "liter"), ("tyre", "tire"), ("grey", "gray"), ("plough", "plow"),
    ("cheque", "check"), ("jewellery", "jewelry"), ("traveller", "traveler"),
    ("defence", "defense"), ("offence", "offense"), ("licence", "license"),
    ("aluminium", "aluminum"), ("homogenous", "homogeneous"), ("amid", "amidst"),
    ("whilst", "while"), ("towards", "toward"), ("amongst", "among"),
    ("enquiry", "inquiry"), ("enquire", "inquire"), ("distil", "distill"),
    ("fulfil", "fulfill"), ("skilful", "skillful"), ("wilful", "willful"),
    ("aeroplane", "airplane"), ("sceptical", "skeptical"), ("reflexion", "reflection"),
    ("storey", "story"), ("judgement", "judgment"), ("acknowledgement", "acknowledgment"),
}
SPELLING_PAIR_SET = {tuple(sorted(p)) for p in SPELLING_PAIRS}

# Manual high-value curated CET-4/CET-6 reading paraphrase seeds (all verified in-bank)
CURATED_SEEDS: list[tuple[str, list[str]]] = [
    ("重要/关键", ["important", "crucial", "vital", "essential", "significant", "critical"]),
    ("增加/飙升", ["increase", "boost", "surge", "soar", "escalate", "augment"]),
    ("减少/削减", ["decrease", "reduce", "diminish", "curtail", "decline", "shrink"]),
    ("缓解/减轻", ["alleviate", "ease", "relieve", "mitigate", "lessen"]),
    ("加剧/恶化", ["aggravate", "exacerbate", "worsen", "deteriorate", "intensify"]),
    ("阻碍/抑制", ["hinder", "obstruct", "impede", "hamper", "inhibit"]),
    ("促进/推动", ["promote", "foster", "facilitate", "stimulate", "accelerate"]),
    ("遵守/遵循", ["abide", "adhere", "comply", "conform", "obey"]),
    ("忽略/漠视", ["ignore", "neglect", "disregard", "overlook", "omit"]),
    ("消除/根除", ["eliminate", "eradicate", "abolish", "extinguish", "remove"]),
    ("充足/丰富", ["abundant", "ample", "plentiful", "sufficient", "adequate"]),
    ("稀缺/不足", ["scarce", "deficient", "insufficient", "inadequate", "shortage"]),
    ("明显/显著", ["obvious", "evident", "apparent", "conspicuous", "prominent", "striking"]),
    ("模糊/含糊", ["ambiguous", "vague", "obscure", "unclear", "indefinite"]),
    ("普遍/广泛", ["widespread", "prevalent", "universal", "extensive", "pervasive"]),
    ("永久/持续", ["perpetual", "permanent", "eternal", "constant", "enduring"]),
    ("短暂/瞬间", ["temporary", "transient", "brief", "fleeting", "momentary"]),
    ("准确/精确", ["accurate", "precise", "exact", "specific", "definite"]),
    ("脆弱/易损", ["fragile", "vulnerable", "delicate", "feeble", "brittle"]),
    ("复杂/精密", ["complex", "complicated", "intricate", "sophisticated", "elaborate"]),
    ("赞扬/推崇", ["praise", "acclaim", "commend", "applaud", "compliment"]),
    ("批评/指责", ["criticize", "condemn", "denounce", "reproach", "scold"]),
    ("支持/赞同", ["support", "endorse", "advocate", "back", "favour"]),
    ("反对/抵制", ["oppose", "resist", "object", "defy", "protest"]),
    ("表明/证明", ["indicate", "demonstrate", "reveal", "illustrate", "signify"]),
    ("预测/预料", ["predict", "forecast", "anticipate", "foresee", "expect"]),
    ("维持/保持", ["maintain", "sustain", "preserve", "retain", "conserve"]),
    ("破坏/摧毁", ["destroy", "devastate", "ruin", "demolish", "wreck"]),
    ("损害/削弱", ["damage", "harm", "impair", "undermine", "mar"]),
    ("产生/引发", ["generate", "produce", "trigger", "spark", "yield"]),
    ("适应/调整", ["adapt", "adjust", "accommodate", "modify", "tailor"]),
    ("限制/约束", ["limit", "restrict", "constrain", "confine", "curb"]),
    ("评估/衡量", ["evaluate", "assess", "estimate", "measure", "quantify"]),
    ("调查/探究", ["investigate", "examine", "explore", "probe", "inspect"]),
    ("强调/凸显", ["emphasize", "stress", "highlight", "underscore", "accent"]),
    ("解释/阐明", ["explain", "clarify", "illustrate", "illuminate", "interpret"]),
    ("避免/规避", ["avoid", "evade", "avert", "escape", "dodge"]),
    ("克服/征服", ["overcome", "conquer", "surmount", "prevail", "defeat"]),
    ("导致/招致", ["cause", "induce", "incur", "prompt", "provoke"]),
    ("解决/处理", ["solve", "resolve", "settle", "tackle", "address"]),
    ("承认/认可", ["admit", "acknowledge", "confess", "recognize", "concede"]),
    ("拒绝/驳回", ["reject", "refuse", "decline", "dismiss", "deny"]),
    ("怀疑/存疑", ["doubt", "question", "suspect", "skeptical", "dubious"]),
    ("确信/断言", ["assert", "claim", "allege", "affirm", "declare"]),
    ("迫使/强迫", ["force", "compel", "oblige", "urge", "coerce"]),
    ("允许/许可", ["allow", "permit", "authorize", "approve", "grant"]),
    ("禁止/遏制", ["ban", "forbid", "prohibit", "veto", "taboo"]),
    ("合并/整合", ["combine", "merge", "integrate", "unify", "unite"]),
    ("分离/隔离", ["separate", "divide", "isolate", "segregate", "detach"]),
    ("替代/取代", ["replace", "substitute", "displace", "supersede"]),
    ("利用/开发", ["use", "utilize", "exploit", "harness", "deploy"]),
    ("依赖/依靠", ["rely", "depend", "count", "lean"]),
    ("面临/遭遇", ["confront", "encounter", "undergo", "experience", "suffer"]),
    ("包含/涵盖", ["include", "contain", "comprise", "consist", "encompass"]),
    ("吸收/吸引", ["absorb", "assimilate", "immerse", "attract", "lure"]),
    ("分配/划拨", ["allocate", "allot", "assign", "distribute", "delegate"]),
    ("纠正/修正", ["correct", "rectify", "revise", "amend", "reform"]),
    ("威胁/危及", ["threaten", "endanger", "jeopardize", "imperil", "intimidate"]),
    ("隐藏/掩盖", ["hide", "conceal", "mask", "disguise", "suppress"]),
    ("暴露/揭露", ["expose", "reveal", "uncover", "disclose", "unveil"]),
    ("吸引/迷住", ["fascinate", "intrigue", "captivate", "engage", "charm"]),
    ("模仿/仿效", ["imitate", "emulate", "mimic", "copy", "duplicate"]),
    ("繁荣/兴旺", ["prosper", "thrive", "flourish", "boom"]),
    ("衰退/萎缩", ["decline", "recession", "slump", "stagnate", "dwindle"]),
    ("灾难/危机", ["disaster", "catastrophe", "crisis", "calamity", "tragedy"]),
    ("困难/困境", ["difficulty", "hardship", "obstacle", "barrier", "dilemma"]),
    ("优势/好处", ["advantage", "benefit", "merit", "asset", "virtue"]),
    ("缺点/缺陷", ["disadvantage", "drawback", "defect", "flaw", "shortcoming"]),
    ("特征/属性", ["feature", "characteristic", "trait", "attribute", "property"]),
    ("结果/后果", ["result", "consequence", "outcome", "effect", "impact"]),
    ("原因/根源", ["reason", "cause", "origin", "factor", "source"]),
    ("方法/途径", ["method", "approach", "means", "strategy", "technique"]),
    ("证据/证明", ["evidence", "proof", "indication", "symptom", "clue"]),
    ("标准/准则", ["standard", "criterion", "norm", "benchmark", "guideline"]),
    ("趋势/倾向", ["trend", "tendency", "inclination", "drift", "shift"]),
    ("动机/激励", ["motive", "incentive", "impetus", "stimulus", "impulse"]),
    ("礼貌/礼仪", ["etiquette", "courtesy", "manner", "protocol", "politeness"]),
    ("谦逊/礼貌", ["modest", "humble", "courteous", "polite", "respectful"]),
    ("傲慢/自负", ["arrogant", "haughty", "conceited", "vain", "proud"]),
    ("勤奋/认真", ["diligent", "conscientious", "industrious", "painstaking", "scrupulous"]),
    ("谨慎/审慎", ["cautious", "prudent", "careful", "discreet", "wary"]),
    ("严厉/苛刻", ["strict", "severe", "harsh", "rigorous", "stern"]),
    ("温和/宽容", ["mild", "gentle", "moderate", "tolerant", "lenient"]),
    ("敏捷/精明", ["shrewd", "clever", "sharp", "acute", "keen"]),
    ("愚蠢/荒谬", ["absurd", "ridiculous", "foolish", "stupid", "silly"]),
    ("微不足道", ["trivial", "negligible", "petty", "insignificant", "marginal"]),
    ("巨大/庞大", ["huge", "enormous", "immense", "massive", "vast", "gigantic"]),
    ("极佳/卓越", ["excellent", "superb", "splendid", "outstanding", "remarkable"]),
    ("恶劣/可怕", ["awful", "terrible", "appalling", "dreadful", "horrible"]),
    ("有害/不利", ["harmful", "adverse", "detrimental", "destructive", "toxic"]),
    ("有益/有利", ["beneficial", "favorable", "profitable", "constructive", "positive"]),
    ("独特/新颖", ["unique", "distinctive", "original", "novel", "innovative"]),
    ("传统/常规", ["traditional", "conventional", "classic", "customary", "orthodox"]),
    ("现代/当代", ["modern", "contemporary", "current", "present", "recent"]),
    ("独立/自主", ["independent", "autonomous", "sovereign", "self-sufficient"]),
    ("合法/正当", ["legal", "legitimate", "valid", "lawful", "justified"]),
    ("公平/公正", ["fair", "just", "impartial", "objective", "equitable"]),
    ("自愿/热切", ["eager", "keen", "willing", "enthusiastic", "ardent"]),
    ("犹豫/不情愿", ["reluctant", "hesitant", "averse", "unwilling"]),
    ("疲劳/筋疲力尽", ["tired", "exhausted", "fatigued", "weary", "worn"]),
    ("渴望/向往", ["crave", "yearn", "long", "desire", "aspire"]),
    ("愤怒/愤慨", ["angry", "furious", "indignant", "outraged", "irritated"]),
    ("焦虑/担忧", ["anxious", "worried", "uneasy", "apprehensive", "nervous"]),
    ("沮丧/失望", ["depressed", "disappointed", "dismayed", "discouraged", "frustrated"]),
    ("惊讶/震惊", ["surprised", "astonished", "amazed", "shocked", "stunned"]),
    ("困惑/迷惑", ["confused", "puzzled", "bewildered", "perplexed", "baffled"]),
    ("坚持/执着", ["persist", "persevere", "insist", "endure", "continue"]),
    ("放弃/抛弃", ["abandon", "desert", "forsake", "quit", "relinquish"]),
    ("欺骗/误导", ["deceive", "cheat", "mislead", "trick", "betray"]),
    ("保护/捍卫", ["protect", "defend", "guard", "shield", "safeguard"]),
    ("威胁/恐吓", ["threaten", "menace", "intimidate", "bully", "frighten"]),
    ("聚集/汇集", ["gather", "assemble", "collect", "converge", "accumulate"]),
    ("分散/传播", ["scatter", "disperse", "spread", "diffuse", "distribute"]),
    ("波动/摇摆", ["fluctuate", "vary", "shift", "swing", "oscillate"]),
    ("稳固/稳定", ["stable", "steady", "firm", "solid", "secure"]),
    ("混乱/动荡", ["chaotic", "turbulent", "unstable", "disorderly", "volatile"]),
    ("明确/详述", ["specify", "define", "detail", "elaborate", "articulate"]),
    ("概括/总结", ["summarize", "conclude", "outline", "condense", "digest"]),
    ("反驳/驳斥", ["refute", "rebut", "contradict", "counter", "dispute"]),
    ("争论/冲突", ["argue", "debate", "dispute", "quarrel", "conflict"]),
    ("协商/调解", ["negotiate", "reconcile", "mediate", "compromise", "settle"]),
    ("赔偿/弥补", ["compensate", "offset", "remedy", "redress", "make up"]),
    ("忽略/漏掉", ["neglect", "omit", "skip", "skim", "bypass"]),
    ("揭示/暗示", ["imply", "hint", "suggest", "connote", "denote"]),
    ("体现/象征", ["embody", "represent", "symbolize", "reflect", "exemplify"]),
    ("转化/演变", ["transform", "convert", "evolve", "alter", "modify"]),
    ("模仿/复制", ["reproduce", "duplicate", "replicate", "copy", "clone"]),
    ("消耗/耗尽", ["consume", "exhaust", "deplete", "drain", "expend"]),
    ("储备/积累", ["accumulate", "amass", "gather", "store", "hoard"]),
    ("探索/研究", ["explore", "investigate", "examine", "analyze", "research"]),
    ("怀疑/不信", ["doubt", "distrust", "question", "disbelief", "skepticism"]),
    ("尊敬/敬重", ["respect", "esteem", "admire", "reverence", "honour"]),
    ("鄙视/轻蔑", ["despise", "scorn", "disdain", "contempt", "look down"]),
    ("安慰/安抚", ["comfort", "console", "soothe", "reassure", "calm"]),
    ("鼓励/激励", ["encourage", "inspire", "motivate", "stimulate", "cheer"]),
    ("阻止/防止", ["prevent", "avert", "deter", "preclude", "ward"]),
    ("允许/容纳", ["accommodate", "house", "contain", "hold", "fit"]),
    ("延伸/拓展", ["extend", "expand", "enlarge", "stretch", "sprawl"]),
    ("压缩/浓缩", ["condense", "compress", "shrink", "contract", "compact"]),
    ("渗透/弥漫", ["permeate", "penetrate", "filter", "pervade", "saturate"]),
    ("散发/辐射", ["emit", "radiate", "release", "discharge", "exude"]),
    ("同时/同步", ["simultaneous", "concurrent", "parallel", "synchronous"]),
    ("随后/此后", ["subsequent", "following", "ensuing", "henceforth", "consequently"]),
    ("因此/于是", ["therefore", "consequently", "accordingly", "thus", "hence"]),
    ("然而/尽管", ["however", "nevertheless", "nonetheless", "whereas", "albeit"]),
    ("小偷/匪徒", ["thief", "burglar", "robber", "bandit", "crook"]),
    ("瓷器/陶器", ["ceramic", "porcelain", "pottery", "earthenware"]),
    ("工具/器具", ["tool", "instrument", "implement", "utensil", "device"]),
    ("手册/指南", ["handbook", "manual", "guide", "pamphlet", "brochure"]),
    ("传说/神话", ["folklore", "legend", "myth", "fable", "tale"]),
    ("商人/零售商", ["merchant", "dealer", "trader", "tradesman", "grocer"]),
]


def _extract_syn(arr: Any) -> list[str]:
    out: list[str] = []
    if not isinstance(arr, list):
        return out
    for it in arr:
        if isinstance(it, str):
            t = it.strip().lower()
            if t:
                out.append(t)
        elif isinstance(it, dict):
            if isinstance(it.get("items"), list):
                for sub in it["items"]:
                    if isinstance(sub, str) and sub.strip():
                        out.append(sub.strip().lower())
                    elif isinstance(sub, dict) and sub.get("word"):
                        out.append(str(sub["word"]).strip().lower())
            elif it.get("word"):
                out.append(str(it["word"]).strip().lower())
    return out


def _primary_pos(pos_str: str) -> str:
    p = (pos_str or "").lower()
    if any(t in p for t in ("adj", "a.")):
        return "adj"
    if "adv" in p:
        return "adv"
    if any(t in p for t in ("vt", "vi", "v.")):
        return "v"
    if "n." in p:
        return "n"
    return "other"


def _pos_set(pos_str: str) -> set[str]:
    p = (pos_str or "").lower()
    out: set[str] = set()
    if "adj" in p or re.search(r"\ba\.", p):
        out.add("adj")
    if "adv" in p:
        out.add("adv")
    if "vt" in p or "vi" in p or re.search(r"\bv\.", p):
        out.add("v")
    if re.search(r"\bn\.", p):
        out.add("n")
    if "conj" in p:
        out.add("conj")
    if "prep" in p:
        out.add("prep")
    return out


def _short_gloss(meaning: str) -> str:
    """Extract a crisp 2-4 Chinese char label snippet from a word's meaning."""
    s = re.sub(r"[（(][^）)]*[）)]", "", meaning or "")
    parts = re.split(r"[；;，,。/、]", s)
    for part in parts:
        t = part.strip()
        # Strip leading verb-causative helper only when followed by >=2 chars
        t = re.sub(r"^(?:使|把|被)(?=[\u4e00-\u9fff]{2,})", "", t).strip()
        if 1 <= len(t) <= 4 and re.search(r"[\u4e00-\u9fff]", t):
            return t
    for part in parts:
        t = part.strip()
        if t and re.search(r"[\u4e00-\u9fff]", t):
            return t[:4]
    return ""


def _make_label(words: list[str], meta: dict[str, dict[str, Any]]) -> str:
    glosses: list[str] = []
    seen_g: set[str] = set()
    # Pick top 2 most representative distinct short glosses ordered by cetFreq
    ranked = sorted(words, key=lambda w: (-int(meta[w].get("cetFreq") or 0), w))
    for w in ranked:
        g = _short_gloss(meta[w].get("coreMeaning") or meta[w].get("meaning") or "")
        if g and g not in seen_g:
            seen_g.add(g)
            glosses.append(g)
        if len(glosses) >= 2:
            break
    if not glosses:
        return "同义替换"
    return "/".join(glosses)


def _is_valid_word(w: str) -> bool:
    if not w or len(w) < 3 or " " in w or "-" in w:
        return False
    if not w.isalpha():
        return False
    if w in GENERIC_STOP_WORDS:
        return False
    return True


def _edge_bad(u: str, v: str, meta: dict[str, dict[str, Any]]) -> bool:
    if u == v:
        return True
    if tuple(sorted((u, v))) in SPELLING_PAIR_SET:
        return True
    # Reject simple morphological suffix/prefix twins sharing 80%+ stem
    short, long_ = (u, v) if len(u) <= len(v) else (v, u)
    if len(short) >= 4 and long_.startswith(short) and len(long_) - len(short) <= 2:
        return True
    # POS compatibility check
    pu = _pos_set(meta[u].get("pos", ""))
    pv = _pos_set(meta[v].get("pos", ""))
    if pu and pv and not (pu & pv):
        return True
    return False


def main() -> int:
    c4, _ = ar.load_words_data(WORKSPACE / "words_data.js")
    c6p, _ = ar.load_cet6_packs(WORKSPACE / "cet6_words_data.js")
    exam = c6p["cet6_exam_5300"]["words"]

    meta: dict[str, dict[str, Any]] = {}
    for w in c4:
        hw = w["word"].strip().lower()
        meta[hw] = dict(w)
    for w in exam:
        hw = w["word"].strip().lower()
        if hw not in meta:
            meta[hw] = dict(w)
        else:
            # Prefer richer cetFreq and combined synonyms
            if (w.get("cetFreq") or 0) > (meta[hw].get("cetFreq") or 0):
                meta[hw]["cetFreq"] = w["cetFreq"]
            if not meta[hw].get("coreMeaning") and w.get("coreMeaning"):
                meta[hw]["coreMeaning"] = w["coreMeaning"]
            # Merge synonyms for graph construction
            s_prev = _extract_syn(meta[hw].get("synonyms"))
            s_new = _extract_syn(w.get("synonyms"))
            meta[hw]["_merged_syn"] = list(dict.fromkeys(s_prev + s_new))

    core_set = set(meta.keys())

    # Directed synonym edges restricted strictly to core_set
    dir_edges: dict[str, set[str]] = defaultdict(set)
    for hw, w in meta.items():
        syns = w.get("_merged_syn") if "_merged_syn" in w else _extract_syn(w.get("synonyms"))
        for t in syns:
            if t in core_set and t != hw:
                dir_edges[hw].add(t)

    # Strictly symmetric undirected graph, filtered for generic hubs & spelling twins
    sym_raw: dict[str, set[str]] = defaultdict(set)
    for u, ns in dir_edges.items():
        for v in ns:
            if u in dir_edges.get(v, set()):
                if _is_valid_word(u) and _is_valid_word(v) and not _edge_bad(u, v, meta):
                    sym_raw[u].add(v)
                    sym_raw[v].add(u)

    # Remove overly broad hub nodes (degree > 12) so clusters stay dense & coherent
    adj: dict[str, set[str]] = {}
    broad_hubs = {u for u, ns in sym_raw.items() if len(ns) > 12}
    for u, ns in sym_raw.items():
        if u in broad_hubs:
            continue
        clean = {v for v in ns if v not in broad_hubs}
        if len(clean) >= 2:
            adj[u] = clean

    def word_score(w: str) -> float:
        cf = int(meta[w].get("cetFreq") or 0)
        is_c6 = 1.0 if meta[w].get("examLevel") != "cet4" else 0.7
        return cf * 0.1 + is_c6

    def edge_jaccard(u: str, v: str) -> float:
        nu = adj.get(u, set())
        nv = adj.get(v, set())
        common = len(nu & nv)
        union = len(nu | nv) or 1
        return common / union

    def cluster_density(nodes: list[str]) -> float:
        k = len(nodes)
        if k < 2:
            return 0.0
        ns = set(nodes)
        edges = sum(len(adj.get(u, set()) & ns) for u in nodes) / 2.0
        max_edges = k * (k - 1) / 2.0
        return edges / max_edges

    # Step 1: Curated high-value reading paraphrase seeds (strictly in core_set, clean, 3-6 words)
    clusters: list[dict[str, Any]] = []
    word_count: Counter[str] = Counter()
    used_sets: list[set[str]] = []

    def can_add_cluster(words: list[str], max_overlap: int = 1) -> bool:
        s = set(words)
        if len(s) != len(words) or not (3 <= len(words) <= 6):
            return False
        if any(w not in core_set for w in words):
            return False
        if any(word_count[w] >= 2 for w in words):
            return False
        for prev in used_sets:
            if len(s & prev) > max_overlap:
                return False
        return True

    def register_cluster(label: str, words: list[str]) -> None:
        cid = f"pc{len(clusters) + 1:03d}"
        ordered = sorted(words, key=lambda w: (-int(meta[w].get("cetFreq") or 0), w))
        clusters.append({"id": cid, "label": label, "words": ordered})
        used_sets.append(set(ordered))
        for w in ordered:
            word_count[w] += 1

    for label, seed_words in CURATED_SEEDS:
        valid = []
        seen = set()
        for w in seed_words:
            wl = w.lower().strip()
            if wl in core_set and wl not in seen and " " not in wl and word_count[wl] < 2:
                seen.add(wl)
                valid.append(wl)
        if len(valid) >= 3:
            valid = valid[:6]
            if can_add_cluster(valid, max_overlap=1):
                register_cluster(label, valid)

    # Step 2: Strict high-precision dense clique mining from symmetric graph
    # Only accept complete triangles (density == 1.0) or ultra-dense cliques (density >= 0.80)
    # where ALL words share at least ONE common primary POS (strict homogeneity).
    cand_clusters: list[tuple[float, list[str]]] = []
    seen_tri: set[tuple[str, ...]] = set()
    nodes_sorted = sorted(adj.keys())
    for u in nodes_sorted:
        pu = _pos_set(meta[u].get("pos", ""))
        nu = sorted(adj[u])
        for i in range(len(nu)):
            v = nu[i]
            if v <= u:
                continue
            puv = pu & _pos_set(meta[v].get("pos", ""))
            if not puv:
                continue
            common_uv = sorted(adj[u] & adj.get(v, set()))
            for w in common_uv:
                if w <= v:
                    continue
                puvw = puv & _pos_set(meta[w].get("pos", ""))
                if not puvw:
                    continue
                tri = [u, v, w]
                key = tuple(tri)
                if key in seen_tri:
                    continue
                seen_tri.add(key)
                # Require minimum average pairwise Jaccard >= 0.14 for crispness
                avg_jac = (edge_jaccard(u, v) + edge_jaccard(u, w) + edge_jaccard(v, w)) / 3.0
                if avg_jac < 0.14:
                    continue
                # Expand greedily up to size 6 while preserving shared POS & density >= 0.80
                group = list(tri)
                group_set = set(group)
                cur_pos = set(puvw)
                while len(group) < 6:
                    best_cand = None
                    best_sc = -1.0
                    neigh_counts: Counter[str] = Counter()
                    for g in group:
                        for nb in adj.get(g, set()):
                            if nb not in group_set:
                                neigh_counts[nb] += 1
                    for nb, cnt in sorted(neigh_counts.items()):
                        if cnt < len(group) - 1:
                            continue
                        nb_pos = cur_pos & _pos_set(meta[nb].get("pos", ""))
                        if not nb_pos:
                            continue
                        trial = group + [nb]
                        dens = cluster_density(trial)
                        if dens >= 0.80:
                            sc = cnt * 2.5 + dens * 2.0 + word_score(nb) * 0.05
                            if sc > best_sc:
                                best_sc = sc
                                best_cand = nb
                    if best_cand is None:
                        break
                    group.append(best_cand)
                    group_set.add(best_cand)
                    cur_pos &= _pos_set(meta[best_cand].get("pos", ""))
                dens = cluster_density(group)
                freq_sum = sum(word_score(x) for x in group)
                score = len(group) * 3.0 + dens * 6.0 + avg_jac * 8.0 + min(freq_sum, 15.0) * 0.25
                cand_clusters.append((score, sorted(group)))

    # Deduplicate candidate clusters & sort deterministically by score desc, then words
    dedup_cand: dict[tuple[str, ...], float] = {}
    for sc, grp in cand_clusters:
        t = tuple(grp)
        if t not in dedup_cand or sc > dedup_cand[t]:
            dedup_cand[t] = sc
    ranked_cands = sorted(dedup_cand.items(), key=lambda kv: (-kv[1], kv[0]))

    for grp_t, _sc in ranked_cands:
        grp = list(grp_t)
        if can_add_cluster(grp, max_overlap=1):
            uncov = sum(1 for w in grp if word_count[w] == 0)
            if uncov >= 2:
                register_cluster(_make_label(grp, meta), grp)

    # Build wordToClusters index
    word_to_clusters: dict[str, list[str]] = defaultdict(list)
    for cl in clusters:
        for w in cl["words"]:
            word_to_clusters[w].append(cl["id"])
    word_to_clusters_sorted = {w: word_to_clusters[w] for w in sorted(word_to_clusters)}

    # Validate hard gates
    sizes = Counter(len(c["words"]) for c in clusters)
    max_membership = max(len(v) for v in word_to_clusters_sorted.values()) if word_to_clusters_sorted else 0
    oob = [w for c in clusters for w in c["words"] if w not in core_set]
    dups = [c["id"] for c in clusters if len(c["words"]) != len(set(c["words"]))]
    bad_sizes = [c["id"] for c in clusters if not (3 <= len(c["words"]) <= 6)]

    assert not oob, f"Out-of-bank words found: {oob[:10]}"
    assert not dups, f"Duplicate words in clusters: {dups[:10]}"
    assert not bad_sizes, f"Invalid cluster sizes: {bad_sizes[:10]}"
    assert max_membership <= 2, f"Word belongs to >2 clusters: {max_membership}"

    payload = {
        "clusters": clusters,
        "wordToClusters": word_to_clusters_sorted,
    }
    js_body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    out_text = (
        "// 阅读同义替换簇 (由 scripts/build_paraphrase_clusters.py 确定性生成)\n"
        "// 仅包含 CET-4 (words_data.js) 与 CET-6 核心包 (cet6_exam_5300) 内词汇\n"
        'if (typeof window === "undefined") { var window = global; }\n'
        f"window.MORPHO_PARAPHRASE_CLUSTERS = {js_body};\n"
    )
    OUT_JS.write_text(out_text, encoding="utf-8")

    # Stats summary
    in_curated = sum(1 for i, c in enumerate(clusters) if i < len(CURATED_SEEDS))
    print(f"=== PARAPHRASE CLUSTERS BUILT -> {OUT_JS.name} ===")
    print(f"  File size: {OUT_JS.stat().st_size:,} bytes ({OUT_JS.stat().st_size/1024:.1f} KiB)")
    print(f"  Clusters: {len(clusters)} (size dist: {dict(sorted(sizes.items()))})")
    print(f"  Unique core words covered: {len(word_to_clusters_sorted)}")
    print(f"  Max clusters per word: {max_membership}")
    print(f"  Avg clusters per word: {sum(len(v) for v in word_to_clusters_sorted.values()) / max(1, len(word_to_clusters_sorted)):.2f}")
    print(f"  Out-of-bank: {len(oob)}, Dups: {len(dups)}, Bad sizes: {len(bad_sizes)}")
    print(f"\nSample curated clusters (first 10):")
    for c in clusters[:10]:
        print(f"  {c['id']} [{c['label']}]: {c['words']}")
    # Show 10 auto-mined dense clusters (after curated seeds)
    auto_start = min(len(CURATED_SEEDS), len(clusters) - 10)
    print(f"\nSample auto-mined clusters:")
    for c in clusters[auto_start:auto_start + 10]:
        print(f"  {c['id']} [{c['label']}]: {c['words']}")
    print(f"\nSample tail open-triad clusters:")
    for c in clusters[-10:]:
        print(f"  {c['id']} [{c['label']}]: {c['words']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
