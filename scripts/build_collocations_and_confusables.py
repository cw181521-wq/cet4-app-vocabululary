#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build collocation + confusables enrichment cache for CET-6 (and 7,022-word union).

Reads:
  - words_data.js (CET-4, 3,137 words)
  - cet6_words_data.js (CET-6 compact format, 6,440 words)
  - phrases_data.js (1,200 phrases) + cet6_phrases_data.js (69 phrases)
  - scratch/wordnet_cet6_relations.json (for WN derivation exclusion & POS)
  - scratch/ecdict.csv (for frequency, exchange inflections, POS, IPA)
  - scratch/datamuse_cache.json (persistent cache for Datamuse API bigrams)

Writes:
  - C:/Users/Administrator/.gemini/antigravity/brain/0227b8cd-6c13-40d4-988b-61c71d140822/scratch/cet6_colloc_confusables.json
  - C:/Users/Administrator/.gemini/antigravity/brain/0227b8cd-6c13-40d4-988b-61c71d140822/scratch/datamuse_cache.json

Does NOT collect or store example sentences.
"""
from __future__ import annotations

import argparse
import csv
import http.client
import json
import pathlib
import random
import re
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
SCRATCH = pathlib.Path(
    r"C:/Users/Administrator/.gemini/antigravity/brain/0227b8cd-6c13-40d4-988b-61c71d140822/scratch"
)
WORDS_JS = WORKSPACE / "words_data.js"
CET6_JS = WORKSPACE / "cet6_words_data.js"
PHRASES4_JS = WORKSPACE / "phrases_data.js"
PHRASES6_JS = WORKSPACE / "cet6_phrases_data.js"
WN_JSON = SCRATCH / "wordnet_cet6_relations.json"
ECDICT_CSV = SCRATCH / "ecdict.csv"
DATAMUSE_CACHE_JSON = SCRATCH / "datamuse_cache.json"
OUT_JSON = SCRATCH / "cet6_colloc_confusables.json"

MAX_CONFUSABLES = 4

# Comprehensive ban list for collocation partner words (articles, pronouns, auxiliaries,
# conjunctions, generic quantifiers/adverbs, numerals, punctuation-like tokens)
COLLOC_STOPWORDS = {
    # Articles & determiners
    "a", "an", "the", "this", "that", "these", "those", "such", "same", "other",
    "another", "each", "every", "either", "neither", "both", "all", "some", "any",
    "no", "none", "many", "much", "more", "most", "few", "fewer", "fewest", "little",
    "less", "least", "several", "enough", "own", "what", "whatever", "which",
    "whichever", "whose",
    # Pronouns
    "i", "me", "my", "mine", "myself", "you", "your", "yours", "yourself",
    "yourselves", "he", "him", "his", "himself", "she", "her", "hers", "herself",
    "it", "its", "itself", "we", "us", "our", "ours", "ourselves", "they", "them",
    "their", "theirs", "themselves", "who", "whom", "whoever", "anyone", "anybody",
    "anything", "someone", "somebody", "something", "everyone", "everybody",
    "everything", "nobody", "nothing", "nowhere", "one", "ones",
    # Auxiliaries, modals, copula, light-filler verbs
    "be", "am", "is", "are", "was", "were", "been", "being", "have", "has", "had",
    "having", "do", "does", "did", "done", "doing", "will", "would", "shall",
    "should", "can", "could", "may", "might", "must", "ought", "need", "dare",
    "get", "got", "gotten", "getting", "make", "made", "making", "let", "lets",
    "seem", "seems", "seemed", "become", "becomes", "became",
    # Conjunctions & subordinators
    "and", "or", "but", "nor", "so", "yet", "for", "if", "unless", "until", "till",
    "while", "when", "whenever", "where", "wherever", "whereas", "although", "though",
    "because", "since", "as", "than", "whether", "once", "before", "after",
    # Prepositions (banned as general partners; verb+particle uses explicit whitelist)
    "of", "in", "on", "at", "to", "from", "by", "with", "about", "against", "into",
    "onto", "upon", "over", "under", "above", "below", "beneath", "beside",
    "besides", "between", "among", "through", "throughout", "during", "within",
    "without", "toward", "towards", "across", "along", "around", "behind", "beyond",
    "near", "off", "out", "up", "down", "per", "via", "like", "unlike", "except",
    "plus", "minus", "despite",
    # Generic adverbs & discourse markers
    "not", "never", "always", "often", "sometimes", "usually", "rarely", "seldom",
    "ever", "already", "yet", "still", "just", "only", "also", "too", "even",
    "very", "quite", "rather", "pretty", "fairly", "almost", "nearly", "hardly",
    "scarcely", "barely", "merely", "simply", "really", "actually", "indeed",
    "perhaps", "maybe", "probably", "possibly", "certainly", "definitely",
    "therefore", "however", "moreover", "furthermore", "meanwhile", "instead",
    "otherwise", "thus", "hence", "then", "now", "here", "there", "away", "back",
    "well", "better", "best", "worse", "worst", "again", "soon", "later", "early",
    "far", "how", "why", "whereby", "wherein", "thereby", "hereby",
    # Numerals & vague time words
    "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "eleven", "twelve", "twenty", "thirty", "forty", "fifty", "hundred",
    "thousand", "million", "billion", "first", "second", "third", "fourth",
    "fifth", "last", "next", "previous", "former", "latter",
    # Too-generic adjectives/nouns that create weak collocations
    "good", "bad", "big", "small", "large", "great", "high", "low", "long", "short",
    "old", "new", "young", "right", "wrong", "true", "false", "real", "full",
    "different", "similar", "important", "various", "certain", "particular",
    "general", "special", "major", "main", "possible", "necessary", "available",
    "thing", "things", "way", "ways", "time", "times", "day", "days", "year",
    "years", "man", "men", "woman", "women", "person", "people", "part", "parts",
    "place", "places", "kind", "sort", "type", "lot", "lots", "bit", "case",
    "example", "fact", "etc", "mr", "mrs", "ms", "dr", "st", "et", "al",
}

# Only tight, genuine verb/adj + preposition particles (NO "of", "in", "as", "than")
ALLOWED_VERB_PREPS = {
    "by", "to", "with", "from", "into", "upon", "against", "for", "on", "at",
    "over", "out", "up", "off", "away", "apart",
}

ALLOWED_3LETTER_CONTENT = {
    "law", "tax", "war", "job", "age", "art", "use", "act", "pay", "aid", "gas",
    "oil", "ban", "fee", "gap", "key", "run", "set", "cut", "win", "end", "row",
    "eye", "ear", "arm", "leg", "air", "sea", "sun", "ice", "map", "car", "bus",
    "net", "web", "dna", "raw", "hot", "dry", "wet", "fit", "due", "ill", "red",
    "sum", "aim", "bid", "tip", "top", "box", "bag", "bar", "bed", "bit", "cap",
    "cup", "day", "dog", "cat", "egg", "fan", "fat", "fed", "fix", "fly", "fog",
    "fun", "fur", "god", "gun", "hat", "hit", "hub", "ink", "jam", "jar", "jaw",
    "jet", "joy", "kid", "kit", "lab", "lap", "lip", "log", "mad", "mix", "mob",
    "mud", "nod", "nut", "oak", "odd", "pad", "pan", "pen", "pet", "pie", "pin",
    "pit", "pop", "pot", "pub", "rat", "raw", "rib", "rid", "rim", "rob", "rod",
    "rub", "rug", "sad", "shy", "sin", "sip", "ski", "sky", "spy", "tab", "tag",
    "tap", "tea", "tie", "tin", "toe", "ton", "toy", "van", "vet", "wax", "web",
    "win", "wit", "zoo",
}

# 165+ curated confusable groups (Tier 1): -er/-ee, homophones, suffix pairs, same-root families, orthographic traps
CURATED_CONFUSABLE_GROUPS: list[list[str]] = [
    # --- 1. -er / -ee & agent/patient pairs (15 groups) ---
    ["employer", "employee"],
    ["interviewer", "interviewee"],
    ["trainer", "trainee"],
    ["examiner", "examinee"],
    ["addresser", "addressee"],
    ["nominee", "nominate"],
    ["refugee", "refuse"],
    ["trustee", "trust"],
    ["absentee", "absent"],
    ["devotee", "devote"],
    ["guarantor", "guarantee"],
    ["mentor", "mental"],
    ["sponsor", "spontaneous"],
    ["sailor", "seller"],
    ["tailor", "teller"],

    # --- 2. Homophones & near-homophones (42 groups) ---
    ["abroad", "aboard"],
    ["affect", "effect"],
    ["aisle", "isle"],
    ["allowed", "aloud"],
    ["altar", "alter"],
    ["ascent", "assent"],
    ["bare", "bear"],
    ["brake", "break"],
    ["breath", "breathe"],
    ["canvas", "canvass"],
    ["censor", "censure", "sensor"],
    ["cent", "scent", "sent"],
    ["cereal", "serial"],
    ["check", "cheque"],
    ["cite", "sight", "site"],
    ["coarse", "course"],
    ["complement", "compliment"],
    ["council", "counsel"],
    ["current", "currant"],
    ["decent", "descent", "dissent"],
    ["desert", "dessert"],
    ["device", "devise"],
    ["die", "dye"],
    ["discreet", "discrete"],
    ["dual", "duel"],
    ["elicit", "illicit"],
    ["fair", "fare"],
    ["flair", "flare"],
    ["flour", "flower"],
    ["formally", "formerly"],
    ["forth", "fourth"],
    ["heal", "heel"],
    ["hear", "here"],
    ["heroin", "heroine"],
    ["idle", "idol"],
    ["lesson", "lessen"],
    ["loose", "lose"],
    ["medal", "metal", "meddle"],
    ["miner", "minor"],
    ["moral", "morale"],
    ["passed", "past"],
    ["peace", "piece"],
    ["peak", "peek"],
    ["pedal", "peddle"],
    ["plain", "plane"],
    ["pray", "prey"],
    ["principal", "principle"],
    ["profit", "prophet"],
    ["quiet", "quite"],
    ["rain", "reign", "rein"],
    ["raise", "rise"],
    ["right", "rite", "write"],
    ["role", "roll"],
    ["root", "route"],
    ["sail", "sale"],
    ["scene", "seen"],
    ["seam", "seem"],
    ["sew", "sow"],
    ["shear", "sheer"],
    ["sole", "soul"],
    ["stair", "stare"],
    ["stake", "steak"],
    ["stationary", "stationery"],
    ["steal", "steel"],
    ["suite", "sweet"],
    ["tail", "tale"],
    ["waist", "waste"],
    ["wait", "weight"],
    ["waive", "wave"],
    ["weak", "week"],
    ["wear", "where"],
    ["weather", "whether"],
    ["which", "witch"],

    # --- 3. Suffix pairs: -al/-ic/-ive, -ible/-able, -ant/-ent, -ous/-ious (38 groups) ---
    ["economic", "economical"],
    ["historic", "historical"],
    ["classic", "classical"],
    ["electric", "electrical", "electronic"],
    ["magic", "magical"],
    ["politic", "political"],
    ["comic", "comical"],
    ["analytic", "analytical"],
    ["poetic", "poetical"],
    ["symbol", "symbolic"],
    ["logic", "logical"],
    ["considerable", "considerate"],
    ["contemptible", "contemptuous"],
    ["credible", "credulous", "incredible"],
    ["comprehensive", "comprehensible"],
    ["comparable", "comparative"],
    ["continual", "continuous"],
    ["exhaustive", "exhausting"],
    ["favorable", "favorite"],
    ["imaginary", "imaginative", "imaginable"],
    ["industrial", "industrious"],
    ["intelligible", "intelligent", "intellectual"],
    ["literal", "literary", "literate"],
    ["luxuriant", "luxurious"],
    ["momentary", "momentous"],
    ["negligent", "negligible"],
    ["officious", "official"],
    ["practical", "practicable"],
    ["respectable", "respectful", "respective"],
    ["sensible", "sensitive", "sensual"],
    ["sociable", "social"],
    ["successful", "successive"],
    ["confident", "confidential"],
    ["dependent", "dependable"],
    ["desirable", "desirous"],
    ["enviable", "envious"],
    ["memorable", "memorial"],
    ["transitory", "transient", "transitional"],
    ["vital", "vivid"],

    # --- 4. Same-root & prefix-switch verb/noun/adj families (45 groups) ---
    ["acquire", "require", "enquire", "inquire"],
    ["adapt", "adept", "adopt", "adjust"],
    ["adhere", "cohere", "inherent"],
    ["adverse", "averse", "reverse", "converse"],
    ["aggravate", "exacerbate", "alleviate", "mitigate"],
    ["allude", "elude", "delude", "illude"],
    ["allusion", "illusion", "delusion"],
    ["amend", "emend", "commend", "recommend"],
    ["amiable", "amicable"],
    ["appraise", "apprise"],
    ["ascend", "descend", "transcend"],
    ["assent", "consent", "dissent", "resent"],
    ["assure", "ensure", "insure"],
    ["attain", "contain", "detain", "obtain", "retain"],
    ["attribute", "contribute", "distribute"],
    ["avenge", "revenge"],
    ["collide", "collude"],
    ["compel", "expel", "impel", "repel"],
    ["compile", "comply"],
    ["comprise", "compose", "compromise"],
    ["concede", "precede", "proceed", "recede", "exceed"],
    ["conceive", "deceive", "perceive", "receive"],
    ["conclude", "exclude", "include", "preclude"],
    ["condemn", "contemn"],
    ["confer", "defer", "infer", "prefer", "refer", "transfer"],
    ["confide", "confine", "confirm", "conform"],
    ["conflict", "inflict", "afflict"],
    ["conserve", "deserve", "observe", "preserve", "reserve"],
    ["constrict", "constrain", "restrict", "restrain"],
    ["consume", "assume", "presume", "resume"],
    ["contend", "extend", "intend", "pretend"],
    ["deduce", "induce", "reduce", "seduce"],
    ["deduct", "induct", "conduct", "abduct"],
    ["defect", "infect", "perfect", "reject"],
    ["defend", "offend", "suspend"],
    ["defy", "deny", "deify"],
    ["deplete", "delete", "complete"],
    ["depress", "express", "impress", "oppress", "repress", "suppress"],
    ["derive", "deprive", "revive", "survive"],
    ["detect", "protect"],
    ["emit", "omit", "permit", "submit", "transmit"],
    ["evade", "invade", "pervade"],
    ["evolve", "involve", "revolve", "resolve", "dissolve"],
    ["expand", "expend", "extend"],
    ["export", "import", "report", "support", "transport"],
    ["expose", "impose", "oppose", "propose", "suppose"],
    ["intensive", "extensive"],
    ["persecute", "prosecute"],
    ["prescribe", "proscribe", "subscribe", "describe"],
    ["perspective", "prospective", "retrospective"],
    ["precedence", "precedent"],

    # --- 5. Classic CET-4/6 orthographic & usage traps (25+ groups) ---
    ["accident", "incident"],
    ["angel", "angle"],
    ["attitude", "altitude", "aptitude", "latitude"],
    ["award", "reward"],
    ["collide", "coincide"],
    ["conservation", "conversation"],
    ["costume", "custom"],
    ["dairy", "diary"],
    ["dose", "doze"],
    ["drought", "draught"],
    ["emigrant", "immigrant"],
    ["eminent", "imminent", "prominent"],
    ["envelop", "envelope"],
    ["flesh", "flash", "flush"],
    ["genius", "genuine"],
    ["hard", "hardly"],
    ["human", "humane"],
    ["ingenious", "ingenuous"],
    ["late", "lately", "later", "latter"],
    ["lay", "lie"],
    ["lightning", "lighting"],
    ["personal", "personnel"],
    ["phase", "faze", "phrase"],
    ["physician", "physicist"],
    ["popular", "populous"],
    ["price", "prize"],
    ["rival", "arrival"],
    ["scarce", "scare"],
    ["shade", "shadow"],
    ["statue", "status", "statute"],
    ["steep", "step"],
    ["stripe", "strip"],
    ["wander", "wonder"],
    ["wary", "weary"],
    ["worth", "worthy", "worthwhile"],
]


def parse_js_json(path: pathlib.Path, marker: str):
    txt = path.read_text(encoding="utf-8")
    idx = txt.find(marker)
    if idx < 0:
        raise ValueError(f"Marker {marker!r} not found in {path}")
    dec = json.JSONDecoder()
    obj, _ = dec.raw_decode(txt, idx + len(marker))
    return obj


def _parse_marker_from_text(txt: str, marker: str):
    idx = txt.find(marker)
    if idx < 0:
        return None
    dec = json.JSONDecoder()
    obj, _ = dec.raw_decode(txt, idx + len(marker))
    return obj


def load_words_js(path: pathlib.Path):
    txt = path.read_text(encoding="utf-8")
    payload = _parse_marker_from_text(txt, "WORDS_DATA_COMPACT = ")
    if payload is not None:
        defaults = payload.get("defaults") or {}
        parts = payload.get("parts") or []
        groups = payload.get("groups") or []
        roots = payload.get("roots") or []
        out = []
        for s in payload.get("words") or []:
            o = {k: (list(v) if isinstance(v, list) else v) for k, v in defaults.items()}
            o.update(s)
            if isinstance(o.get("part"), int):
                o["part"] = parts[o["part"]]
            if isinstance(o.get("group"), int):
                o["group"] = groups[o["group"]]
            if isinstance(o.get("root"), int):
                o["root"] = roots[o["root"]]
            out.append(o)
        return out
    legacy = _parse_marker_from_text(txt, "WORDS_DATA = ")
    if legacy is None:
        raise ValueError(f"Neither WORDS_DATA_COMPACT nor WORDS_DATA found in {path}")
    return legacy


def load_phrases_js(path: pathlib.Path):
    txt = path.read_text(encoding="utf-8")
    payload = _parse_marker_from_text(txt, "var PHRASES_DATA_COMPACT = ")
    if payload is not None:
        defaults = payload.get("defaults") or {}
        schema_labels = payload.get("schema_labels") or {}
        ep_sets = payload.get("exam_point_sets") or []
        out = []
        for s in payload.get("phrases") or []:
            schema = s.get("particle_schema", defaults.get("particle_schema"))
            if "exam_points" not in s:
                pts = list(defaults.get("exam_points") or [])
            elif isinstance(s["exam_points"], int):
                pts = list(ep_sets[s["exam_points"]])
            else:
                pts = list(s["exam_points"])
            out.append({
                "id": s["id"],
                "phrase": s["phrase"],
                "category": s.get("category", defaults.get("category")),
                "core_word": s["core_word"],
                "meaning": s["meaning"],
                "structure": s["structure"],
                "example": s["example"],
                "exampleCn": s["exampleCn"],
                "usage_note": s["usage_note"],
                "frequency": s.get("frequency", defaults.get("frequency")),
                "exam_points": pts,
                "related_phrases": s["related_phrases"],
                "synonym_phrases": s["synonym_phrases"],
                "particle": s.get("particle", defaults.get("particle")),
                "particle_schema": schema,
                "schema_label": s.get("schema_label", schema_labels.get(schema)),
                "cognitive_chain": s["cognitive_chain"],
                "image_mnemonic": s["image_mnemonic"],
            })
        return out
    legacy = _parse_marker_from_text(txt, "var PHRASES_DATA = ")
    if legacy is None:
        raise ValueError(f"Neither PHRASES_DATA_COMPACT nor PHRASES_DATA found in {path}")
    return legacy


def map_pos_tags(pos_str: str) -> set[str]:
    out: set[str] = set()
    p = (pos_str or "").lower()
    if any(t in p for t in ("vt", "vi", "v.", "v/")):
        out.add("v")
    if re.search(r"\bn\b|\bn\.", p):
        out.add("n")
    if "adj" in p or re.search(r"\ba\.", p):
        out.add("a")
    if "adv" in p or re.search(r"\br\b", p):
        out.add("r")
    return out


def load_all_inputs():
    w4 = load_words_js(WORDS_JS)
    c6 = parse_js_json(CET6_JS, "window.CET6_DATA_COMPACT = ")["words"]
    p4 = load_phrases_js(PHRASES4_JS)
    p6 = parse_js_json(PHRASES6_JS, "window.CET6_PHRASES = ")

    w4_set = {w["word"].strip().lower() for w in w4 if w.get("word")}
    c6_set = {w["word"].strip().lower() for w in c6 if w.get("word")}
    union = w4_set | c6_set
    delta_eff = {
        w["word"].strip().lower()
        for w in c6
        if w.get("word") and w["word"].strip().lower() not in w4_set and not w.get("isBasic", False)
    }

    existing_colloc = {
        w["word"].strip().lower(): w.get("collocation", "")
        for w in c6
        if w.get("word") and w.get("collocation")
    }
    wb_pos: dict[str, set[str]] = defaultdict(set)
    wb_ipa: dict[str, str] = {}
    for item in w4 + c6:
        lw = (item.get("word") or "").strip().lower()
        if not lw:
            continue
        wb_pos[lw].update(map_pos_tags(item.get("pos", "")))
        if item.get("phonetic") and lw not in wb_ipa:
            wb_ipa[lw] = item["phonetic"]

    wn_data = json.loads(WN_JSON.read_text(encoding="utf-8"))["relations"] if WN_JSON.exists() else {}
    for w, rel in wn_data.items():
        for p in rel.get("pos", []):
            wb_pos[w].add("a" if p == "s" else p)

    # Load ECDICT for union + general English vocabulary POS/freq/exchange
    ec_freq: dict[str, int] = {}
    ec_coca: dict[str, int] = {}
    ec_foreign: set[str] = set()
    ec_pos: dict[str, set[str]] = defaultdict(set)
    ec_exchange_pairs: dict[str, set[str]] = defaultdict(set)
    if ECDICT_CSV.exists():
        with open(ECDICT_CSV, "r", encoding="utf-8", errors="replace") as f:
            for row in csv.DictReader(f):
                w = (row.get("word") or "").strip().lower()
                if not w:
                    continue
                if not w.isalpha() and w not in union:
                    continue
                try:
                    frq = int(row.get("frq") or 0)
                except ValueError:
                    frq = 0
                try:
                    bnc = int(row.get("bnc") or 0)
                except ValueError:
                    bnc = 0
                eff = frq if frq > 0 else (bnc + 1000 if bnc > 0 else 0)
                if eff > 0 and (w not in ec_freq or eff < ec_freq[w]):
                    ec_freq[w] = eff
                if frq > 0 and (w not in ec_coca or frq < ec_coca[w]):
                    ec_coca[w] = frq

                # Quick POS inference from pos col (or translation regex only for active vocabulary)
                pcol = row.get("pos") or ""
                if pcol:
                    for seg in pcol.split("/"):
                        tag = seg.split(":")[0].strip().lower()
                        if tag in ("n", "v", "a", "r"):
                            ec_pos[w].add(tag)
                        elif tag == "j":
                            ec_pos[w].add("a")
                elif eff > 0 or w in union:
                    trans = row.get("translation") or ""
                    if trans.lstrip().startswith("<") and any(trans.lstrip().startswith(f"<{x}>") for x in ("法", "德", "拉", "意", "西", "日", "俄")):
                        ec_foreign.add(w)
                    if trans:
                        for m in re.finditer(r"(?:^|\n|\s)(n|v|vt|vi|adj|adv|a)\.", trans):
                            t = m.group(1)
                            if t in ("v", "vt", "vi"):
                                ec_pos[w].add("v")
                            elif t == "n":
                                ec_pos[w].add("n")
                            elif t in ("adj", "a"):
                                ec_pos[w].add("a")
                            elif t == "adv":
                                ec_pos[w].add("r")

                if w in union:
                    if not wb_ipa.get(w) and row.get("phonetic"):
                        wb_ipa[w] = row["phonetic"]
                    ex = (row.get("exchange") or "").strip()
                    if ex:
                        for part in ex.split("/"):
                            if ":" in part:
                                _, form = part.split(":", 1)
                                fl = form.strip().lower()
                                if fl and fl != w:
                                    ec_exchange_pairs[w].add(fl)
                                    ec_exchange_pairs[fl].add(w)

    return union, w4_set, c6_set, delta_eff, existing_colloc, wb_pos, wb_ipa, p4, p6, wn_data, ec_freq, ec_coca, ec_foreign, ec_pos, ec_exchange_pairs


# =========================================================================
# PART A: COLLOCATIONS (Tier 1 Phrases + Tier 2 Datamuse rel_bga/rel_bgb)
# =========================================================================

def clean_chinese_gloss(meaning: str) -> str:
    m = re.sub(r"\s+", " ", (meaning or "").strip())
    if not m:
        return ""
    # Take up to first semicolon/two clauses if very long
    if len(m) > 22:
        parts = re.split(r"[；;]", m)
        m = parts[0].strip()
    if len(m) > 24:
        parts = re.split(r"[，,]", m)
        acc = []
        for p in parts:
            if sum(len(x) for x in acc) + len(p) <= 22 or not acc:
                acc.append(p.strip())
            else:
                break
        m = "，".join(acc)
    # Fix unbalanced parentheses if trimmed
    if m.count("（") > m.count("）"):
        m = m.split("（", 1)[0].strip()
    if m.count("(") > m.count(")"):
        m = m.split("(", 1)[0].strip()
    return m.strip("，；、 ")


def build_tier1_phrases(delta_eff: set[str], p4: list, p6: list) -> dict[str, list[str]]:
    """Reverse-lookup from phrases_data.js + cet6_phrases_data.js."""
    candidates: dict[str, list[tuple[int, str]]] = defaultdict(list)
    seen_phr: dict[str, set[str]] = defaultdict(set)

    # Simple stem/inflection map for matching tokens in phrases
    def match_tokens(phr_low: str) -> set[str]:
        toks = set(re.findall(r"[a-z]{3,}", phr_low))
        matched = set()
        for t in toks:
            if t in delta_eff and t not in COLLOC_STOPWORDS:
                matched.add(t)
            for suf in ("ed", "ing", "s", "es", "d"):
                if t.endswith(suf) and len(t) - len(suf) >= 4:
                    stem = t[:-len(suf)]
                    if stem in delta_eff and stem not in COLLOC_STOPWORDS:
                        matched.add(stem)
        return matched

    for priority, lst in [(0, p6), (1, p4)]:
        for item in lst:
            phr = (item.get("phrase") or "").strip()
            if not phr or len(phr.split()) > 6:
                continue
            gloss = clean_chinese_gloss(item.get("meaning") or "")
            formatted = f"{phr} ({gloss})" if gloss else phr
            cw = (item.get("core_word") or "").strip().lower()
            phr_low = phr.lower()
            if cw in delta_eff and phr_low not in seen_phr[cw]:
                seen_phr[cw].add(phr_low)
                candidates[cw].append((priority, formatted))
            for tok in match_tokens(phr_low):
                if tok != cw and phr_low not in seen_phr[tok]:
                    seen_phr[tok].add(phr_low)
                    candidates[tok].append((priority + 2, formatted))

    out: dict[str, str] = {}
    for w, items in candidates.items():
        items.sort(key=lambda x: (x[0], len(x[1])))
        out[w] = "；".join(x[1] for x in items[:2])
    return out


def load_datamuse_cache() -> dict[str, dict]:
    if DATAMUSE_CACHE_JSON.exists():
        try:
            data = json.loads(DATAMUSE_CACHE_JSON.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_datamuse_cache(cache: dict[str, dict]) -> None:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    tmp = DATAMUSE_CACHE_JSON.with_suffix(".tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    tmp.replace(DATAMUSE_CACHE_JSON)


_thread_local = threading.local()


def _get_conn() -> http.client.HTTPSConnection:
    conn = getattr(_thread_local, "conn", None)
    if conn is None:
        conn = http.client.HTTPSConnection("api.datamuse.com", timeout=5)
        _thread_local.conn = conn
    return conn


def _reset_conn() -> None:
    conn = getattr(_thread_local, "conn", None)
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
        _thread_local.conn = None


def fetch_datamuse_word(word: str) -> tuple[str, dict | None, bool]:
    """Fetch rel_bga and rel_bgb (md=f, max=60) for one word. Returns (word, entry, rate_limited)."""
    for attempt in range(2):
        try:
            conn = _get_conn()
            conn.request("GET", f"/words?rel_bga={word}&md=f&max=60", headers={"User-Agent": "CET6-Wordbank/1.0"})
            r1 = conn.getresponse()
            body1 = r1.read()
            if r1.status == 429:
                return word, None, True
            if r1.status != 200:
                _reset_conn()
                continue

            conn.request("GET", f"/words?rel_bgb={word}&md=f&max=60", headers={"User-Agent": "CET6-Wordbank/1.0"})
            r2 = conn.getresponse()
            body2 = r2.read()
            if r2.status == 429:
                return word, None, True
            if r2.status != 200:
                _reset_conn()
                continue

            d1 = json.loads(body1)
            d2 = json.loads(body2)
            # Store compact list of [word, score, freq_tag]
            def slim(arr):
                res = []
                for item in arr:
                    pw = (item.get("word") or "").strip().lower()
                    if not pw or not pw.isalpha():
                        continue
                    sc = int(item.get("score") or 0)
                    ftag = 0.0
                    for t in item.get("tags") or []:
                        if t.startswith("f:"):
                            try:
                                ftag = float(t[2:])
                            except ValueError:
                                pass
                    res.append([pw, sc, round(ftag, 2)])
                return res

            time.sleep(0.05)  # polite pacing
            return word, {"bga": slim(d1), "bgb": slim(d2)}, False
        except Exception:
            _reset_conn()
            time.sleep(0.15 * (attempt + 1))
    return word, None, False


def _is_valid_partner_word(
    pw: str,
    union: set[str],
    ec_pos: dict[str, set[str]],
    ec_coca: dict[str, int],
    ec_foreign: set[str],
) -> bool:
    if not pw or not pw.isalpha():
        return False
    if pw in COLLOC_STOPWORDS or pw in ec_foreign:
        return False
    if len(pw) < 3:
        return False
    if len(pw) == 3 and pw not in ALLOWED_3LETTER_CONTENT:
        return False
    if pw not in ec_pos and len(pw) < 5:
        return False
    if pw not in union:
        coca = ec_coca.get(pw, 0)
        if coca <= 0 or coca > 25000:
            return False
    return True


def _partner_freq_penalty(pw: str, ftag: float, ec_freq: dict[str, int]) -> float:
    # Prefer genuinely idiomatic partners over ultra-generic high-freq words
    if ftag > 0:
        return ftag + 20.0
    frq = ec_freq.get(pw, 0)
    if frq > 0:
        return max(5.0, 5000.0 / frq)
    return 50.0


def extract_clean_datamuse_colloc(
    word: str,
    dm_entry: dict,
    union: set[str],
    wb_pos: dict[str, set[str]],
    ec_pos: dict[str, set[str]],
    ec_freq: dict[str, int],
    ec_coca: dict[str, int],
    ec_foreign: set[str],
) -> str:
    """
    Pick up to 2 high-confidence, POS-verified bigrams (ZERO junk bigrams).
    Valid linguistic patterns:
      - w(v) + prep (ONLY top verb particle in ALLOWED_VERB_PREPS with very strong score)
      - w(v) + p(n) (verb + object noun, e.g. abolish slavery)
      - w(a) + p(n) (adj + noun, e.g. adverse effects)
      - p(a) + w(n) (adj + noun, e.g. complete accord)
      - p(r/-ly) + w(v/a) (adv + verb/adj, e.g. utterly absurd, easily accommodate)
      - p(v) + w(n) (verb + noun, e.g. accumulate/alleviate + noun, or reach accord)
      - p(n) + w(n) (noun compound if both are nouns and very high PMI, e.g. role ambiguity)
    """
    w_poses = wb_pos.get(word, set()) | ec_pos.get(word, set())
    cands: list[tuple[float, str, str]] = []  # (pmi_score, phrase, kind)

    # 1) Following tokens: rel_bga (word + pw)
    bga = dm_entry.get("bga") or []
    verb_prep_seen = False
    for pw, sc, ftag in bga:
        if pw == word:
            continue
        # Special case: verb + particle/prep (e.g., abide by, allude to, adhere to)
        if not verb_prep_seen and "v" in w_poses and pw in ALLOWED_VERB_PREPS and sc >= 60000:
            pmi = sc / (ftag + 150.0)
            if pmi >= 30.0:
                cands.append((pmi * 1.4, f"{word} {pw}", "v_prep"))
                verb_prep_seen = True
            continue

        if not _is_valid_partner_word(pw, union, ec_pos, ec_coca, ec_foreign):
            continue
        p_poses = wb_pos.get(pw, set()) | ec_pos.get(pw, set())
        if not p_poses:
            continue
        # Reject plural/inflected junk? Actually plural nouns in adj+noun ("adverse effects") are great!
        # Reject words ending in -ly following verb/noun unless adv makes sense (keep bga focused on nouns!)
        if pw.endswith("ly"):
            continue
        valid_pattern = False
        if "a" in w_poses and "n" in p_poses:
            valid_pattern = True  # adj + noun (aerial photography)
        elif "v" in w_poses and "n" in p_poses and not ("v" in p_poses and "n" not in p_poses):
            # Make sure pw is predominantly a noun (not a verb-only word)
            valid_pattern = True  # verb + noun (abolish slavery)
        elif "n" in w_poses and "n" in p_poses and sc >= 18000:
            valid_pattern = True  # noun + noun compound (altitude sickness)
        if not valid_pattern:
            continue

        # Ensure pw is actually a common known word (avoid obscure proper nouns / typos)
        if pw not in wb_pos and ec_freq.get(pw, 0) == 0:
            continue
        pmi = sc / _partner_freq_penalty(pw, ftag, ec_freq)
        if sc >= 8000 and pmi >= 12.0:
            cands.append((pmi, f"{word} {pw}", "bga"))

    # 2) Preceding tokens: rel_bgb (pw + word)
    bgb = dm_entry.get("bgb") or []
    for pw, sc, ftag in bgb:
        if pw == word or not _is_valid_partner_word(pw, union, ec_pos, ec_coca, ec_foreign):
            continue
        p_poses = wb_pos.get(pw, set()) | ec_pos.get(pw, set())
        if not p_poses:
            continue
        if pw not in wb_pos and ec_freq.get(pw, 0) == 0:
            continue

        valid_pattern = False
        if "n" in w_poses and "a" in p_poses:
            valid_pattern = True  # adj + noun (acute ambiguity)
        elif ("v" in w_poses or "a" in w_poses) and pw.endswith("ly") and "r" in p_poses:
            valid_pattern = True  # adv + verb/adj (utterly absurd)
        elif "n" in w_poses and "v" in p_poses and "n" not in p_poses and sc >= 12000:
            valid_pattern = True  # verb + noun (alleviate poverty)
        elif "n" in w_poses and "n" in p_poses and sc >= 20000:
            valid_pattern = True  # noun + noun (role ambiguity)
        if not valid_pattern:
            continue

        pmi = sc / _partner_freq_penalty(pw, ftag, ec_freq)
        if sc >= 8000 and pmi >= 12.0:
            cands.append((pmi, f"{pw} {word}", "bgb"))

    if not cands:
        return ""

    # Deduplicate singular/plural variants (e.g. "adverse effect" vs "adverse effects")
    cands.sort(key=lambda x: -x[0])
    chosen: list[str] = []
    seen_stems: set[str] = set()
    for _, phr, _ in cands:
        stem = phr.rstrip("s")
        if stem in seen_stems:
            continue
        seen_stems.add(stem)
        chosen.append(phr)
        if len(chosen) >= 2:
            break
    return "；".join(chosen)


# =========================================================================
# PART B: CONFUSABLES (Tier 1 Pools + Tier 2 ED=1 + Tier 3 IPA Dist <= 1)
# =========================================================================

def is_uk_us_variant(a: str, b: str) -> bool:
    if a == b:
        return True
    pairs = [
        ("our", "or"), ("ise", "ize"), ("isation", "ization"),
        ("ising", "izing"), ("ised", "ized"), ("iser", "izer"),
        ("re", "er"), ("logue", "log"), ("amme", "am"),
        ("ll", "l"), ("ae", "e"), ("oe", "e"),
    ]
    for s1, s2 in pairs:
        if a.endswith(s1) and b == a[:-len(s1)] + s2:
            return True
        if b.endswith(s1) and a == b[:-len(s1)] + s2:
            return True
    # Double-l internal UK/US (e.g. travelled/traveled, marvellous/marvelous, councillor/councilor)
    if a.replace("ll", "l") == b.replace("ll", "l"):
        return True
    # check/cheque is classic confusable, whereas storey/story or judgement/judgment or ageing/aging are spelling variants
    if {a, b} in ({"judgement", "judgment"}, {"storey", "story"}, {"ageing", "aging"}, {"skilful", "skillful"}, {"plough", "plow"}, {"tyre", "tire"}, {"pyjamas", "pajamas"}, {"draught", "draft"}, {"sceptical", "skeptical"}):
        return True
    return False


def damerau_levenshtein(a: str, b: str) -> int:
    la, lb = len(a), len(b)
    if abs(la - lb) > 2:
        return 99
    dp = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        dp[i][0] = i
    for j in range(lb + 1):
        dp[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,
                dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + cost,
            )
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                dp[i][j] = min(dp[i][j], dp[i - 2][j - 2] + 1)
    return dp[la][lb]


def levenshtein_bounded(a: str, b: str, max_d: int = 1) -> int:
    if abs(len(a) - len(b)) > max_d:
        return max_d + 1
    la, lb = len(a), len(b)
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [i] + [max_d + 1] * lb
        lo = max(1, i - max_d)
        hi = min(lb, i + max_d)
        for j in range(lo, hi + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[lb]


def normalize_ipa(raw: str) -> str:
    s = (raw or "").strip().split(",")[0].strip()
    s = s.strip("/[]() ")
    for ch in ("ˈ", "ˌ", "'", ".", "ː", ":", " ", "-", "·", "ˈ", "ˌ"):
        s = s.replace(ch, "")
    s = re.sub(r"\(r\)", "", s)
    # Normalize ECDICT & Unicode IPA variants
    trans = str.maketrans({
        "ә": "ə",
        "ɜ": "ə",
        "ʌ": "ə",
        "ɔ": "ɒ",
        "ɛ": "e",
        "ɪ": "i",
        "ʊ": "u",
        "ɡ": "g",
    })
    return s.translate(trans)


def is_trivial_suffix_pair(a: str, b: str) -> bool:
    s, l = (a, b) if len(a) <= len(b) else (b, a)
    if l in (s + "s", s + "es", s + "d", s + "ed", s + "r", s + "er", s + "ly", s + "y", s + "n"):
        return True
    if s.endswith("y") and l in (s[:-1] + "ies", s[:-1] + "ied", s[:-1] + "ier"):
        return True
    return False


def build_confusables(
    union: set[str],
    wn_data: dict,
    ec_exchange_pairs: dict[str, set[str]],
    wb_ipa: dict[str, str],
    ec_freq: dict[str, int],
) -> tuple[dict[str, list[str]], dict]:
    sorted_union = sorted(w for w in union if re.match(r"^[a-z]{2,}$", w))
    union_alpha = set(sorted_union)

    # Prebuild WordNet derivation closure (1-hop + 2-hop siblings sharing stem)
    wn_derivs: dict[str, set[str]] = defaultdict(set)
    for w, rel in wn_data.items():
        ds = set(rel.get("derivatives") or [])
        for b in rel.get("base_candidates") or []:
            if b.get("word"):
                ds.add(b["word"])
        for d in ds:
            wn_derivs[w].add(d)
            wn_derivs[d].add(w)

    def is_excluded_pair(a: str, b: str) -> bool:
        if a == b:
            return True
        if b in wn_derivs.get(a, ()):
            return True
        if b in ec_exchange_pairs.get(a, ()):
            return True
        if is_uk_us_variant(a, b):
            return True
        if is_trivial_suffix_pair(a, b):
            return True
        return False

    # adj map: word -> dict[cand, (tier, score)]
    cands: dict[str, dict[str, tuple[int, float]]] = defaultdict(dict)

    def add_pair(a: str, b: str, tier: int, score: float):
        if a not in union_alpha or b not in union_alpha or a == b:
            return
        prev = cands[a].get(b)
        val = (tier, score)
        if prev is None or val < prev:
            cands[a][b] = val

    # --- Tier 1: Curated classic confusable pools (165+ groups) ---
    active_tier1_groups = 0
    for grp in CURATED_CONFUSABLE_GROUPS:
        members = [w.strip().lower() for w in grp if w.strip().lower() in union_alpha]
        if len(members) >= 2:
            active_tier1_groups += 1
            for i, a in enumerate(members):
                for j, b in enumerate(members):
                    if i != j and not is_uk_us_variant(a, b):
                        add_pair(a, b, 1, float(abs(i - j)))

    # --- Tier 2: Edit-distance = 1 (same first letter, len >= 5, exclude WN deriv + ECDICT exchange) ---
    # Bucket by (first_letter, length) to keep lookup O(N)
    buckets_fl: dict[tuple[str, int], list[str]] = defaultdict(list)
    for w in sorted_union:
        if len(w) >= 5:
            buckets_fl[(w[0], len(w))].append(w)

    tier2_pairs = 0
    for (fl, ln), ws in buckets_fl.items():
        # Same length: substitution or transposition (damerau_levenshtein == 1)
        for i in range(len(ws)):
            a = ws[i]
            for j in range(i + 1, len(ws)):
                b = ws[j]
                if damerau_levenshtein(a, b) == 1 and not is_excluded_pair(a, b):
                    frq_penalty = (ec_freq.get(a, 15000) + ec_freq.get(b, 15000)) / 100000.0
                    add_pair(a, b, 2, frq_penalty)
                    add_pair(b, a, 2, frq_penalty)
                    tier2_pairs += 1
        # Length diff = 1: insertion/deletion
        ws_next = buckets_fl.get((fl, ln + 1), [])
        for a in ws:
            for b in ws_next:
                if levenshtein_bounded(a, b, 1) == 1 and not is_excluded_pair(a, b):
                    frq_penalty = (ec_freq.get(a, 15000) + ec_freq.get(b, 15000)) / 100000.0
                    add_pair(a, b, 2, frq_penalty)
                    add_pair(b, a, 2, frq_penalty)
                    tier2_pairs += 1

    # --- Tier 3: Normalized IPA distance <= 1 ---
    norm_ipas: dict[str, str] = {}
    by_exact_ipa: dict[str, list[str]] = defaultdict(list)
    by_ipa_len: dict[int, list[tuple[str, str]]] = defaultdict(list)
    for w in sorted_union:
        nip = normalize_ipa(wb_ipa.get(w, ""))
        if len(nip) >= 2:
            norm_ipas[w] = nip
            by_exact_ipa[nip].append(w)
            if len(w) >= 4 and len(nip) >= 4:
                by_ipa_len[len(nip)].append((w, nip))

    tier3_homo_pairs = 0
    for nip, ws in by_exact_ipa.items():
        if len(ws) < 2:
            continue
        for i in range(len(ws)):
            a = ws[i]
            for j in range(i + 1, len(ws)):
                b = ws[j]
                if not is_excluded_pair(a, b):
                    add_pair(a, b, 3, 0.0)
                    add_pair(b, a, 3, 0.0)
                    tier3_homo_pairs += 1

    # IPA distance == 1 (only when len(w) >= 4, len(ipa) >= 4, AND same initial phoneme or strong spelling overlap)
    tier3_near_pairs = 0
    for ln, items in by_ipa_len.items():
        # Compare within same len and len + 1
        other_items = items + by_ipa_len.get(ln + 1, [])
        # Group by initial phoneme to avoid O(N^2) and suppress unrelated rhymes (cat/bat)
        by_head: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for w, nip in other_items:
            by_head[nip[0]].append((w, nip))
        for w, nip in items:
            if len(nip) != ln:
                continue
            for w2, nip2 in by_head.get(nip[0], []):
                if w >= w2:
                    continue
                if nip == nip2:
                    continue
                if levenshtein_bounded(nip, nip2, 1) == 1 and not is_excluded_pair(w, w2):
                    # Require close spelling as well (<=2 edits, or <=3 edits for >=7-char same-initial words)
                    # so short words with unrelated spellings (e.g. leader vs liquor) are never paired.
                    sp_dist = levenshtein_bounded(w, w2, 3)
                    close_spelling = (sp_dist <= 2) or (w[0] == w2[0] and min(len(w), len(w2)) >= 7 and sp_dist <= 3)
                    if close_spelling:
                        frq_penalty = 1.0 + (ec_freq.get(w, 15000) + ec_freq.get(w2, 15000)) / 100000.0
                        add_pair(w, w2, 3, frq_penalty)
                        add_pair(w2, w, 3, frq_penalty)
                        tier3_near_pairs += 1

    # Rank and cap at MAX_CONFUSABLES per word
    confusables: dict[str, list[str]] = {}
    for w in sorted_union:
        if w not in cands:
            continue
        ranked = [
            cw for cw, _ in sorted(cands[w].items(), key=lambda kv: (kv[1][0], kv[1][1], kv[0]))
        ][:MAX_CONFUSABLES]
        if ranked:
            confusables[w] = ranked

    meta = {
        "curated_groups_defined": len(CURATED_CONFUSABLE_GROUPS),
        "curated_groups_active_in_union": active_tier1_groups,
        "tier2_ed1_pairs": tier2_pairs,
        "tier3_ipa_homophone_pairs": tier3_homo_pairs,
        "tier3_ipa_dist1_pairs": tier3_near_pairs,
    }
    return confusables, meta


# =========================================================================
# MAIN & SELF-CHECKS
# =========================================================================

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-seconds", type=int, default=260, help="Graceful time budget for Datamuse API")
    parser.add_argument("--max-words", type=int, default=2800, help="Max Datamuse words to fetch if not cached")
    parser.add_argument("--target-colloc", type=int, default=1800, help="Stop Datamuse fetching once delta_eff collocation hits this count (~50%)")
    parser.add_argument("--skip-network", action="store_true", help="Only use cached Datamuse + local phrases")
    args = parser.parse_args()

    (
        union, w4_set, c6_set, delta_eff, existing_colloc,
        wb_pos, wb_ipa, p4, p6, wn_data, ec_freq, ec_coca, ec_foreign, ec_pos, ec_exchange_pairs,
    ) = load_all_inputs()

    # 1. Collocations
    tier1 = build_tier1_phrases(delta_eff, p4, p6)
    print(f"[colloc] Tier 1 (phrases reverse-lookup) hits on delta_eff: {len(tier1)}/{len(delta_eff)}")

    dm_cache = load_datamuse_cache()
    print(f"[colloc] Loaded Datamuse cache entries: {len(dm_cache)}")

    # Count cached tier2 hits already on disk before fetching more
    cached_t2_hits = sum(
        1 for w in delta_eff
        if w not in tier1 and w not in existing_colloc and w in dm_cache
        and extract_clean_datamuse_colloc(w, dm_cache[w], union, wb_pos, ec_pos, ec_freq, ec_coca, ec_foreign)
    )
    baseline_colloc = len(set(tier1.keys()) | (set(existing_colloc.keys()) & delta_eff)) + cached_t2_hits
    print(f"[colloc] Baseline before network fetch: {baseline_colloc}/{len(delta_eff)} ({baseline_colloc/len(delta_eff)*100:.1f}%)")

    # Words in delta_eff that still need Tier 2 collocation
    need_dm = [
        w for w in sorted(delta_eff)
        if w not in tier1 and w not in existing_colloc and w not in dm_cache
    ]
    # Prioritize higher-frequency CET-6 core words first
    need_dm.sort(key=lambda w: (ec_freq.get(w, 999999), w))
    to_fetch = [] if (args.skip_network or baseline_colloc >= args.target_colloc) else need_dm[: args.max_words]

    if to_fetch:
        print(f"[colloc] Fetching Datamuse rel_bga/rel_bgb (target={args.target_colloc}, budget={args.max_seconds}s)...")
        t0 = time.time()
        fetched = 0
        new_t2_hits = 0
        rate_limited = False
        with ThreadPoolExecutor(max_workers=8) as pool:
            futs = {}
            idx = 0
            batch_limit = 24
            while idx < len(to_fetch) or futs:
                while (
                    idx < len(to_fetch)
                    and len(futs) < batch_limit
                    and (time.time() - t0) < args.max_seconds
                    and not rate_limited
                    and (baseline_colloc + new_t2_hits) < args.target_colloc
                ):
                    w = to_fetch[idx]
                    futs[pool.submit(fetch_datamuse_word, w)] = w
                    idx += 1
                if not futs:
                    break
                done_one = False
                for fut in as_completed(list(futs.keys()), timeout=10):
                    done_one = True
                    futs.pop(fut, None)
                    w, entry, rl = fut.result()
                    if rl:
                        rate_limited = True
                        print("[colloc] Datamuse HTTP 429 received — stopping network fetches gracefully.")
                    elif entry is not None:
                        dm_cache[w] = entry
                        fetched += 1
                        if extract_clean_datamuse_colloc(w, entry, union, wb_pos, ec_pos, ec_freq, ec_coca, ec_foreign):
                            new_t2_hits += 1
                    if fetched and fetched % 150 == 0:
                        save_datamuse_cache(dm_cache)
                        cur_total = baseline_colloc + new_t2_hits
                        print(f"  ... fetched {fetched}, valid_colloc={cur_total}/{len(delta_eff)} ({cur_total/len(delta_eff)*100:.1f}%), elapsed {time.time()-t0:.1f}s")
                    if (time.time() - t0) >= args.max_seconds or rate_limited or (baseline_colloc + new_t2_hits) >= args.target_colloc:
                        break
                if not done_one:
                    break
        save_datamuse_cache(dm_cache)
        print(f"[colloc] Datamuse fetch finished: +{fetched} cached (+{new_t2_hits} valid collocs, total cache={len(dm_cache)}) in {time.time()-t0:.1f}s")

    collocations: dict[str, str] = {}
    tier1_used = 0
    tier2_used = 0
    for w in sorted(delta_eff):
        if w in tier1:
            collocations[w] = tier1[w]
            tier1_used += 1
        elif w in dm_cache:
            c = extract_clean_datamuse_colloc(w, dm_cache[w], union, wb_pos, ec_pos, ec_freq, ec_coca, ec_foreign)
            if c:
                collocations[w] = c
                tier2_used += 1

    # Also compute Tier 1 phrases for non-delta CET-6 words if helpful (optional, focused on delta_eff)
    # Check coverage on delta_eff (existing + new)
    delta_with_colloc = sum(1 for w in delta_eff if w in collocations or w in existing_colloc)

    # 2. Confusables
    confusables, conf_meta = build_confusables(union, wn_data, ec_exchange_pairs, wb_ipa, ec_freq)
    delta_with_conf = sum(1 for w in delta_eff if w in confusables)
    union_with_conf = len(confusables)

    # 3. Strict self-checks
    self_refs = 0
    dups = 0
    out_of_union = 0
    for w, lst in confusables.items():
        if w in lst:
            self_refs += 1
        if len(lst) != len(set(lst)):
            dups += 1
        for c in lst:
            if c not in union:
                out_of_union += 1

    junk_bigrams = []
    for w, col_str in collocations.items():
        for seg in col_str.split("；"):
            eng = re.sub(r"\s*\(.*?\)\s*$", "", seg).strip().lower()
            toks = eng.split()
            if not toks:
                junk_bigrams.append((w, seg))
                continue
            # Check partner token (the non-headword token) for 2-word Datamuse bigrams
            if w not in tier1 and len(toks) == 2:
                a, b = toks
                partner = b if a == w else (a if b == w else "")
                if not partner:
                    junk_bigrams.append((w, seg))
                elif partner in COLLOC_STOPWORDS and not (b == partner and b in ALLOWED_VERB_PREPS):
                    junk_bigrams.append((w, seg))
                if b in ("and", "or", "the", "a", "an", "of", "that", "which", "is", "are", "was", "were"):
                    junk_bigrams.append((w, seg))

    assert self_refs == 0, f"Found {self_refs} confusable self-refs!"
    assert dups == 0, f"Found {dups} confusable duplicates!"
    assert out_of_union == 0, f"Found {out_of_union} confusables outside 7,022 union!"
    assert len(junk_bigrams) == 0, f"Found junk bigrams: {junk_bigrams[:10]}"

    payload = {
        "meta": {
            "union_size": len(union),
            "delta_eff_size": len(delta_eff),
            "collocations": {
                "tier1_phrases_delta": tier1_used,
                "tier2_datamuse_delta": tier2_used,
                "total_new_delta": len(collocations),
                "total_delta_eff_with_existing": delta_with_colloc,
                "delta_eff_pct": round(delta_with_colloc / len(delta_eff) * 100, 1),
            },
            "confusables": {
                **conf_meta,
                "union_covered": union_with_conf,
                "union_pct": round(union_with_conf / len(union) * 100, 1),
                "delta_eff_covered": delta_with_conf,
                "delta_eff_pct": round(delta_with_conf / len(delta_eff) * 100, 1),
            },
            "checks": {
                "self_refs": self_refs,
                "duplicates": dups,
                "out_of_union": out_of_union,
                "junk_bigrams": len(junk_bigrams),
            },
        },
        "collocations": collocations,
        "confusables": confusables,
    }

    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[done] Wrote {OUT_JSON} ({OUT_JSON.stat().st_size:,} bytes)")
    print(
        f"  Collocations (delta_eff n={len(delta_eff)}): tier1={tier1_used}, tier2={tier2_used}, "
        f"new={len(collocations)}, with_existing={delta_with_colloc} ({delta_with_colloc/len(delta_eff)*100:.1f}%)"
    )
    print(
        f"  Confusables: union={union_with_conf}/{len(union)} ({union_with_conf/len(union)*100:.1f}%), "
        f"delta_eff={delta_with_conf}/{len(delta_eff)} ({delta_with_conf/len(delta_eff)*100:.1f}%)"
    )
    print(f"  Tier 1 curated groups active: {conf_meta['curated_groups_active_in_union']}/{conf_meta['curated_groups_defined']}")
    print(f"  Checks: self_refs={self_refs}, duplicates={dups}, out_of_union={out_of_union}, junk_bigrams={len(junk_bigrams)}")

    rng = random.Random(42)
    col_pool = sorted(collocations.keys())
    conf_pool = [w for w in sorted(delta_eff) if w in confusables]
    print("\n--- Random 15 collocation samples (delta_eff) ---")
    for w in rng.sample(col_pool, min(15, len(col_pool))):
        print(f"  {w:16s} -> {collocations[w]}")
    print("\n--- Random 15 confusable samples (delta_eff) ---")
    for w in rng.sample(conf_pool, min(15, len(conf_pool))):
        print(f"  {w:16s} -> {confusables[w]}")


if __name__ == "__main__":
    main()
