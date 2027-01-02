#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Idempotent dual-track wordbank enrichment & compaction pipeline.

Reads:
  - Open-source MIT-licensed ECDICT CSV snapshot (from scratch by default)
  - words_data.js (preserves all 3,137 curated entries; adds structured root, isUnexpected, freq, examLevel)
  - cet6_words_data.js (handles both legacy CET6_VOCABULARY_PACKS and compact CET6_DATA_COMPACT)
  - scripts/canonical_roots.py & scripts/morpho_analyzer.py
  - UNEXPECTED_WORDS_SET parsed directly from index.html

Writes:
  - words_data.js (backward-compatible window.WORDS_DATA)
  - cet6_words_data.js (compact deduplicated window.CET6_DATA_COMPACT + pure-JS unpacker
    populating window.CET6_VOCABULARY_PACKS; ZERO localStorage side effects)
  - scripts/enrich_report.json (transparent before/after metrics)
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import re
import sys
import time
from collections import Counter, defaultdict
from typing import Any

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS_DIR = WORKSPACE / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import canonical_roots as cr  # noqa: E402
import morpho_analyzer as ma  # noqa: E402
import basic_words_filter as bwf  # noqa: E402

DEFAULT_ECDICT = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\ecdict.csv"
)
DEFAULT_WORDNET_REL = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\wordnet_cet6_relations.json"
)
DEFAULT_COLLOC_CONF = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\cet6_colloc_confusables.json"
)
DEFAULT_WIKT_ETYM = pathlib.Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch\wiktionary_etymology_cet6.json"
)
WORDS_JS = WORKSPACE / "words_data.js"
CET6_JS = WORKSPACE / "cet6_words_data.js"
INDEX_HTML = WORKSPACE / "index.html"
REPORT_JSON = WORKSPACE / "scripts" / "enrich_report.json"
PHASE3_AUDIT_JSON = WORKSPACE / "scripts" / "phase3_sample_audit.json"
ETYM_AUDIT_JSON = WORKSPACE / "scripts" / "etymology_sample_audit.json"

WORDS_MARKER = '(typeof window !== "undefined" ? window : global).WORDS_DATA = '
VALID_ANALYSIS_TYPES = {"构词", "词源", "派生", "引申", "拟声", "词根", "复合"}

LEGACY_COLLOCATION_FIXES: dict[str, str] = {
    "function": "objective function (目标函数)；function as (充当，起……作用)",
    "therefore": "therefore conclude (因此得出结论)；and therefore (因而，因此)",
}

# Manual verified IPA ONLY for real CET-6 words where ECDICT lacks phonetic
VERIFIED_EXTRA_IPA: dict[str, str] = {
    "barracks": "/ˈbærəks/",
    "deployment": "/dɪˈplɔɪmənt/",
    "derailment": "/dɪˈreɪlmənt/",
    "destined": "/ˈdestɪnd/",
    "firework": "/ˈfaɪəwɜːk/",
    "grown-up": "/ˈɡrəʊn ʌp/",
    "intrinsically": "/ɪnˈtrɪnzɪkli/",
    "inversely": "/ɪnˈvɜːsli/",
    "mindset": "/ˈmaɪndset/",
    "positively": "/ˈpɒzətɪvli/",
    "smuggling": "/ˈsmʌɡlɪŋ/",
    "consistently": "/kənˈsɪstəntli/",
    "consultancy": "/kənˈsʌltənsi/",
    "disillusioned": "/ˌdɪsɪˈluːʒnd/",
    "distil": "/dɪˈstɪl/",
    "first-rate": "/ˌfɜːst ˈreɪt/",
    "grants": "/ɡrɑːnts/",
    "hypotheses": "/haɪˈpɒθəsiːz/",
    "indefinitely": "/ɪnˈdefɪnətli/",
    "instinctively": "/ɪnˈstɪŋktɪvli/",
    "intellectually": "/ˌɪntəˈlektʃuəli/",
    "ironically": "/aɪˈrɒnɪkli/",
    "paradoxically": "/ˌpærəˈdɒksɪkli/",
    "predominantly": "/prɪˈdɒmɪnəntli/",
    "sitting-room": "/ˈsɪtɪŋ ruːm/",
    "superficially": "/ˌsuːpəˈfɪʃəli/",
    "surprisingly": "/səˈpraɪzɪŋli/",
    "theatre": "/ˈθɪətə(r)/",
    "vividly": "/ˈvɪvɪdli/",
    "waggon": "/ˈwæɡən/",
    "well-known": "/ˌwel ˈnəʊn/",
    "world-wide": "/ˌwɜːld ˈwaɪd/",
}

VERIFIED_EXTRA_POS: dict[str, str] = {
    "alas": "int.",
    "antisocial": "adj.",
    "attent": "adj.",
    "crippling": "adj.",
    "funding": "n.",
    "grants": "n.",
    "homogenization": "n.",
    "intrinsically": "adv.",
    "rainforest": "n.",
    "reflexion": "n.",
}

# Genuine etymology/semantic-extension analyses for newly synced polysemy words (NO fake roots)
POLYSEMY_EXTRA_ANALYSIS: dict[str, tuple[str, str]] = {
    "figure": ("fig(塑造/形状) + -ure → 塑造出来的轮廓 → 外形、人物、数字；动词引申为“认为/计算”。", "构词"),
    "issue": ("拉丁语 exire(向外走)经法语演变而来 → 流出的东西 → 发行/出版；引申为“议题、问题、后果”。", "词源"),
    "last": ("古英语 læst(足迹/持续) → 走到尽头 → 最后的；动词引申为“持续、维持”。", "引申"),
    "object": ("ob-(朝向/对着) + ject(投掷) → 摆在眼前的东西 → 物体/目标；重音后移作动词表“反对”。", "构词"),
    "park": ("古法语 parc(围起来的林地) → 公园；引申为把车“停放”进划定区域。", "引申"),
    "post": ("拉丁语 postis(木柱)/ponere(放置) → 柱子/驿站 → 邮政、岗位；引申为“张贴、派驻”。", "词源"),
    "rest": ("古英语 rest(歇息) / 法语 rester(留下) → 休息；亦引申为“剩余部分”或“取决于(rest on)”。", "词源"),
    "safe": ("拉丁语 salvus(完好无损) → 安全的；名词引申为“保险箱”。", "词源"),
    "save": ("拉丁语 salvare(保全) → 拯救；引申为“节省/保存”；熟词生义作介词表“除……之外”。", "引申"),
    "sentence": ("sent(感觉/判断) + -ence → 法官表达的裁断 → 判决、刑罚；语言学引申为“完整的句子”。", "构词"),
    "stand": ("古英语 standan(站立) → 站立；引申为“忍受(can't stand)、立场、摊位、看台”。", "引申"),
    "state": ("stat(站立/状态) + -e → 所处的状态 → 状况、国家、州；动词引申为“陈述、声明”。", "构词"),
    "still": ("古英语 stille(静止/安静) → 静止的、平静的；副词引申为“仍然、更加”；蒸馏器亦称 still。", "引申"),
    "strong": ("古英语 strang(强壮/紧实) → 强壮的；引申为“浓烈的(茶/味道)、坚定的、有力的”。", "引申"),
    "suit": ("拉丁语 sequi(跟随) → 成套随行的东西 → 套装/诉讼；动词引申为“适合、迎合”。", "词源"),
    "tie": ("古英语 tīeg(绳索/结) → 系/绑；引申为“领带、纽带、平局”。", "引申"),
    "time": ("古英语 tīma(时段) → 时间/次数；动词引申为“测定时间、安排时机”。", "引申"),
    "tip": ("中古英语 tip(尖端) → 末梢/顶部；熟词生义作“小费、实用建议、轻倒/倾斜”。", "引申"),
    "top": ("古英语 top(顶端) → 顶点/最高级；动词引申为“居……之首、超过”。", "引申"),
    "touch": ("古法语 tochier(轻触) → 触碰；引申为“打动、涉及、略微的润色(a touch of)”。", "引申"),
    "treat": ("tract(拉/处理)变体 → 处理/对待；引申为“治疗、请客款待、乐事”。", "构词"),
    "voice": ("拉丁语 vox(声音) → 嗓音/意见；熟词生义作动词表“表达、吐露(意见/关切)”。", "词源"),
    "war": ("古日耳曼语 werra(纷争) → 战争；引申为长期的“冲突、斗争(war on poverty)”。", "词源"),
    "win": ("古英语 winnan(争取/劳作) → 获胜；引申为“赢得(支持/声誉/合同)”。", "引申"),
    "wood": ("古英语 wudu(林木) → 木材；复数 woods 或熟词生义常指“树林、森林”。", "引申"),
    "work": ("古英语 weorc(劳作) → 工作；复数 works 指“作品/工厂”，动词熟词生义表“起作用、奏效”。", "引申"),
    "yard": ("古英语 geard(围栏)/gerd(丈量棍) → 庭院；长度单位“码(约0.914米)”。", "词源"),
}
CURATED_CET6_DELTA_EXTRA: dict[str, dict[str, Any]] = {
    "abbreviate": {
        "collocation": "abbreviate a word/name (缩写词语/姓名)",
        "synonyms": ["shorten", "abridge", "condense"],
        "antonyms": ["expand", "lengthen"],
        "sentenceEn": "We often abbreviate the United Nations as the UN in academic reports.",
        "sentenceCn": "在学术报告中，我们常把联合国缩写为 UN。",
    },
    "abide": {
        "collocation": "abide by the rules/law (遵守规则/法律)",
        "synonyms": ["comply", "obey", "endure"],
        "antonyms": ["violate", "defy"],
        "sentenceEn": "All applicants must abide by the university's code of conduct.",
        "sentenceCn": "所有申请者都必须遵守学校的行为准则。",
    },
    "abolish": {
        "collocation": "abolish a law/system/tax (废除法律/制度/税种)",
        "synonyms": ["eliminate", "repeal", "end"],
        "antonyms": ["establish", "retain"],
        "sentenceEn": "The parliament voted to abolish the outdated tariff policy.",
        "sentenceCn": "议会投票废除了过时的关税政策。",
        "writingUpgrade": "abolish (替代 get rid of / stop a law)",
        "register": "formal",
    },
    "abort": {
        "collocation": "abort a mission/launch/plan (中止任务/发射/计划)",
        "synonyms": ["cancel", "halt", "terminate"],
        "antonyms": ["continue", "proceed"],
        "sentenceEn": "Engineers had to abort the rocket launch due to severe weather.",
        "sentenceCn": "由于恶劣天气，工程师不得不中止火箭发射。",
    },
    "absorption": {
        "collocation": "absorption of nutrients/knowledge (营养/知识的吸收)",
        "synonyms": ["assimilation", "engrossment"],
        "antonyms": ["emission", "rejection"],
    },
    "abundance": {
        "collocation": "in abundance (大量，丰富)；an abundance of resources (丰富的资源)",
        "synonyms": ["plenty", "profusion", "wealth"],
        "antonyms": ["scarcity", "shortage"],
        "writingUpgrade": "an abundance of (替代 lots of / plenty of)",
        "register": "formal",
    },
    "acclaim": {
        "collocation": "critical acclaim (评论界赞誉)；win wide acclaim (赢得广泛赞誉)",
        "synonyms": ["praise", "applaud", "commend"],
        "antonyms": ["criticize", "condemn"],
        "writingUpgrade": "acclaim (替代 praise highly)",
        "register": "formal",
    },
    "accommodate": {
        "collocation": "accommodate demands/guests (满足需求/容纳宾客)",
        "synonyms": ["house", "adapt", "accede"],
        "antonyms": ["reject", "refuse"],
    },
    "acquaint": {
        "collocation": "be acquainted with (熟悉，了解)；acquaint oneself with (使自己熟悉)",
        "synonyms": ["familiarize", "inform"],
        "antonyms": ["alienate"],
        "sentenceEn": "New staff should acquaint themselves with emergency evacuation routes.",
        "sentenceCn": "新员工应熟悉紧急疏散路线。",
    },
    "acquisitive": {
        "collocation": "an acquisitive society/mind (贪婪追逐物质的社会/求知欲强的心态)",
        "synonyms": ["greedy", "avaricious"],
        "antonyms": ["generous", "altruistic"],
    },
    "adept": {
        "collocation": "be adept at (精通于，擅长于)",
        "synonyms": ["proficient", "skilled", "accomplished"],
        "antonyms": ["clumsy", "inept"],
        "writingUpgrade": "be adept at (替代 be good at)",
        "register": "formal",
    },
    "adhere": {
        "collocation": "adhere to principles/standards (遵守原则/标准)",
        "synonyms": ["stick", "comply", "conform"],
        "antonyms": ["abandon", "violate"],
        "writingUpgrade": "adhere to (替代 follow strictly)",
        "register": "formal",
    },
    "adjoin": {
        "collocation": "adjoin the park/border (毗邻公园/边界)",
        "synonyms": ["border", "abut"],
        "antonyms": ["separate"],
    },
    "adverse": {
        "collocation": "adverse effects/weather/conditions (不利影响/恶劣天气/逆境)",
        "synonyms": ["unfavorable", "harmful", "hostile"],
        "antonyms": ["favorable", "beneficial"],
        "writingUpgrade": "adverse (替代 bad / negative)",
        "register": "formal",
        "sentenceEn": "Prolonged drought had an adverse impact on regional grain output.",
        "sentenceCn": "持续干旱对地区粮食产量产生了不利影响。",
    },
    "aesthetic": {
        "collocation": "aesthetic value/appeal/sense (审美价值/美感)",
        "synonyms": ["artistic", "tasteful"],
        "antonyms": ["unattractive"],
        "register": "formal",
    },
    "affiliate": {
        "collocation": "be affiliated with (隶属于，附属于)",
        "synonyms": ["associate", "connect", "ally"],
        "antonyms": ["detach", "separate"],
    },
    "afflict": {
        "collocation": "be afflicted with disease/poverty (遭受疾病/贫困折磨)",
        "synonyms": ["plague", "torment", "distress"],
        "antonyms": ["comfort", "relieve"],
        "writingUpgrade": "afflict (替代 trouble / hurt severely)",
        "register": "formal",
    },
    "aggravate": {
        "collocation": "aggravate a problem/crisis/condition (加剧问题/危机/病情)",
        "synonyms": ["worsen", "exacerbate", "intensify"],
        "antonyms": ["alleviate", "ease", "mitigate"],
        "writingUpgrade": "aggravate (替代 make worse)",
        "register": "formal",
        "sentenceEn": "Delayed maintenance can aggravate existing traffic congestion.",
        "sentenceCn": "维护延迟可能会加剧现有的交通拥堵。",
    },
    "alleviate": {
        "collocation": "alleviate poverty/pain/pressure (缓解贫困/疼痛/压力)",
        "synonyms": ["ease", "relieve", "mitigate"],
        "antonyms": ["aggravate", "worsen"],
        "writingUpgrade": "alleviate (替代 reduce / make less painful)",
        "register": "formal",
        "sentenceEn": "Public transit expansion helps alleviate urban air pollution.",
        "sentenceCn": "扩展公共交通有助于缓解城市空气污染。",
    },
    "ambiguous": {
        "collocation": "ambiguous attitude/wording/result (模棱两可的态度/措辞/结果)",
        "synonyms": ["vague", "unclear", "equivocal"],
        "antonyms": ["explicit", "unambiguous", "clear"],
        "writingUpgrade": "ambiguous (替代 unclear)",
        "register": "formal",
    },
    "ambient": {
        "collocation": "ambient temperature/noise/light (环境温度/噪音/光线)",
        "synonyms": ["surrounding", "environmental"],
    },
    "ample": {
        "collocation": "ample evidence/time/opportunity (充足的证据/时间/机会)",
        "synonyms": ["abundant", "plentiful", "sufficient"],
        "antonyms": ["scarce", "insufficient"],
        "writingUpgrade": "ample (替代 enough)",
        "register": "formal",
    },
    "analogue": {
        "collocation": "a direct analogue to (与……直接类似的事物)；analogue signal (模拟信号)",
        "synonyms": ["counterpart", "parallel", "equivalent"],
        "antonyms": ["opposite"],
    },
    "anonymous": {
        "collocation": "an anonymous donor/source/survey (匿名捐赠者/消息来源/调查)",
        "synonyms": ["unnamed", "unidentified"],
        "antonyms": ["named", "identified"],
    },
    "appalling": {
        "collocation": "appalling conditions/weather (骇人听闻的条件/恶劣天气)",
        "synonyms": ["shocking", "dreadful", "horrifying"],
        "antonyms": ["admirable", "pleasant"],
    },
    "articulate": {
        "collocation": "articulate a vision/view (清晰表达愿景/观点)",
        "synonyms": ["express", "eloquent", "coherent"],
        "antonyms": ["inarticulate", "vague"],
        "writingUpgrade": "articulate (替代 say clearly)",
        "register": "formal",
    },
    "autonomous": {
        "collocation": "autonomous vehicle/region (自动驾驶车辆/自治区)",
        "synonyms": ["independent", "self-governing"],
        "antonyms": ["dependent", "subordinate"],
        "register": "formal",
    },
    "averse": {
        "collocation": "be averse to risk/change (厌恶风险/反对改变)",
        "synonyms": ["opposed", "reluctant", "loath"],
        "antonyms": ["eager", "willing", "keen"],
    },
    "conspicuous": {
        "collocation": "conspicuous feature/contrast (显眼的特征/鲜明对比)",
        "synonyms": ["prominent", "noticeable", "striking"],
        "antonyms": ["obscure", "inconspicuous"],
        "writingUpgrade": "conspicuous (替代 very noticeable)",
        "register": "formal",
    },
    "constrain": {
        "collocation": "constrain growth/budget/choice (约束增长/预算/选择)",
        "synonyms": ["restrict", "limit", "curb"],
        "antonyms": ["liberate", "encourage"],
        "writingUpgrade": "constrain (替代 limit)",
        "register": "formal",
    },
    "contemplate": {
        "collocation": "contemplate the future/a career move (深思未来/考虑转行)",
        "synonyms": ["consider", "ponder", "envision"],
        "antonyms": ["ignore", "dismiss"],
        "writingUpgrade": "contemplate (替代 think carefully about)",
        "register": "formal",
    },
    "correlate": {
        "collocation": "correlate strongly with (与……高度相关)",
        "synonyms": ["associate", "link", "correspond"],
        "antonyms": ["disconnect"],
        "writingUpgrade": "correlate with (替代 be related to)",
        "register": "formal",
    },
    "curtail": {
        "collocation": "curtail spending/emissions/freedom (削减开支/排放/自由)",
        "synonyms": ["reduce", "cut", "restrict"],
        "antonyms": ["expand", "extend", "increase"],
        "writingUpgrade": "curtail (替代 cut down / reduce)",
        "register": "formal",
        "sentenceEn": "The city introduced pricing policies to curtail peak-hour emissions.",
        "sentenceCn": "该市出台了定价政策以削减高峰时段的排放量。",
    },
    "deteriorate": {
        "collocation": "deteriorate rapidly/steadily (迅速/持续恶化)",
        "synonyms": ["worsen", "decline", "degrade"],
        "antonyms": ["improve", "recover"],
        "writingUpgrade": "deteriorate (替代 get worse)",
        "register": "formal",
    },
    "diminish": {
        "collocation": "diminish the risk/value/influence (降低风险/价值/影响)",
        "synonyms": ["reduce", "decrease", "lessen"],
        "antonyms": ["amplify", "increase", "enhance"],
        "writingUpgrade": "diminish (替代 make smaller / weaker)",
        "register": "formal",
    },
    "eloquent": {
        "collocation": "an eloquent speech/speaker (雄辩的演讲/演说家)",
        "synonyms": ["articulate", "expressive", "persuasive"],
        "antonyms": ["inarticulate", "awkward"],
    },
    "endorse": {
        "collocation": "endorse a proposal/candidate (赞同/背书提案/候选人)",
        "synonyms": ["support", "approve", "back"],
        "antonyms": ["oppose", "reject"],
        "writingUpgrade": "endorse (替代 support publicly)",
        "register": "formal",
    },
    "enquire": {
        "collocation": "enquire about/into (询问/调查……)",
        "synonyms": ["ask", "investigate", "inquire"],
        "antonyms": ["ignore"],
    },
    "exacerbate": {
        "collocation": "exacerbate inequality/tension (加剧不平等/紧张局势)",
        "synonyms": ["aggravate", "worsen", "intensify"],
        "antonyms": ["alleviate", "ease", "mitigate"],
        "writingUpgrade": "exacerbate (替代 make much worse)",
        "register": "formal",
    },
    "exemplify": {
        "collocation": "exemplify the principle/trend (例证该原则/趋势)",
        "synonyms": ["illustrate", "demonstrate", "embody"],
        "writingUpgrade": "exemplify (替代 be a good example of)",
        "register": "formal",
    },
    "feasibility": {
        "collocation": "assess the feasibility of (评估……的可行性)",
        "synonyms": ["viability", "practicality"],
        "antonyms": ["impossibility"],
        "register": "formal",
    },
    "fluctuate": {
        "collocation": "fluctuate between A and B (在 A 和 B 之间波动)",
        "synonyms": ["vary", "oscillate", "shift"],
        "antonyms": ["stabilize"],
        "writingUpgrade": "fluctuate (替代 go up and down)",
        "register": "formal",
    },
    "hamper": {
        "collocation": "hamper progress/efforts/growth (阻碍进展/努力/增长)",
        "synonyms": ["hinder", "impede", "obstruct"],
        "antonyms": ["facilitate", "aid", "promote"],
        "writingUpgrade": "hamper (替代 slow down / stop)",
        "register": "formal",
    },
    "imminent": {
        "collocation": "imminent danger/collapse/arrival (迫在眉睫的危险/崩溃/到来)",
        "synonyms": ["impending", "forthcoming", "looming"],
        "antonyms": ["distant", "remote"],
    },
    "impede": {
        "collocation": "impede economic development (阻碍经济发展)",
        "synonyms": ["hinder", "hamper", "obstruct"],
        "antonyms": ["facilitate", "accelerate"],
        "writingUpgrade": "impede (替代 get in the way of)",
        "register": "formal",
    },
    "imperative": {
        "collocation": "it is imperative to do sth (做某事是当务之急)",
        "synonyms": ["essential", "crucial", "urgent"],
        "antonyms": ["optional", "trivial"],
        "writingUpgrade": "imperative (替代 very important / urgent)",
        "register": "formal",
    },
    "incentive": {
        "collocation": "financial incentive (经济激励)；provide an incentive to (激励去做)",
        "synonyms": ["motivation", "stimulus", "inducement"],
        "antonyms": ["deterrent", "disincentive"],
    },
    "inherent": {
        "collocation": "inherent flaw/risk/right (固有的缺陷/风险/权利)",
        "synonyms": ["intrinsic", "innate", "built-in"],
        "antonyms": ["external", "acquired"],
        "writingUpgrade": "inherent (替代 natural / built-in)",
        "register": "formal",
    },
    "inquire": {
        "collocation": "inquire into the cause (调查原因)；inquire about (询问)",
        "synonyms": ["ask", "investigate", "probe"],
    },
    "intact": {
        "collocation": "remain intact (保持完好无损)",
        "synonyms": ["undamaged", "whole", "unscathed"],
        "antonyms": ["damaged", "broken"],
    },
    "jeopardize": {
        "collocation": "jeopardize health/safety/peace (危及健康/安全/和平)",
        "synonyms": ["endanger", "threaten", "imperil"],
        "antonyms": ["protect", "safeguard"],
        "writingUpgrade": "jeopardize (替代 put in danger)",
        "register": "formal",
    },
    "manifest": {
        "collocation": "manifest itself in (在……中显现出来)",
        "synonyms": ["display", "reveal", "evident"],
        "antonyms": ["conceal", "hidden"],
        "register": "formal",
    },
    "mitigate": {
        "collocation": "mitigate the impact/risk/damage (减轻影响/风险/损害)",
        "synonyms": ["alleviate", "lessen", "ease"],
        "antonyms": ["aggravate", "exacerbate"],
        "writingUpgrade": "mitigate (替代 make less serious)",
        "register": "formal",
        "sentenceEn": "Wetland restoration can significantly mitigate seasonal flood risks.",
        "sentenceCn": "湿地修复能够显著减轻季节性洪涝风险。",
    },
    "obsolete": {
        "collocation": "become obsolete (变得过时淘汰)",
        "synonyms": ["outdated", "antiquated", "archaic"],
        "antonyms": ["modern", "current"],
        "writingUpgrade": "obsolete (替代 old and no longer used)",
        "register": "formal",
    },
    "overt": {
        "collocation": "overt hostility/support (公开的敌意/支持)",
        "synonyms": ["explicit", "open", "obvious"],
        "antonyms": ["covert", "hidden", "subtle"],
    },
    "plausible": {
        "collocation": "a plausible explanation/theory (看似合理的解释/理论)",
        "synonyms": ["credible", "believable", "reasonable"],
        "antonyms": ["implausible", "absurd"],
    },
    "pragmatic": {
        "collocation": "a pragmatic approach/solution (务实的方法/方案)",
        "synonyms": ["practical", "realistic"],
        "antonyms": ["idealistic", "impractical"],
        "register": "formal",
    },
    "prevalent": {
        "collocation": "prevalent attitude/problem (普遍的态度/问题)",
        "synonyms": ["widespread", "common", "pervasive"],
        "antonyms": ["rare", "scarce"],
        "writingUpgrade": "prevalent (替代 very common)",
        "register": "formal",
    },
    "proliferate": {
        "collocation": "proliferate rapidly (迅速激增/扩散)",
        "synonyms": ["multiply", "mushroom", "expand"],
        "antonyms": ["dwindle", "shrink"],
        "writingUpgrade": "proliferate (替代 increase very quickly)",
        "register": "formal",
    },
    "refrain": {
        "collocation": "refrain from smoking/commenting (克制/避免吸烟/评论)",
        "synonyms": ["abstain", "restrain", "forbear"],
        "antonyms": ["indulge"],
        "writingUpgrade": "refrain from (替代 stop yourself from)",
        "register": "formal",
    },
    "resilient": {
        "collocation": "a resilient economy/ecosystem (富有韧性的经济/生态系统)",
        "synonyms": ["adaptable", "robust", "flexible"],
        "antonyms": ["fragile", "vulnerable"],
    },
    "restrain": {
        "collocation": "restrain oneself from (克制自己不……)",
        "synonyms": ["curb", "control", "contain"],
        "antonyms": ["release", "unleash"],
    },
    "rigorous": {
        "collocation": "rigorous standards/testing/analysis (严格的标准/测试/分析)",
        "synonyms": ["strict", "thorough", "stringent"],
        "antonyms": ["lax", "lenient", "careless"],
        "writingUpgrade": "rigorous (替代 very strict)",
        "register": "formal",
    },
    "scrutinize": {
        "collocation": "scrutinize data/contracts (仔细审查数据/合同)",
        "synonyms": ["examine", "inspect", "audit"],
        "antonyms": ["overlook", "glance"],
        "writingUpgrade": "scrutinize (替代 look at very carefully)",
        "register": "formal",
    },
    "spontaneous": {
        "collocation": "spontaneous reaction/applause (自发的反应/掌声)",
        "synonyms": ["impromptu", "instinctive", "unplanned"],
        "antonyms": ["deliberate", "planned"],
    },
    "subsistence": {
        "collocation": "subsistence farming/level (自给农业/勉强维持生计的水平)",
        "synonyms": ["survival", "livelihood"],
    },
    "tangible": {
        "collocation": "tangible results/benefits/evidence (切实的成果/收益/证据)",
        "synonyms": ["concrete", "palpable", "real"],
        "antonyms": ["abstract", "intangible"],
        "writingUpgrade": "tangible (替代 real / clear)",
        "register": "formal",
    },
    "tentative": {
        "collocation": "a tentative plan/conclusion (暂定的计划/初步结论)",
        "synonyms": ["provisional", "preliminary", "uncertain"],
        "antonyms": ["definite", "conclusive"],
    },
    "undermine": {
        "collocation": "undermine trust/authority/stability (削弱信任/权威/稳定)",
        "synonyms": ["weaken", "erode", "subvert"],
        "antonyms": ["strengthen", "reinforce", "bolster"],
        "writingUpgrade": "undermine (替代 weaken gradually)",
        "register": "formal",
    },
    "utilize": {
        "collocation": "utilize resources/technology (有效利用资源/技术)",
        "synonyms": ["use", "employ", "harness"],
        "antonyms": ["waste"],
        "writingUpgrade": "utilize (替代 use)",
        "register": "formal",
    },
    "viable": {
        "collocation": "a viable alternative/solution (可行的替代方案)",
        "synonyms": ["feasible", "workable", "practical"],
        "antonyms": ["unviable", "impractical"],
        "writingUpgrade": "viable (替代 able to work)",
        "register": "formal",
    },
    "vulnerable": {
        "collocation": "be vulnerable to attack/disease (易受攻击/疾病侵害)",
        "synonyms": ["susceptible", "exposed", "fragile"],
        "antonyms": ["immune", "invulnerable", "resilient"],
        "writingUpgrade": "vulnerable (替代 easily hurt)",
        "register": "formal",
    },
}

# High-precision curated confusable groups (all members verified inside wordbank before linking)
CONFUSABLE_GROUPS: list[list[str]] = [
    ["adapt", "adept", "adopt", "adjust"],
    ["abroad", "aboard"],
    ["affect", "effect"],
    ["adverse", "averse"],
    ["acquire", "require", "enquire", "inquire"],
    ["restrict", "restrain", "constrict", "constrain"],
    ["adhere", "cohere", "inherent"],
    ["deduct", "induct", "conduct"],
    ["employer", "employee"],
    ["interviewer", "interviewee"],
    ["trainer", "trainee"],
    ["examiner", "examinee"],
    ["complement", "compliment"],
    ["discrete", "discreet"],
    ["elicit", "illicit"],
    ["eminent", "imminent", "prominent"],
    ["precede", "proceed"],
    ["stationary", "stationery"],
    ["principal", "principle"],
    ["allude", "elude", "delude"],
    ["allusion", "illusion"],
    ["appraise", "apprise"],
    ["assent", "ascent", "descent", "dissent"],
    ["censor", "censure", "sensor"],
    ["council", "counsel"],
    ["desert", "dessert"],
    ["expand", "expend"],
    ["ingenious", "ingenuous"],
    ["literal", "literary", "literate"],
    ["negligent", "negligible"],
    ["persecute", "prosecute"],
    ["prescribe", "proscribe"],
    ["respectable", "respectful", "respective"],
    ["sensible", "sensitive"],
    ["altogether", "all together"],
    ["canvas", "canvass"],
    ["coarse", "course"],
    ["decent", "descent", "dissent"],
    ["device", "devise"],
    ["dual", "duel"],
    ["ensure", "insure", "assure"],
    ["formally", "formerly"],
    ["moral", "morale"],
    ["perspective", "prospective"],
    ["phase", "faze"],
    ["pray", "prey"],
    ["rain", "reign", "rein"],
    ["wander", "wonder"],
    ["contemptible", "contemptuous"],
    ["economical", "economic"],
    ["historical", "historic"],
    ["industrial", "industrious"],
    ["imaginary", "imaginative"],
    ["favorable", "favorite"],
    ["comprehensive", "comprehensible"],
    ["comparable", "comparative"],
    ["continuous", "continual"],
    ["exhaustive", "exhausting"],
    ["intensive", "extensive"],
    ["considerable", "considerate"],
    ["credible", "credulous", "incredible"],
    ["aggravate", "exacerbate", "alleviate", "mitigate"],
    ["use", "utilize", "employ", "apply"],
    ["reduce", "diminish", "curtail", "decrease"],
    ["finish", "accomplish", "fulfill", "attain"],
    ["solve", "address", "tackle", "resolve"],
    ["hamper", "impede", "hinder", "obstruct"],
]

# Detect corrupted / merged / truncated OCR meanings in existing CET-6 entries
_OCR_CORRUPT_MEANING_RE = re.compile(
    r"(肀|詛|诅|卜正式|山于|闩定|近\s*U\s*也|彬甲虫|刁彳|杰，丿|乁使|二业化|曝竹|兵昔|专门研宄|记木|认认出|繇远|"
    r"[|\\~`^_<>{}\[\]@#$*]|"
    r"[a-z]{3,}\s*\/[^\/]*\/|"
    r"[a-z]{3,}\s+[a-z]{3,}\/|"
    r"^[a-z]{2,}[:']|"
    r"sju:|povm|nopelarz|"
    r"adj\.\s*[a-z]{4,}|"
    r"n\.\s*[a-z]{4,}\s*/|"
    r"\[(?:英|美|物|林|化学|缩|同)\s*\]|"
    r"·\s*·|"
    r"[\u4e00-\u9fa5](?:n|v|vt|vi|adj|adv)\.[（(；;，,]|"
    r"\bconj\.\s*[，,]|"
    r"•respond|文个单词|踹哥死|动词后|想象成|温度不就是|扌巴|咼处|示\s*々|己决犯|随军记者|"
    r"[\u4e00-\u9fa5]\s+[\u4e00-\u9fa5])"
)
_TRAILING_POS_SEMI_RE = re.compile(r"\s*(?:n|v|vt|vi|adj|adv|a|ad|prep|conj|pron|num|art|int)\.\s*[；;]\s*")
_SINGLE_POS_LEAD_RE = re.compile(r"^\s*(?:([a-zA-Z]{1,4}\.(?:\s*[&/]\s*[a-zA-Z]{1,4}\.)*))\s*")

_DERIV_SUFFIXES = (
    "tion", "ation", "ition", "sion", "ment", "ness", "ity", "ty", "ance", "ence",
    "able", "ible", "ous", "ious", "eous", "ful", "less", "al", "ial", "ic", "ical",
    "ive", "ative", "ize", "ise", "ify", "ate", "ly", "er", "or", "ist", "ism",
)

# Compact fields written only when non-empty/truthy (hydrated identically on load)
DEFAULT_ENTRY_VALUES: dict[str, Any] = {
    "phonetic": "",
    "phoneticUk": "",
    "phoneticUs": "",
    "pos": "",
    "meaning": "",
    "part": "CET-6 六级核心词库",
    "group": cr.UNGROUPED_LABEL,
    "analysis_type": "待补",
    "analysis": "",
    "mnemonic_type": "待补",
    "mnemonicAlt": "",
    "examLevel": "cet6",
    "freq": 0,
    "isUnexpected": False,
    "isBasic": False,
    "root": "",
    "stressSyllables": "",
    "derivatives": [],
    "confusables": [],
    "paraphraseGroup": "",
    "writingUpgrade": "",
    "register": "",
    "examRefs": [],
    "synonyms": [],
    "antonyms": [],
    "collocation": "",
    "sentenceEn": "",
    "sentenceCn": "",
    "sourceTag": "layerB",
    "cetFreq": 0,
    "cefr": "",
    "isCet6Core": False,
    "isAcademic": False,
    "isAdvanced": False,
    "inRefTxt": False,
    "variants": [],
    "coreMeaning": "",
}


def load_unexpected_set() -> set[str]:
    if not INDEX_HTML.exists():
        return set()
    txt = INDEX_HTML.read_text(encoding="utf-8")
    m = re.search(r"const UNEXPECTED_WORDS_SET = new Set\(\[([\s\S]*?)\]\);", txt)
    if not m:
        return set()
    return {w.lower() for w in re.findall(r"'([^']+)'|\"([^\"]+)\"", m.group(1)) for w in w if w}


def normalize_ipa(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    # Replace Cyrillic schwa and common ECDICT ASCII/compat quirks
    s = s.replace("\u04d9", "ə").replace("\u0261", "ɡ").replace("'", "ˈ").replace("‚", "ˌ")
    # Convert trailing dot syllable separator & ASCII colon length mark to proper IPA ː
    s = s.replace("`", "ˈ").replace("：", "ː").replace(":", "ː")
    s = re.sub(r"\s+", " ", s).strip()
    if s.startswith("/") and s.endswith("/"):
        return s
    s = s.strip("/")
    return f"/{s}/" if s else ""


def parse_ecdict_translation(raw_tr: str) -> tuple[str, str]:
    """Return (primary_pos, clean_meaning) from an ECDICT 'translation' string."""
    if not raw_tr:
        return "", ""
    # Literal backslash-n in CSV
    lines = [ln.strip() for ln in raw_tr.replace("\\n", "\n").splitlines() if ln.strip()]
    # Filter out secondary domain tags like "[计] ..." unless nothing else exists
    primary_lines = [ln for ln in lines if not re.match(r"^\[[^\]]+\]", ln)]
    use_lines = primary_lines if primary_lines else lines

    pos_list: list[str] = []
    meaning_parts: list[str] = []
    for ln in use_lines[:3]:
        # Strip inline domain bracket prefixes like "[计]"
        cleaned = re.sub(r"\[[^\]]+\]\s*", "", ln).strip()
        if not cleaned:
            continue
        m_pos = _SINGLE_POS_LEAD_RE.match(cleaned)
        if m_pos:
            p = m_pos.group(1).strip().replace(" ", "")
            # Normalize ECDICT "a." -> "adj.", "ad." -> "adv."
            p = re.sub(r"\ba\.", "adj.", p)
            p = re.sub(r"\bad\.", "adv.", p)
            if p and p not in pos_list:
                pos_list.append(p)
            body = cleaned[m_pos.end():].strip()
        else:
            body = cleaned
        # Clean commas & trim overly verbose gloss lists to top 4 senses
        body = body.replace(",", "，").replace(";", "；")
        pieces = [x.strip() for x in re.split(r"[，；]", body) if x.strip()]
        if pieces:
            sense_str = "，".join(pieces[:4])
            if sense_str not in meaning_parts:
                meaning_parts.append(sense_str)

    primary_pos = "/".join(pos_list[:2]) if pos_list else ""
    meaning = "；".join(meaning_parts[:2]) if meaning_parts else ""
    return primary_pos, meaning


def clean_existing_meaning(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    s = _TRAILING_POS_SEMI_RE.sub("；", s)
    s = re.sub(r"；{2,}", "；", s).strip("；; ,，")
    s = re.sub(r"\s{2,}", " ", s)
    return s


def is_meaning_defective(m: str) -> bool:
    s = (m or "").strip()
    if len(s) <= 1:
        return True
    if _OCR_CORRUPT_MEANING_RE.search(s):
        return True
    if re.search(r"(?:adj|adv|n|v|vt|vi)\.\s*$", s):
        return True
    return False


def estimate_stress_outline(word: str) -> str:
    w = (word or "").strip().lower()
    if len(w) <= 4:
        return w
    chunks = re.findall(r"[^aeiouy]*[aeiouy]+(?:[^aeiouy](?![aeiouy]))?", w)
    if len(chunks) <= 1:
        return w
    idx = 1 if len(chunks) >= 3 else 0
    return "·".join(c.upper() if i == idx else c for i, c in enumerate(chunks))


def extract_freq_rank(row: dict[str, str] | None) -> int:
    if not row:
        return 0
    for key in ("frq", "bnc"):
        val = (row.get(key) or "").strip()
        if val.isdigit():
            n = int(val)
            if n > 0:
                return n
    return 0


def load_ecdict(path: pathlib.Path) -> tuple[dict[str, dict[str, str]], set[str]]:
    if not path.exists():
        raise FileNotFoundError(f"ECDICT snapshot not found: {path}")
    ecdict: dict[str, dict[str, str]] = {}
    cet6_tagged: set[str] = set()
    with open(path, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            w = (row.get("word") or "").strip()
            wl = w.lower()
            if not wl:
                continue
            if wl not in ecdict:
                ecdict[wl] = row
            tags = set((row.get("tag") or "").split())
            if "cet6" in tags and re.fullmatch(r"[a-z]+(?:-[a-z]+)?", w):
                # Require valid Chinese translation to avoid junk
                if (row.get("translation") or "").strip():
                    cet6_tagged.add(wl)
    return ecdict, cet6_tagged


def load_cet4_words() -> tuple[str, list[dict[str, Any]]]:
    raw = WORDS_JS.read_text(encoding="utf-8")
    compact_marker = '(typeof window !== "undefined" ? window : global).WORDS_DATA_COMPACT = '
    c_idx = raw.find(compact_marker)
    if c_idx >= 0:
        payload, _ = json.JSONDecoder().raw_decode(raw, c_idx + len(compact_marker))
        defaults = payload.get("defaults") or {}
        parts = payload.get("parts") or []
        groups = payload.get("groups") or []
        roots = payload.get("roots") or []
        data: list[dict[str, Any]] = []
        for src in payload["words"]:
            obj = {k: (list(v) if isinstance(v, list) else v) for k, v in defaults.items()}
            obj.update(src)
            if isinstance(obj.get("part"), int):
                obj["part"] = parts[obj["part"]]
            if isinstance(obj.get("group"), int):
                obj["group"] = groups[obj["group"]]
            if isinstance(obj.get("root"), int):
                obj["root"] = roots[obj["root"]]
            data.append(obj)
        return raw[:c_idx] + WORDS_MARKER, data
    idx = raw.find(WORDS_MARKER)
    if idx < 0:
        raise RuntimeError(f"Marker not found in {WORDS_JS}")
    prefix = raw[: idx + len(WORDS_MARKER)]
    body = raw[idx + len(WORDS_MARKER) :].strip().rstrip(";")
    data = json.loads(body)
    return prefix, data


def load_cet6_packs() -> tuple[str, dict[str, dict[str, Any]], dict[str, Any]]:
    raw = CET6_JS.read_text(encoding="utf-8")
    # Preserve CET6_RULES_DATA block cleanly
    m_rules = re.search(r"window\.CET6_RULES_DATA\s*=\s*(\{)", raw)
    rules_data: dict[str, Any] = {}
    if m_rules:
        rules_data, _ = json.JSONDecoder().raw_decode(raw, m_rules.start(1))

    # Support BOTH compact format and legacy full-object format
    m_compact = re.search(r"window\.CET6_DATA_COMPACT\s*=\s*(\{)", raw)
    if m_compact:
        compact, _ = json.JSONDecoder().raw_decode(raw, m_compact.start(1))
        words_pool = compact["words"]
        packs: dict[str, dict[str, Any]] = {}
        for pid, pmeta in compact["packs"].items():
            expanded = []
            for idx in pmeta["ids"]:
                merged = dict(DEFAULT_ENTRY_VALUES)
                merged.update(words_pool[idx])
                # Deep-copy mutable defaults
                for k in ("derivatives", "confusables", "examRefs", "synonyms", "antonyms"):
                    merged[k] = list(merged.get(k) or [])
                expanded.append(merged)
            packs[pid] = {
                "id": pmeta["id"],
                "name": pmeta["name"],
                "track": pmeta.get("track", "cet6"),
                "isTotal": bool(pmeta.get("isTotal", False)),
                "words": expanded,
            }
        return "", packs, rules_data

    m_packs = re.search(r"window\.CET6_VOCABULARY_PACKS\s*=\s*(\{)", raw)
    if not m_packs:
        raise RuntimeError(f"Could not find CET6 pack data in {CET6_JS}")
    packs, _ = json.JSONDecoder().raw_decode(raw, m_packs.start(1))
    return "", packs, rules_data


def _extract_root_from_cet4_group(group: str) -> str:
    g = (group or "").strip()
    if not g:
        return ""
    if "场景专题" in g or "未归族" in g:
        return ""
    inner = g.strip("【】").strip()
    inner = re.sub(r"^\d+(?:\.\d+)?\.?\s*", "", inner)
    inner = re.sub(r"^前缀群：\s*", "", inner)
    return inner.strip()


def _normalize_mnemonic_type(entry: dict[str, Any]) -> str:
    if entry.get("analysis"):
        a_type = str(entry.get("analysis_type", "")).strip()
        return a_type if a_type in VALID_ANALYSIS_TYPES else "构词"
    if entry.get("mnemonicAlt"):
        return "谐音"
    return "待补"


def _merge_entry_into(target: dict[str, Any], src: dict[str, Any]) -> None:
    for field in ("phonetic", "phoneticUk", "phoneticUs", "collocation", "sentenceEn", "sentenceCn"):
        if not target.get(field) and src.get(field):
            target[field] = src[field]
    if (not target.get("meaning") or is_meaning_defective(target.get("meaning", ""))) and src.get("meaning") and not is_meaning_defective(src.get("meaning", "")):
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
    if src.get("freq", 0) > 0 and not target.get("freq"):
        target["freq"] = src["freq"]
    for lf in ("derivatives", "confusables", "synonyms", "antonyms", "examRefs"):
        if src.get(lf) and not target.get(lf):
            target[lf] = list(src[lf])


def _sparsify_word(entry: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"word": entry["word"]}
    for k, default in DEFAULT_ENTRY_VALUES.items():
        val = entry.get(k)
        if k == "word":
            continue
        if val is None or val == default:
            continue
        if isinstance(val, list) and len(val) == 0:
            continue
        out[k] = val
    return out


def _build_js_compact(rules_data: dict[str, Any], new_packs: dict[str, dict[str, Any]]) -> str:
    """Emit compact deduplicated CET6_DATA_COMPACT + pure-JS unpacker populating CET6_VOCABULARY_PACKS."""
    all_words = new_packs["cet6_all"]["words"]
    word_to_id = {str(w["word"]).lower(): i for i, w in enumerate(all_words)}
    sparse_words = [_sparsify_word(w) for w in all_words]

    compact_packs: dict[str, dict[str, Any]] = {}
    for pid, pdata in new_packs.items():
        ids = [word_to_id[str(w["word"]).lower()] for w in pdata["words"] if str(w["word"]).lower() in word_to_id]
        compact_packs[pid] = {
            "id": pid,
            "name": pdata["name"],
            "track": pdata["track"],
            "isTotal": bool(pdata.get("isTotal", False)),
            "ids": ids,
        }

    compact_payload = {
        "schema": 2,
        "defaults": DEFAULT_ENTRY_VALUES,
        "words": sparse_words,
        "packs": compact_packs,
    }

    rules_json = json.dumps(rules_data, ensure_ascii=False, separators=(",", ":"))
    compact_json = json.dumps(compact_payload, ensure_ascii=False, separators=(",", ":"))

    header = (
        "// CET-6 六级融合词库 (紧凑去重版 v2 - 由 scripts/enrich_wordbanks.py 自动构建)\n"
        "// 词条数据来源：本地精编 PDF + ECDICT (MIT License) 交叉校验补全\n"
        'if (typeof window === "undefined") { var window = global; }\n'
        f"window.CET6_RULES_DATA = {rules_json};\n"
        f"window.CET6_DATA_COMPACT = {compact_json};\n"
        "(function(w){\n"
        "  var c = w.CET6_DATA_COMPACT;\n"
        "  if (!c || !c.words || !c.packs) return;\n"
        "  var d = c.defaults || {};\n"
        "  var full = new Array(c.words.length);\n"
        "  for (var i = 0; i < c.words.length; i++) {\n"
        "    var src = c.words[i];\n"
        "    full[i] = {\n"
        "      word: src.word,\n"
        "      phonetic: src.phonetic || d.phonetic,\n"
        "      phoneticUk: src.phoneticUk || d.phoneticUk,\n"
        "      phoneticUs: src.phoneticUs || d.phoneticUs,\n"
        "      pos: src.pos || d.pos,\n"
        "      meaning: src.meaning || d.meaning,\n"
        "      part: src.part || d.part,\n"
        "      group: src.group || d.group,\n"
        "      analysis_type: src.analysis_type || d.analysis_type,\n"
        "      analysis: src.analysis || d.analysis,\n"
        "      mnemonic_type: src.mnemonic_type || d.mnemonic_type,\n"
        "      mnemonicAlt: src.mnemonicAlt || d.mnemonicAlt,\n"
        "      examLevel: src.examLevel || d.examLevel,\n"
        "      freq: src.freq || 0,\n"
        "      isUnexpected: Boolean(src.isUnexpected),\n"
        "      isBasic: Boolean(src.isBasic),\n"
        "      root: src.root || d.root,\n"
        "      stressSyllables: src.stressSyllables || d.stressSyllables,\n"
        "      derivatives: src.derivatives || [],\n"
        "      confusables: src.confusables || [],\n"
        "      paraphraseGroup: src.paraphraseGroup || d.paraphraseGroup,\n"
        "      writingUpgrade: src.writingUpgrade || d.writingUpgrade,\n"
        "      register: src.register || d.register,\n"
        "      examRefs: src.examRefs || [],\n"
        "      synonyms: src.synonyms || [],\n"
        "      antonyms: src.antonyms || [],\n"
        "      collocation: src.collocation || d.collocation,\n"
        "      sentenceEn: src.sentenceEn || d.sentenceEn,\n"
        "      sentenceCn: src.sentenceCn || d.sentenceCn,\n"
        "      sourceTag: src.sourceTag || d.sourceTag,\n"
        "      cetFreq: src.cetFreq || 0,\n"
        "      cefr: src.cefr || '',\n"
        "      isCet6Core: Boolean(src.isCet6Core),\n"
        "      isAcademic: Boolean(src.isAcademic),\n"
        "      isAdvanced: Boolean(src.isAdvanced),\n"
        "      inRefTxt: Boolean(src.inRefTxt),\n"
        "      variants: src.variants || [],\n"
        "      coreMeaning: src.coreMeaning || d.coreMeaning\n"
        "    };\n"
        "  }\n"
        "  var packs = {};\n"
        "  for (var pid in c.packs) {\n"
        "    var p = c.packs[pid];\n"
        "    var list = new Array(p.ids.length);\n"
        "    for (var j = 0; j < p.ids.length; j++) list[j] = full[p.ids[j]];\n"
        "    packs[pid] = { id: p.id, name: p.name, track: p.track, isTotal: p.isTotal, words: list };\n"
        "  }\n"
        "  w.CET6_VOCABULARY_PACKS = packs;\n"
        "})(window);\n"
    )
    return header


def _build_cet4_js_compact(prefix: str, cet4_words: list[dict[str, Any]]) -> str:
    """Emit compact deduplicated WORDS_DATA_COMPACT preserving exact v4.50 schema + new metadata."""
    marker_idx = prefix.find(WORDS_MARKER)
    header_prefix = prefix[:marker_idx] if marker_idx >= 0 else prefix

    part_counts: dict[str, int] = {}
    group_counts: dict[str, int] = {}
    root_counts: dict[str, int] = {}
    for w in cet4_words:
        p = str(w.get("part") or "")
        g = str(w.get("group") or "")
        r = str(w.get("root") or "")
        part_counts[p] = part_counts.get(p, 0) + 1
        group_counts[g] = group_counts.get(g, 0) + 1
        if r:
            root_counts[r] = root_counts.get(r, 0) + 1

    parts = [k for k, _ in sorted(part_counts.items(), key=lambda kv: (-kv[1], kv[0]))]
    groups = [k for k, _ in sorted(group_counts.items(), key=lambda kv: (-kv[1], kv[0]))]
    roots = [k for k, _ in sorted(root_counts.items(), key=lambda kv: (-kv[1], kv[0]))]
    part_id = {v: i for i, v in enumerate(parts)}
    group_id = {v: i for i, v in enumerate(groups)}
    root_id = {v: i for i, v in enumerate(roots)}

    defaults = {
        "pos": "n.",
        "part": 0,
        "group": 0,
        "analysis_type": "构词",
        "antonyms": [],
        "synonyms": [],
        "examLevel": "cet4+cet6",
    }

    sparse_words: list[dict[str, Any]] = []
    for w in cet4_words:
        s: dict[str, Any] = {
            "word": w["word"],
            "phonetic": w.get("phonetic", ""),
        }
        if w.get("pos", "n.") != defaults["pos"]:
            s["pos"] = w.get("pos", "")
        s["meaning"] = w.get("meaning", "")
        pi = part_id[str(w.get("part") or "")]
        if pi != 0:
            s["part"] = pi
        gi = group_id[str(w.get("group") or "")]
        if gi != 0:
            s["group"] = gi
        if w.get("analysis_type", "构词") != defaults["analysis_type"]:
            s["analysis_type"] = w.get("analysis_type", "构词")
        s["analysis"] = w.get("analysis", "")
        if w.get("antonyms"):
            s["antonyms"] = w["antonyms"]
        if w.get("synonyms"):
            s["synonyms"] = w["synonyms"]
        s["collocation"] = w.get("collocation", "")
        r = str(w.get("root") or "")
        if r:
            s["root"] = root_id[r]
        if w.get("isUnexpected"):
            s["isUnexpected"] = True
        if w.get("examLevel", "cet4+cet6") != defaults["examLevel"]:
            s["examLevel"] = w["examLevel"]
        if w.get("freq"):
            s["freq"] = w["freq"]
        if w.get("isBasic"):
            s["isBasic"] = True
        if w.get("derivatives"):
            s["derivatives"] = w["derivatives"]
        if w.get("confusables"):
            s["confusables"] = w["confusables"]
        if w.get("cetFreq"):
            s["cetFreq"] = w["cetFreq"]
        if w.get("cefr"):
            s["cefr"] = w["cefr"]
        if w.get("isCet6Core"):
            s["isCet6Core"] = True
        if w.get("isAcademic"):
            s["isAcademic"] = True
        if w.get("isAdvanced"):
            s["isAdvanced"] = True
        if w.get("inRefTxt"):
            s["inRefTxt"] = True
        if w.get("coreMeaning"):
            s["coreMeaning"] = w["coreMeaning"]
        sparse_words.append(s)

    payload = {
        "schema": 1,
        "defaults": defaults,
        "parts": parts,
        "groups": groups,
        "roots": roots,
        "words": sparse_words,
    }
    words_lines = ",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in sparse_words)
    head_meta = json.dumps(
        {"schema": 1, "defaults": defaults, "parts": parts, "groups": groups, "roots": roots},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    compact_js = head_meta[:-1] + ',"words":[\n' + words_lines + "\n]}"
    unpacker = (
        '(function(root){\n'
        '  var c=root.WORDS_DATA_COMPACT,d=c.defaults,ps=c.parts,gs=c.groups,rs=c.roots,ws=c.words,out=new Array(ws.length);\n'
        '  for(var i=0;i<ws.length;i++){\n'
        '    var s=ws[i];\n'
        '    var o={\n'
        '      word:s.word,\n'
        '      phonetic:s.phonetic,\n'
        '      pos:s.pos!==undefined?s.pos:d.pos,\n'
        '      meaning:s.meaning,\n'
        '      part:ps[s.part!==undefined?s.part:d.part],\n'
        '      group:gs[s.group!==undefined?s.group:d.group],\n'
        '      analysis_type:s.analysis_type!==undefined?s.analysis_type:d.analysis_type,\n'
        '      analysis:s.analysis,\n'
        '      antonyms:s.antonyms!==undefined?s.antonyms:[],\n'
        '      synonyms:s.synonyms!==undefined?s.synonyms:[],\n'
        '      collocation:s.collocation\n'
        '    };\n'
        '    if(s.root!==undefined)o.root=rs[s.root];\n'
        '    if(s.isUnexpected!==undefined)o.isUnexpected=s.isUnexpected;\n'
        '    o.examLevel=s.examLevel!==undefined?s.examLevel:d.examLevel;\n'
        '    if(s.freq!==undefined)o.freq=s.freq;\n'
        '    if(s.isBasic!==undefined)o.isBasic=s.isBasic;\n'
        '    if(s.derivatives!==undefined)o.derivatives=s.derivatives;\n'
        '    if(s.confusables!==undefined)o.confusables=s.confusables;\n'
        '    if(s.cetFreq!==undefined)o.cetFreq=s.cetFreq;\n'
        '    if(s.cefr!==undefined)o.cefr=s.cefr;\n'
        '    if(s.isCet6Core!==undefined)o.isCet6Core=s.isCet6Core;\n'
        '    if(s.isAcademic!==undefined)o.isAcademic=s.isAcademic;\n'
        '    if(s.isAdvanced!==undefined)o.isAdvanced=s.isAdvanced;\n'
        '    if(s.inRefTxt!==undefined)o.inRefTxt=s.inRefTxt;\n'
        '    if(s.coreMeaning!==undefined)o.coreMeaning=s.coreMeaning;\n'
        '    out[i]=o;\n'
        '  }\n'
        '  root.WORDS_DATA=out;\n'
        '})(typeof window!=="undefined"?window:global);\n'
    )
    return header_prefix + '(typeof window !== "undefined" ? window : global).WORDS_DATA_COMPACT = ' + compact_js + ';\n' + unpacker


def _merge_unique_str_list(existing: list[Any], additions: list[str], self_word: str, limit: int) -> list[Any]:
    """Append bare lowercase additions to existing list (preserving curated dict/string items), deduped & capped."""
    out = list(existing or [])
    if len(out) >= limit:
        return out
    seen: set[str] = {self_word.lower()}
    for item in out:
        if isinstance(item, dict):
            for sub in item.get("items") or []:
                w = str(sub.get("word") if isinstance(sub, dict) else sub).strip().lower()
                if w:
                    seen.add(w)
            w0 = str(item.get("word") or "").strip().lower()
            if w0:
                seen.add(w0)
        else:
            # Handle annotated derivative entries like "accommodation n. 住宿"
            tok = str(item).strip().split()[0].lower() if str(item).strip() else ""
            if tok:
                seen.add(tok)
    for add in additions:
        w = str(add or "").strip().lower()
        if not w or w in seen:
            continue
        seen.add(w)
        out.append(w)
        if len(out) >= limit:
            break
    return out


def _clean_rel_words(raw_list: list[Any], self_word: str, limit: int) -> list[str]:
    out: list[str] = []
    seen: set[str] = {self_word.lower()}
    for item in raw_list or []:
        w = str(item or "").strip().lower()
        if not w or w in seen or not re.fullmatch(r"[a-z]+(?:-[a-z]+)?", w):
            continue
        seen.add(w)
        out.append(w)
        if len(out) >= limit:
            break
    return out


def _pct(lst: list[dict[str, Any]], fn) -> str:
    n = len(lst)
    c = sum(1 for x in lst if fn(x))
    return f"{c}/{n} ({100.0 * c / n:.1f}%)" if n else "0/0"


def _compute_track_metrics(lst: list[dict[str, Any]]) -> dict[str, str]:
    return {
        "count": str(len(lst)),
        "phonetic": _pct(lst, lambda x: bool(x.get("phonetic"))),
        "pos": _pct(lst, lambda x: bool(x.get("pos"))),
        "meaning": _pct(lst, lambda x: bool(x.get("meaning"))),
        "group_non_ungrouped": _pct(lst, lambda x: x.get("group") and x.get("group") != cr.UNGROUPED_LABEL),
        "root": _pct(lst, lambda x: bool(x.get("root"))),
        "analysis": _pct(lst, lambda x: bool(x.get("analysis"))),
        "synonyms": _pct(lst, lambda x: bool(x.get("synonyms"))),
        "antonyms": _pct(lst, lambda x: bool(x.get("antonyms"))),
        "collocation": _pct(lst, lambda x: bool(x.get("collocation"))),
        "confusables": _pct(lst, lambda x: bool(x.get("confusables"))),
        "derivatives": _pct(lst, lambda x: bool(x.get("derivatives"))),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ecdict", type=pathlib.Path, default=DEFAULT_ECDICT)
    parser.add_argument("--wordnet", type=pathlib.Path, default=DEFAULT_WORDNET_REL)
    parser.add_argument("--colloc-conf", type=pathlib.Path, default=DEFAULT_COLLOC_CONF)
    args = parser.parse_args()

    t0 = time.perf_counter()
    print(f"[enrich] Loading ECDICT from {args.ecdict} ...")
    ecdict, ecdict_cet6 = load_ecdict(args.ecdict)
    unexpected_set = load_unexpected_set()

    wn_relations: dict[str, dict[str, Any]] = {}
    if args.wordnet.exists():
        wn_data = json.loads(args.wordnet.read_text(encoding="utf-8"))
        wn_relations = wn_data.get("relations", {})
    cc_collocations: dict[str, str] = {}
    cc_confusables: dict[str, list[str]] = {}
    if args.colloc_conf.exists():
        cc_data = json.loads(args.colloc_conf.read_text(encoding="utf-8"))
        cc_collocations = cc_data.get("collocations", {})
        cc_confusables = cc_data.get("confusables", {})

    print(
        f"[enrich] ECDICT={len(ecdict)} ({len(ecdict_cet6)} cet6) | "
        f"WordNet={len(wn_relations)} | Colloc={len(cc_collocations)} | Conf={len(cc_confusables)} | "
        f"unexpected={len(unexpected_set)}"
    )

    c4_prefix, cet4_words = load_cet4_words()
    _, cet6_packs, rules_data = load_cet6_packs()
    cet4_map = {str(w["word"]).strip().lower(): w for w in cet4_words if w.get("word")}

    orig_all = cet6_packs["cet6_all"]["words"]
    orig_delta_eff = [w for w in cet6_packs.get("cet6_delta", {}).get("words", []) if not w.get("isBasic")]
    orig_all_eff = [w for w in orig_all if not w.get("isBasic")]
    before_delta_eff = _compute_track_metrics(orig_delta_eff)
    before_all_eff = _compute_track_metrics(orig_all_eff)

    orig_xwd_order = [str(w["word"]).strip().lower() for w in cet6_packs.get("cet6_xwd_roots", {}).get("words", [])]
    orig_file_bytes = CET6_JS.stat().st_size

    # Deduplicate existing CET-6 words
    by_word: dict[str, dict[str, Any]] = {}
    for w in orig_all:
        hw = str(w.get("word", "")).strip().lower()
        if not hw:
            continue
        if hw in by_word:
            _merge_entry_into(by_word[hw], w)
        else:
            entry = dict(DEFAULT_ENTRY_VALUES)
            entry.update(w)
            by_word[hw] = entry

    # Drop garbage fragments & fix OCR typo headwords
    dropped = 0
    for g in cr.DROP_GARBAGE_WORDS:
        if g.lower() in by_word:
            del by_word[g.lower()]
            dropped += 1

    typos_fixed = 0
    for typo, target in cr.KNOWN_OCR_TYPO_FIXES.items():
        tl, tgt = typo.lower(), target.lower()
        if tl not in by_word:
            continue
        src = by_word.pop(tl)
        typos_fixed += 1
        if tgt in by_word:
            _merge_entry_into(by_word[tgt], src)
        else:
            src["word"] = tgt
            by_word[tgt] = src

    # Preserve v4.50 (c1eae8b) cleanup of duplicate UK/US variants, archaic spellings & noise from ECDICT
    _V450_CLEANED_NOISE = {
        "accessary", "ampere", "anode", "attent", "catalog", "centre", "cheque",
        "cigaret", "datum", "despatch", "dialog", "endeavour", "equipe", "esthetic",
        "fahrenheit", "faultless", "ferrous", "fibre", "fulfil", "gaol", "gramophone",
        "grants", "grey", "harbour", "hurrah", "hypotheses", "kilowatt", "lamentation",
        "lorry", "manoeuvre", "metallurgy", "miser", "motorway", "northwards", "nought",
        "odour", "offence", "ohm", "onwards", "outskirt", "outwards", "paralyse",
        "plutocrat", "protend", "radium", "reflexion", "sceptical", "seminate",
        "sitting-room", "solvable", "strangler", "telex", "touchable", "tyre",
        "upwards", "vigor", "vitamine", "xerox",
    }
    for _nw_drop in _V450_CLEANED_NOISE:
        by_word.pop(_nw_drop, None)

    # Fuse missing ECDICT cet6-tagged words
    added_from_ecdict = 0
    for hw in sorted(ecdict_cet6):
        if hw in by_word or hw in cr.DROP_GARBAGE_WORDS or hw in _V450_CLEANED_NOISE:
            continue
        row = ecdict[hw]
        pos_ec, mean_ec = parse_ecdict_translation(row.get("translation", ""))
        if not mean_ec:
            continue
        ipa = normalize_ipa(row.get("phonetic", ""))
        entry = dict(DEFAULT_ENTRY_VALUES)
        entry.update({
            "word": hw,
            "phonetic": ipa,
            "pos": pos_ec,
            "meaning": mean_ec,
            "part": "CET-6 六级核心词库",
            "stressSyllables": estimate_stress_outline(hw),
            "freq": extract_freq_rank(row),
            "sourceTag": "ecdict_cet6",
            "examLevel": "cet4+cet6" if hw in cet4_map else "cet6",
            "isUnexpected": hw in unexpected_set,
        })
        by_word[hw] = entry
        added_from_ecdict += 1

    # Restore 3 genuine CET-6 headwords swallowed into neighboring OCR lines (afloat/ape/enclosure)
    _RESTORED_HEADWORDS: dict[str, dict[str, Any]] = {
        "aftermath": {
            "phonetic": "/ˈɑːftəmɑːθ/",
            "pos": "n.",
            "meaning": "（战争、风暴、事故等的）后果，余波",
            "group": "【未归族：待扩展】",
            "root": "",
            "analysis_type": "复合",
            "analysis": "合成词：after（在…之后） + math（古英语 mǣþ，原义：割草；第二次割下的青草） -> 灾变或事件过后留下的后果，余波。",
            "stressSyllables": "AF·ter·math",
            "collocation": "in the aftermath of 在…之后/在…的余波中",
            "synonyms": ["consequence", "outcome", "result"],
            "antonyms": ["cause", "prelude"],
            "sourceTag": "cet6_pdf_ocr_restored",
        },
        "appall": {
            "phonetic": "/əˈpɔːl/",
            "pos": "vt.",
            "meaning": "使惊骇，使恐惧，使大为震惊（亦作 appal）",
            "group": "【未归族：待扩展】",
            "root": "",
            "analysis_type": "词源",
            "analysis": "源自古法语 apalir（a- 加强 + palir 变苍白，同源 pale 苍白） -> 吓得面色惨白 -> 使惊骇，使大为震惊。",
            "stressSyllables": "ap·PALL",
            "collocation": "be appalled by 对…感到震惊",
            "synonyms": ["horrify", "shock", "dismay"],
            "antonyms": ["reassure", "comfort"],
            "sourceTag": "cet6_pdf_ocr_restored",
        },
        "encyclopedia": {
            "phonetic": "/ɪnˌsaɪkləˈpiːdiə/",
            "pos": "n.",
            "meaning": "百科全书（英亦作 encyclopaedia）",
            "group": "【cycl / circ 圆/环/周期】",
            "root": "cycl",
            "analysis_type": "构词",
            "analysis": "en-（在内） + cycl（圆环/周全） + -pedia（教育/学问，希腊语 paideia） -> 周全的通识教育体系 -> 百科全书。",
            "stressSyllables": "en·cy·clo·PE·di·a",
            "collocation": "an online encyclopedia 在线百科全书",
            "synonyms": ["compendium", "reference"],
            "antonyms": [],
            "sourceTag": "cet6_pdf_ocr_restored",
        },
    }
    _restored_cnt = 0
    for _hw, _spec in _RESTORED_HEADWORDS.items():
        if _hw in by_word:
            continue
        _e = dict(DEFAULT_ENTRY_VALUES)
        _e.update(_spec)
        _e["word"] = _hw
        _e["part"] = "CET-6 六级核心词库"
        _e["examLevel"] = "cet4+cet6" if _hw in cet4_map else "cet6"
        _e["isUnexpected"] = _hw in unexpected_set
        _e["mnemonic_type"] = _normalize_mnemonic_type(_e)
        by_word[_hw] = _e
        _restored_cnt += 1
    if _restored_cnt:
        print(f"[ocr-restore] restored swallowed CET-6 headwords: {_restored_cnt} -> {sorted(_RESTORED_HEADWORDS)}")

    # Build clean known_words map for morpho_analyzer
    known_words: dict[str, dict[str, Any]] = {}
    for hw, e in by_word.items():
        row = ecdict.get(hw)
        if row and row.get("translation"):
            p_ec, m_ec = parse_ecdict_translation(row["translation"])
            if m_ec:
                known_words[hw] = {"meaning": m_ec, "pos": p_ec}
    for hw, c4 in cet4_map.items():
        if c4.get("meaning"):
            known_words[hw] = {"meaning": c4["meaning"], "pos": c4.get("pos", "")}

    # Counters
    meanings_fixed = 0
    phonetics_filled = 0
    pos_filled = 0
    c4_synced = 0
    morpho_filled = 0
    curated_delta_filled = 0

    for hw, entry in by_word.items():
        c4 = cet4_map.get(hw)
        row = ecdict.get(hw)
        ec_pos, ec_mean = parse_ecdict_translation(row.get("translation", "")) if row else ("", "")
        ec_ipa = normalize_ipa(row.get("phonetic", "")) if row else ""

        entry["examLevel"] = "cet4+cet6" if c4 else "cet6"
        if hw in unexpected_set:
            entry["isUnexpected"] = True
        entry["isBasic"] = bwf.is_basic_word(hw, bool(entry.get("isUnexpected")))
        if not entry.get("freq") and row:
            entry["freq"] = extract_freq_rank(row)

        # Clean/fix meaning & pos
        raw_m = str(entry.get("meaning") or "").strip()
        cleaned_m = clean_existing_meaning(raw_m)
        if c4 and c4.get("meaning") and (is_meaning_defective(cleaned_m) or not cleaned_m):
            entry["meaning"] = str(c4["meaning"]).strip()
            meanings_fixed += 1
        elif is_meaning_defective(cleaned_m) or not cleaned_m:
            if ec_mean:
                entry["meaning"] = ec_mean
                meanings_fixed += 1
            else:
                entry["meaning"] = cleaned_m
        elif cleaned_m != raw_m:
            entry["meaning"] = cleaned_m
            meanings_fixed += 1

        # Fix pos (fill missing or clearly wrong OCR pos like 'tenant: v.')
        cur_pos = str(entry.get("pos") or "").strip()
        if c4 and c4.get("pos") and (not cur_pos or is_meaning_defective(raw_m)):
            entry["pos"] = str(c4["pos"]).strip()
            pos_filled += 1
        elif (not cur_pos or is_meaning_defective(raw_m)) and ec_pos:
            entry["pos"] = ec_pos
            pos_filled += 1
        elif not cur_pos and hw in VERIFIED_EXTRA_POS:
            entry["pos"] = VERIFIED_EXTRA_POS[hw]
            pos_filled += 1

        # Also normalize any pre-existing ASCII colon length mark in phonetic
        if entry.get("phonetic") and ":" in str(entry["phonetic"]):
            entry["phonetic"] = str(entry["phonetic"]).replace(":", "ː")

        # Fill phonetic
        if not entry.get("phonetic"):
            if c4 and c4.get("phonetic"):
                entry["phonetic"] = str(c4["phonetic"]).strip()
                phonetics_filled += 1
            elif ec_ipa:
                entry["phonetic"] = ec_ipa
                phonetics_filled += 1
            elif hw in VERIFIED_EXTRA_IPA:
                entry["phonetic"] = VERIFIED_EXTRA_IPA[hw]
                phonetics_filled += 1

        # Ensure stress outline
        if not entry.get("stressSyllables"):
            entry["stressSyllables"] = estimate_stress_outline(hw)

        # Propagate rich CET-4 fields to ALL overlapping words
        if c4:
            synced_any = False
            if c4.get("collocation") and not entry.get("collocation"):
                entry["collocation"] = c4["collocation"]
                synced_any = True
            if c4.get("synonyms") and not entry.get("synonyms"):
                entry["synonyms"] = list(c4["synonyms"])
                synced_any = True
            if c4.get("antonyms") and not entry.get("antonyms"):
                entry["antonyms"] = list(c4["antonyms"])
                synced_any = True
            if c4.get("analysis") and (not entry.get("analysis") or ma.BOILERPLATE_PHRASE in str(entry.get("analysis", ""))):
                entry["analysis"] = str(c4["analysis"]).strip()
                a_t = str(c4.get("analysis_type") or "构词").strip()
                entry["analysis_type"] = a_t if a_t in VALID_ANALYSIS_TYPES else "构词"
                synced_any = True
            if synced_any:
                c4_synced += 1

        # Apply curated CET-6 delta enrichments (real collocations/synonyms/antonyms/examples)
        if hw in CURATED_CET6_DELTA_EXTRA:
            ex = CURATED_CET6_DELTA_EXTRA[hw]
            if ex.get("collocation") and not entry.get("collocation"):
                entry["collocation"] = ex["collocation"]
            if ex.get("synonyms") and not entry.get("synonyms"):
                entry["synonyms"] = list(ex["synonyms"])
            if ex.get("antonyms") and not entry.get("antonyms"):
                entry["antonyms"] = list(ex["antonyms"])
            if ex.get("sentenceEn") and not entry.get("sentenceEn"):
                entry["sentenceEn"] = ex["sentenceEn"]
                entry["sentenceCn"] = ex.get("sentenceCn", "")
            if ex.get("writingUpgrade") and not entry.get("writingUpgrade"):
                entry["writingUpgrade"] = ex["writingUpgrade"]
            if ex.get("register") and not entry.get("register"):
                entry["register"] = ex["register"]
            curated_delta_filled += 1

        # Resolve canonical root & group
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
        # Preserve curated '+' breakdown only if word wasn't explicitly overridden out of ungrouped/bad group
        if orig_root and "+" in orig_root and hw not in {"abandon", "fascinate", "abbreviate", "abbreviation", "acquaint", "adept", "curtail", "enquire"}:
            entry["root"] = orig_root
        else:
            entry["root"] = clean_root

        # Polysemy authoritative fixes
        if hw in cr.POLYSEMY_ANALYSIS_FIXES:
            pfix = cr.POLYSEMY_ANALYSIS_FIXES[hw]
            entry["analysis"] = pfix["analysis"]
            entry["analysis_type"] = pfix["analysis_type"]
            entry["root"] = pfix["root"]
            entry["group"] = pfix["group"]
        elif hw in POLYSEMY_EXTRA_ANALYSIS and not str(entry.get("analysis") or "").strip():
            ana, atype = POLYSEMY_EXTRA_ANALYSIS[hw]
            entry["analysis"] = ana
            entry["analysis_type"] = atype

        # Conservative morpho_analyzer for missing analyses
        if not str(entry.get("analysis") or "").strip():
            res = ma.analyze_word(
                hw,
                str(entry.get("meaning") or ""),
                str(entry.get("pos") or ""),
                known_words,
                root_hint=str(entry.get("root") or ""),
            )
            if res and res.get("analysis"):
                entry["analysis"] = res["analysis"]
                entry["analysis_type"] = res["analysis_type"]
                morpho_filled += 1
            else:
                entry["analysis"] = ""
                entry["analysis_type"] = "待补"
        elif str(entry.get("analysis_type") or "") not in VALID_ANALYSIS_TYPES:
            entry["analysis_type"] = "构词"

        entry["mnemonic_type"] = _normalize_mnemonic_type(entry)

    # Phase 3a: WordNet derivation base inheritance (analysis + canonical group/root)
    # Run in deterministic multi-pass until fixed point so chained derivations (e.g. A -> B -> C)
    # converge cleanly on the very first run (100% idempotent!).
    wn_base_analysis_filled = 0
    wn_base_group_inherited = 0
    sample_pool_group_analysis: list[dict[str, str]] = []
    for _pass in range(3):
        pass_changed = 0
        for hw in sorted(by_word.keys()):
            entry = by_word[hw]
            wn_e = wn_relations.get(hw)
            if not wn_e:
                continue
            base_cands = wn_e.get("base_candidates") or []
            if not base_cands:
                continue
            # Prefer in-bank bases with a clean meaning / canonical group
            ordered_cands = sorted(base_cands, key=lambda c: (0 if c.get("in_bank") else 1, str(c.get("word", ""))))
            for cand in ordered_cands:
                bw = str(cand.get("word") or "").strip().lower()
                if not bw or bw == hw:
                    continue
                b_entry = by_word.get(bw) or cet4_map.get(bw)
                b_meaning = (b_entry or {}).get("meaning") or (known_words.get(bw) or {}).get("meaning", "")
                b_pos = (b_entry or {}).get("pos") or cand.get("pos", "")

                # 1) Inherit canonical group/root if current word is UNGROUPED_LABEL
                if entry.get("group") == cr.UNGROUPED_LABEL and b_entry:
                    inh_grp, inh_root = cr.inherit_group_from_base(
                        hw,
                        bw,
                        str(b_entry.get("group") or ""),
                        str(b_entry.get("root") or ""),
                    )
                    if inh_grp:
                        entry["group"] = inh_grp
                        entry["root"] = inh_root
                        wn_base_group_inherited += 1
                        pass_changed += 1

                # 2) Derive Mode-1 analysis from WordNet base if still empty
                if not str(entry.get("analysis") or "").strip() and b_meaning:
                    res = ma.analyze_from_wordnet_base(
                        hw,
                        str(entry.get("meaning") or ""),
                        str(entry.get("pos") or ""),
                        bw,
                        str(b_meaning),
                        str(b_pos),
                    )
                    if res and res.get("analysis"):
                        entry["analysis"] = res["analysis"]
                        entry["analysis_type"] = res["analysis_type"]
                        entry["mnemonic_type"] = _normalize_mnemonic_type(entry)
                        wn_base_analysis_filled += 1
                        pass_changed += 1
                        sample_pool_group_analysis.append({
                            "word": hw,
                            "base_word": bw,
                            "group": entry["group"],
                            "root": entry["root"],
                            "analysis_type": entry["analysis_type"],
                            "analysis": entry["analysis"],
                        })
                        break
        if pass_changed == 0:
            break

    # Phase 3b: Merge WordNet synonyms, antonyms, derivatives + collocations + confusables
    wn_syn_filled = 0
    wn_ant_filled = 0
    wn_deriv_filled = 0
    cc_colloc_filled = 0
    cc_conf_filled = 0
    sample_pool_deriv: list[dict[str, Any]] = []
    sample_pool_conf: list[dict[str, Any]] = []
    sample_pool_colloc: list[dict[str, Any]] = []

    for hw, entry in by_word.items():
        wn_e = wn_relations.get(hw) or {}
        if not entry.get("synonyms") and wn_e.get("synonyms"):
            syns = _clean_rel_words(wn_e["synonyms"], hw, 5)
            if syns:
                entry["synonyms"] = syns
                wn_syn_filled += 1
        if not entry.get("antonyms") and wn_e.get("antonyms"):
            ants = _clean_rel_words(wn_e["antonyms"], hw, 4)
            if ants:
                entry["antonyms"] = ants
                wn_ant_filled += 1
        if wn_e.get("derivatives"):
            derivs = _clean_rel_words(wn_e["derivatives"], hw, 5)
            if derivs:
                before_d = list(entry.get("derivatives") or [])
                merged_d = _merge_unique_str_list(before_d, derivs, hw, 5)
                if merged_d != before_d:
                    entry["derivatives"] = merged_d
                    wn_deriv_filled += 1
                    if entry.get("examLevel") == "cet6" and not entry.get("isBasic"):
                        sample_pool_deriv.append({"word": hw, "derivatives": merged_d})

        if not entry.get("collocation") and hw in cc_collocations:
            col = str(cc_collocations[hw] or "").strip()
            if col:
                entry["collocation"] = col
                cc_colloc_filled += 1
                if entry.get("examLevel") == "cet6" and not entry.get("isBasic"):
                    sample_pool_colloc.append({"word": hw, "collocation": col})

        if hw in cc_confusables:
            confs = _clean_rel_words(cc_confusables[hw], hw, 4)
            if confs:
                before_c = list(entry.get("confusables") or [])
                merged_c = _merge_unique_str_list(before_c, confs, hw, 4)
                if merged_c != before_c:
                    entry["confusables"] = merged_c
                    cc_conf_filled += 1
                    if entry.get("examLevel") == "cet6" and not entry.get("isBasic"):
                        sample_pool_conf.append({"word": hw, "confusables": merged_c})

        # Fix legacy corrupted collocations
        if hw in LEGACY_COLLOCATION_FIXES:
            entry["collocation"] = LEGACY_COLLOCATION_FIXES[hw]

        # Clean any legacy OCR typo in pre-existing analysis tail
        if "同盟结詛姻" in str(entry.get("analysis") or ""):
            entry["analysis"] = str(entry["analysis"]).replace("同盟结詛姻", "联盟")
        if "！}纳推理" in str(entry.get("analysis") or ""):
            entry["analysis"] = str(entry["analysis"]).replace("！}纳推理", "归纳推理")
        if "谴贝" in str(entry.get("analysis") or ""):
            entry["analysis"] = str(entry["analysis"]).replace("谴贝", "谴责")
        if hw == "deplore" and "谴贝" in str(entry.get("meaning") or ""):
            entry["meaning"] = str(entry["meaning"]).replace("谴贝", "谴责")

    # Phase 4: Complete remaining 待补 words with rigorous origin/etymology hierarchy
    #   (1) Assigned verified root/group -> 构词
    #   (2) ECDICT exchange inflection -> 派生
    #   (3) Explicit hyphen compound -> 复合
    #   (4) Wiktionary (droher/etymology-db) real origin chain -> 词源 / 拟声 / 复合
    wikt_origins: dict[str, dict[str, Any]] = {}
    if DEFAULT_WIKT_ETYM.exists():
        wikt_origins = (json.loads(DEFAULT_WIKT_ETYM.read_text(encoding="utf-8"))).get("origins") or {}
    phase4_counts = Counter()
    phase4_samples: dict[str, list[dict[str, str]]] = {
        "assigned_root": [],
        "inflection": [],
        "hyphen_compound": [],
        "wiktionary_etym": [],
    }
    for hw in sorted(by_word.keys()):
        entry = by_word[hw]
        cur_a = str(entry.get("analysis") or "").strip()
        is_wikt_refresh = (
            hw in wikt_origins
            and cur_a.startswith(("构词演变：", "合成词：由 ", "混合词：由 ", "截短词：由 ", "逆构词：由 ", "源自", "借自"))
            and entry.get("examLevel") == "cet6"
        )
        if cur_a and entry.get("analysis_type") != "待补" and not is_wikt_refresh:
            continue
        res = None
        bucket = ""
        if is_wikt_refresh:
            wo = wikt_origins[hw]
            if wo.get("analysis"):
                res = {"analysis": str(wo["analysis"]), "analysis_type": str(wo.get("analysis_type") or "词源")}
                bucket = "wiktionary_etym"
        # (1) Already has verified canonical root & non-ungrouped group
        if not res and entry.get("root") and entry.get("group") and "未归族" not in str(entry.get("group")):
            res = ma.analyze_from_assigned_root(
                hw,
                str(entry.get("meaning") or ""),
                str(entry.get("pos") or ""),
                str(entry.get("group") or ""),
                str(entry.get("root") or ""),
            )
            bucket = "assigned_root"
        # (2) Clear inflectional lemma via ECDICT exchange
        if not res:
            row = ecdict.get(hw)
            ex = (row.get("exchange") or "") if row else ""
            m_lem = re.search(r"(?:^|/)0:([a-z]+)(?:/|$)", ex)
            if m_lem and m_lem.group(1) != hw:
                bw = m_lem.group(1)
                b_entry = by_word.get(bw) or cet4_map.get(bw)
                b_mean = (b_entry or {}).get("meaning") or (known_words.get(bw) or {}).get("meaning", "")
                if not b_mean and bw in ecdict:
                    _, b_mean = parse_ecdict_translation(ecdict[bw].get("translation", ""))
                b_ex = (ecdict.get(bw) or {}).get("exchange", "")
                res = ma.analyze_inflection(hw, str(entry.get("meaning") or ""), bw, str(b_mean), b_ex)
                bucket = "inflection"
        # (3) Explicit hyphenated compound
        if not res and "-" in hw:
            parts_gloss = {}
            for part in hw.split("-"):
                pe = by_word.get(part) or cet4_map.get(part)
                pm = (pe or {}).get("meaning") or (known_words.get(part) or {}).get("meaning", "")
                if not pm and part in ecdict:
                    _, pm = parse_ecdict_translation(ecdict[part].get("translation", ""))
                if pm:
                    parts_gloss[part] = str(pm)
            res = ma.analyze_hyphen_compound(hw, str(entry.get("meaning") or ""), parts_gloss)
            bucket = "hyphen_compound"
        # (4) Real Wiktionary etymology origin chain
        if not res and hw in wikt_origins:
            wo = wikt_origins[hw]
            if wo.get("analysis"):
                res = {"analysis": str(wo["analysis"]), "analysis_type": str(wo.get("analysis_type") or "词源")}
                bucket = "wiktionary_etym"

        if res and res.get("analysis"):
            a_text = (
                str(res["analysis"])
                .replace("谴贝", "谴责")
                .replace("同盟结詛姻", "联盟")
                .replace("！}纳推理", "归纳推理")
                .replace("低音低音口阝", "低音部")
                .replace("装跹设备", "装置设备")
                .replace("手工艺口口", "手工艺品")
                .replace("唇當", "唇膏")
                .replace("破旧家俱", "破旧家具")
                .replace("石油化学产口口", "石油化学产品")
                .replace("后备人员 n。", "后备人员。")
            )
            entry["analysis"] = a_text
            entry["analysis_type"] = res["analysis_type"] if res["analysis_type"] in VALID_ANALYSIS_TYPES else "词源"
            entry["mnemonic_type"] = _normalize_mnemonic_type(entry)
            phase4_counts[bucket] += 1
            if entry.get("examLevel") == "cet6" and not entry.get("isBasic") and len(phase4_samples[bucket]) < 30:
                phase4_samples[bucket].append({
                    "word": hw,
                    "group": str(entry.get("group") or ""),
                    "root": str(entry.get("root") or ""),
                    "analysis_type": entry["analysis_type"],
                    "analysis": entry["analysis"],
                })
    if phase4_counts:
        print(f"[phase4] Etymology/origin filled: {dict(phase4_counts)}")
        ETYM_AUDIT_JSON.write_text(
            json.dumps({"counts": dict(phase4_counts), "samples": phase4_samples}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # Link verified confusable groups across existing words
    conf_linked = 0
    for grp in CONFUSABLE_GROUPS:
        present = [w for w in grp if w in by_word]
        if len(present) < 2:
            continue
        for w in present:
            others = [x for x in present if x != w]
            existing = list(by_word[w].get("confusables") or [])
            merged = existing + [x for x in others if x not in existing]
            if merged != existing:
                by_word[w]["confusables"] = merged[:6]
                conf_linked += 1

    # Link verified in-bank derivatives (same stem + valid suffix, both words in cet6_all)
    all_keys = set(by_word.keys())
    deriv_map: dict[str, set[str]] = defaultdict(set)
    for hw in all_keys:
        if len(hw) < 5 or "-" in hw:
            continue
        for suf in _DERIV_SUFFIXES:
            if hw.endswith(suf) and len(hw) - len(suf) >= 4:
                stem = hw[: -len(suf)]
                candidates = [stem, stem + "e"]
                if stem.endswith("i"):
                    candidates.append(stem[:-1] + "y")
                if len(stem) >= 4 and stem[-1] == stem[-2]:
                    candidates.append(stem[:-1])
                for cand in candidates:
                    if cand in all_keys and cand != hw:
                        deriv_map[cand].add(hw)
                        deriv_map[hw].add(cand)
                        break
                break
    deriv_linked = 0
    for hw, rels in deriv_map.items():
        if hw not in by_word:
            continue
        existing = list(by_word[hw].get("derivatives") or [])
        additions = sorted(r for r in rels if r not in existing)
        if additions:
            by_word[hw]["derivatives"] = (existing + additions)[:5]
            deriv_linked += 1

    # Rebuild XWD order
    new_xwd_order: list[str] = []
    seen_xwd: set[str] = set()
    for hw in orig_xwd_order:
        if hw in cr.DROP_GARBAGE_WORDS:
            continue
        mapped = cr.KNOWN_OCR_TYPO_FIXES.get(hw, hw).lower()
        if mapped in by_word and mapped not in seen_xwd:
            seen_xwd.add(mapped)
            new_xwd_order.append(mapped)

    # Final surgical OCR typo fixes in CET-6 meanings & analyses
    _MEANING_OCR_REPLACEMENTS = {
        "低音低音口阝": "低音部",
        "装跹设备": "装置设备",
        "手工艺口口": "手工艺品",
        "唇當": "唇膏",
        "破旧家俱": "破旧家具",
        "石油化学产口口": "石油化学产品",
        "口阝落的": "部落的",
        "部落成员龐": "部落成员",
        "奖口口": "奖品",
        "商口口的": "商品的",
        "身价的。砌": "身价的",
        "公开谴贝": "公开谴责",
        "。砌（": "；（",
        "。砌": "",
        "z1d3/ ": "",
        "d3/ ": "",
        "厂 v № ） / ": "",
        "咼": "高",
        "。血": "",
        " s u m m": "",
    }
    for _entry in by_word.values():
        _m = str(_entry.get("meaning") or "")
        for _bad, _good in _MEANING_OCR_REPLACEMENTS.items():
            if _bad in _m:
                _m = _m.replace(_bad, _good)
        _m = re.sub(r"龐$", "", _m).replace("龐", "；")
        _entry["meaning"] = _m.strip(" ；")
        _a = str(_entry.get("analysis") or "")
        for _bad, _good in _MEANING_OCR_REPLACEMENTS.items():
            if _bad in _a:
                _a = _a.replace(_bad, _good)
        _a = re.sub(r"龐(?=。|$)", "", _a).replace("龐", "；")
        _entry["analysis"] = _a

    # Apply etymology.csv cross-check audit fixes (OCR/merge fixes, 32 cognates, 47 honest Germanic origins)
    _crosscheck_path = WORKSPACE / "scripts" / "crosscheck_fixes_data.json"
    if _crosscheck_path.exists():
        _cx = json.loads(_crosscheck_path.read_text(encoding="utf-8"))
        _cx_counts = Counter()
        for _hw, _mfix in (_cx.get("meaning_fixes") or {}).items():
            if _hw in by_word:
                by_word[_hw]["meaning"] = _mfix
                _cx_counts["meaning_fixes"] += 1
        for _hw, _afix in (_cx.get("analysis_fixes") or {}).items():
            if _hw in by_word:
                by_word[_hw]["analysis"] = _afix
                if _hw in {"empty", "small", "wheel", "string", "contrive", "desperate", "intricate", "scold", "tyre"}:
                    by_word[_hw]["analysis_type"] = "词源"
                elif _hw in {"lawyer", "ruler", "simply"}:
                    by_word[_hw]["analysis_type"] = "派生"
                by_word[_hw]["mnemonic_type"] = _normalize_mnemonic_type(by_word[_hw])
                _cx_counts["analysis_fixes"] += 1
        for _hw, _cog in (_cx.get("curated_cognate_groups") or {}).items():
            if _hw in by_word:
                by_word[_hw]["group"] = _cog["group"]
                by_word[_hw]["root"] = _cog["root"]
                by_word[_hw]["analysis"] = _cog["analysis"]
                by_word[_hw]["analysis_type"] = _cog["analysis_type"]
                by_word[_hw]["mnemonic_type"] = _normalize_mnemonic_type(by_word[_hw])
                _cx_counts["cognate_groups"] += 1
        for _hw, _gfix in (_cx.get("germanic_honest_origin_fixes") or {}).items():
            if _hw in by_word:
                by_word[_hw]["analysis"] = _gfix["analysis"]
                by_word[_hw]["analysis_type"] = _gfix["analysis_type"]
                by_word[_hw]["mnemonic_type"] = _normalize_mnemonic_type(by_word[_hw])
                _cx_counts["germanic_honest"] += 1
        if _cx_counts:
            print(f"[crosscheck] Applied fixes: {dict(_cx_counts)}")

    # Deep de-boilerplate: strip 15 mechanical middle-clause fluff templates + apply 719 hollow/bare-root upgrades
    _MIDDLE_FLUFF_RE = re.compile(
        r"\s*->\s*(?:"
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
        r")\s*(?=->)"
    )

    def _strip_middle_fluff(txt: str) -> str:
        s = str(txt or "")
        # If the old CET-4 entry has a truncated 6-char paren right before `这一原始画面`, remove that broken paren cleanly
        if "这一原始画面逐步引申演变为现代通用语义" in s:
            m_tr = re.search(r"（([^）]{3,16})）\s*->\s*从“[^”]*”这一原始画面逐步引申演变为现代通用语义", s)
            if m_tr:
                p_txt = m_tr.group(1).strip()
                # Drop clearly truncated mid-sentence parens (len==6 or ending with dangling func word or duplicated chars)
                if (
                    len(p_txt) == 6
                    or re.search(r"[在将把向被用与之和为给让猛全]$|安放安放|一把用|露天用|扁平坚硬的$|结实麻线将$|险峻$|最高主权$|锋利倒钩的$|胃部向$|奴隶在$|柏拉图在$", p_txt)
                ):
                    s = s[: m_tr.start()] + s[m_tr.end(1) + 1 :]
        s = _MIDDLE_FLUFF_RE.sub("", s)
        s = re.sub(r"\s*->\s*->\s*", " -> ", s)
        s = re.sub(r"([^\s])\s*->\s*", r"\1 -> ", s)
        return s.strip()

    _deboil_path = WORKSPACE / "scripts" / "deboilerplate_patch.json"
    _deboil_applied = Counter()
    if _deboil_path.exists():
        _db = json.loads(_deboil_path.read_text(encoding="utf-8"))
        for _hw, _mfix in (_db.get("meaning_fixes") or {}).items():
            if _hw in by_word:
                by_word[_hw]["meaning"] = _mfix
                _deboil_applied["meaning_fixes"] += 1
        for _hw, _gr in (_db.get("group_root_fixes") or {}).items():
            if _hw in by_word:
                by_word[_hw]["group"] = _gr["group"]
                by_word[_hw]["root"] = _gr["root"]
                _deboil_applied["group_root_fixes"] += 1
        for _hw, _up in (_db.get("analysis_upgrades") or {}).items():
            if _hw in by_word:
                by_word[_hw]["analysis"] = _up["analysis"]
                by_word[_hw]["analysis_type"] = _up["analysis_type"]
                by_word[_hw]["mnemonic_type"] = _normalize_mnemonic_type(by_word[_hw])
                _deboil_applied["analysis_upgrades"] += 1
        for _hw, _col in (_db.get("collocation_backfill") or {}).items():
            if _hw in by_word and not str(by_word[_hw].get("collocation") or "").strip():
                by_word[_hw]["collocation"] = _col
                _deboil_applied["collocation_backfill"] += 1
        for _hw, _pfix in (_db.get("phonetic_fixes") or {}).items():
            if _hw in by_word and by_word[_hw].get("phonetic") != _pfix:
                by_word[_hw]["phonetic"] = _pfix
                _deboil_applied["phonetic_fixes"] += 1
    for _entry in by_word.values():
        _old_p = str(_entry.get("phonetic") or "")
        if "є" in _old_p:
            _entry["phonetic"] = _old_p.replace("є", "e")
            _deboil_applied["cet6_cyrillic_e_fixed"] += 1
    for _entry in by_word.values():
        _old_a = str(_entry.get("analysis") or "")
        _new_a = _strip_middle_fluff(_old_a)
        if _new_a != _old_a:
            _entry["analysis"] = _new_a
            _deboil_applied["cet6_fluff_stripped"] += 1
    print(f"[deboil] CET-6 applied: {dict(_deboil_applied)}")

    # Apply etymology polish & English gloss Chinese translation patch (idempotent)
    _etym_patch_path = WORKSPACE / "scripts" / "etym_polish_patch.json"
    _etym_patch: dict[str, Any] = {}
    _etym_applied = Counter()
    if _etym_patch_path.exists():
        _etym_patch = json.loads(_etym_patch_path.read_text(encoding="utf-8"))
        for _hw, _mfix in (_etym_patch.get("meaning_fixes") or {}).items():
            if _hw in by_word:
                by_word[_hw]["meaning"] = _mfix
                _etym_applied["meaning_fixes"] += 1
        _eg_map = _etym_patch.get("eng_gloss_zh") or {}
        if _eg_map:
            _EG_RE = re.compile(r"[（(]原义[:：]\s*([^）)]+)[）)]")
            def _eg_sub(m: re.Match[str]) -> str:
                key = m.group(1).strip()
                zh = _eg_map.get(key)
                if zh:
                    _etym_applied["eng_gloss_zh"] += 1
                    return f"（原义：{zh}）"
                return m.group(0)
            for _entry in by_word.values():
                _old_a = str(_entry.get("analysis") or "")
                if "原义" in _old_a:
                    _new_a = _EG_RE.sub(_eg_sub, _old_a)
                    if _new_a != _old_a:
                        _entry["analysis"] = _new_a
        for _hw, _up in (_etym_patch.get("analysis_upgrades") or {}).items():
            if _hw in by_word:
                by_word[_hw]["analysis"] = _up["analysis"]
                by_word[_hw]["analysis_type"] = _up["analysis_type"]
                by_word[_hw]["mnemonic_type"] = _normalize_mnemonic_type(by_word[_hw])
                _etym_applied["analysis_upgrades"] += 1
        print(f"[etym-polish] CET-6 applied: {dict(_etym_applied)}")

    # Clean inline POS-tag leaks inside CET-6 meanings (e.g. "；adj；" / "；adv；" / "；a；" / "；n；")
    _POS_LEAK_RE = re.compile(
        r"\s+(?:adj|adv|ad|vt|vi|prep|conj|pron|num|art|int|pl|aux|n|v|a)\s*[；;：:](?=\s*[\u4e00-\u9fff（(])"
    )
    _pos_leak_fixed = 0
    for _entry in by_word.values():
        _old_m = str(_entry.get("meaning") or "")
        _new_m = _POS_LEAK_RE.sub("；", _old_m)
        if _new_m != _old_m:
            _new_m = re.sub(r"；{2,}", "；", _new_m).strip("；; ")
            _entry["meaning"] = _new_m
            _pos_leak_fixed += 1
    if _pos_leak_fixed:
        print(f"[ocr-clean] CET-6 inline POS-tag leaks cleaned: {_pos_leak_fixed}")

    # Backfill empty synonyms/antonyms in CET-6 & CET-4 from OEWN2024 same+similar+antonym + curated CET-6
    _wn_extra_path = WORKSPACE / "scripts" / "wn_extra_synant.json"
    _wn_extra_rels: dict[str, dict[str, list[str]]] = {}
    if _wn_extra_path.exists():
        _wn_extra_rels = (json.loads(_wn_extra_path.read_text(encoding="utf-8"))).get("relations") or {}
    _c6_extra_syn = 0
    _c6_extra_ant = 0
    for _hw, _entry in by_word.items():
        _ex = _wn_extra_rels.get(_hw)
        if not _ex:
            continue
        if not _entry.get("synonyms") and _ex.get("synonyms"):
            _entry["synonyms"] = list(_ex["synonyms"])[:4]
            _c6_extra_syn += 1
        if not _entry.get("antonyms") and _ex.get("antonyms"):
            _entry["antonyms"] = list(_ex["antonyms"])[:2]
            _c6_extra_ant += 1
    if _c6_extra_syn or _c6_extra_ant:
        print(f"[wn-extra] CET-6 empty-only backfill: syn=+{_c6_extra_syn}, ant=+{_c6_extra_ant}")

    # Apply external references patch (cet_full_list.json + 4 六级-乱序.txt):
    # 1) Add 44 curated missing high-value CET-6 words (idempotent)
    # 2) Inject cetFreq / cefr / isCet6Core / isAcademic / isAdvanced / inRefTxt / variant metadata
    _ext_path = WORKSPACE / "scripts" / "external_refs_patch.json"
    _ext_stats = Counter()
    _ext_meta: dict[str, dict[str, Any]] = {}
    if _ext_path.exists():
        _ext = json.loads(_ext_path.read_text(encoding="utf-8"))
        _ext_meta = _ext.get("cet_meta") or {}
        for _nw in (_ext.get("new_cet6_words") or []):
            _hw = str(_nw.get("word") or "").strip().lower()
            if not _hw:
                continue
            if _hw not in by_word:
                _e = dict(DEFAULT_ENTRY_VALUES)
                _e.update(_nw)
                _e["word"] = _hw
                _e["mnemonic_type"] = _normalize_mnemonic_type(_e)
                by_word[_hw] = _e
                _ext_stats["cet6_words_added"] += 1
            elif by_word[_hw].get("sourceTag") == "cet_ref_merged":
                # Keep idempotent and refresh curated fields if needed
                for _kf in ("meaning", "pos", "group", "root", "analysis", "analysis_type", "collocation", "stressSyllables"):
                    if _nw.get(_kf):
                        by_word[_hw][_kf] = _nw[_kf]
                if _hw in {"deadline", "oxygen"}:
                    by_word[_hw]["synonyms"] = list(_nw.get("synonyms") or [])
                    by_word[_hw]["antonyms"] = list(_nw.get("antonyms") or [])
                by_word[_hw]["mnemonic_type"] = _normalize_mnemonic_type(by_word[_hw])
                _ext_stats["cet6_words_refreshed"] += 1
        for _hw, _entry in by_word.items():
            _em = _ext_meta.get(_hw)
            if not _em:
                continue
            if _em.get("cetFreq"):
                _entry["cetFreq"] = int(_em["cetFreq"])
            if _em.get("cefr"):
                _entry["cefr"] = str(_em["cefr"])
            if _em.get("isCet6Core"):
                _entry["isCet6Core"] = True
            if _em.get("isAcademic"):
                _entry["isAcademic"] = True
            if _em.get("isAdvanced"):
                _entry["isAdvanced"] = True
            if _em.get("inRefTxt"):
                _entry["inRefTxt"] = True
            _alt_of = _em.get("altOf")
            if _alt_of and _alt_of != _hw:
                _vs = list(_entry.get("variants") or [])
                if _alt_of not in _vs:
                    _vs.append(_alt_of)
                    _entry["variants"] = _vs
            _ext_stats["cet6_meta_tagged"] += 1
        print(f"[ext-refs] CET-6 applied: {dict(_ext_stats)}")

    # High-ROI collocations, 118 island words patch, surgical meaning fixes & coreMeaning overrides (idempotent)
    _hrc_path = WORKSPACE / "scripts" / "high_roi_colloc_patch.json"
    _hrc_data: dict[str, Any] = {}
    _hrc_stats = Counter()
    _COMPOUND_ANCHOR_WORDS = {"honeymoon", "blacksmith", "limestone", "pineapple", "shipbuilding", "windmill", "woodpecker"}
    if _hrc_path.exists():
        _hrc_data = json.loads(_hrc_path.read_text(encoding="utf-8"))
        for _hw, _col in sorted((_hrc_data.get("collocations") or {}).items()):
            if _hw in by_word and not str(by_word[_hw].get("collocation") or "").strip():
                by_word[_hw]["collocation"] = str(_col).strip()
                _hrc_stats["collocations"] += 1
        for _hw, _rel in sorted((_hrc_data.get("island_relations") or {}).items()):
            if _hw not in by_word:
                continue
            _e = by_word[_hw]
            for _fld, _cap in (("synonyms", 5), ("antonyms", 4), ("confusables", 4), ("derivatives", 5)):
                _vals = [str(x).strip() for x in (_rel.get(_fld) or []) if str(x).strip() and str(x).strip().lower() != _hw]
                if not _vals:
                    continue
                _cur = list(_e.get(_fld) or [])
                if _fld in ("synonyms", "antonyms") and _cur:
                    continue
                _merged = _merge_unique_str_list(_cur, _vals, _hw, _cap)
                if _merged != _cur:
                    _e[_fld] = _merged
                    _hrc_stats[f"rel_{_fld}"] += 1
        for _hw, _anc in sorted((_hrc_data.get("analysis_anchors") or {}).items()):
            if _hw in by_word:
                by_word[_hw]["analysis"] = str(_anc).strip()
                by_word[_hw]["analysis_type"] = "构词" if _hw in _COMPOUND_ANCHOR_WORDS else "词源"
                by_word[_hw]["mnemonic_type"] = _normalize_mnemonic_type(by_word[_hw])
                _hrc_stats["analysis_anchors"] += 1
        for _hw, _mfix in sorted((_hrc_data.get("meaning_fixes") or {}).items()):
            if _hw in by_word:
                by_word[_hw]["meaning"] = str(_mfix).strip()
                _hrc_stats["meaning_fixes"] += 1
        for _hw, _cm in sorted((_hrc_data.get("core_meanings") or {}).items()):
            if _hw in by_word:
                by_word[_hw]["coreMeaning"] = str(_cm).strip()
                _hrc_stats["core_meanings"] += 1
        print(f"[high-roi] CET-6 applied: {dict(_hrc_stats)}")

    # Curated empty-slot syn/ant patch + safe flat-list bidirectional symmetry pass (strictly deterministic)
    _sa_patch_path = WORKSPACE / "scripts" / "syn_ant_curated_patch.json"
    _sa_cur_syn = 0
    _sa_cur_ant = 0
    if _sa_patch_path.exists():
        _sa_patch = json.loads(_sa_patch_path.read_text(encoding="utf-8"))
        for _hw, _val in sorted(_sa_patch.items()):
            if _hw not in by_word:
                continue
            _e = by_word[_hw]
            if _hw in {"deadline", "oxygen"}:
                continue
            if not _e.get("synonyms") and _val.get("synonyms"):
                _e["synonyms"] = [x for x in _val["synonyms"] if x.lower() != _hw][:5]
                _sa_cur_syn += 1
            if not _e.get("antonyms") and _val.get("antonyms"):
                _e["antonyms"] = [x for x in _val["antonyms"] if x.lower() != _hw][:4]
                _sa_cur_ant += 1

    def _flat_str_list(arr: Any) -> bool:
        return isinstance(arr, list) and all(isinstance(x, str) for x in arr)

    def _extract_rel_words(arr: Any) -> list[str]:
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

    # Collect reverse edges strictly sorted for deterministic idempotency
    _rev_syn: dict[str, set[str]] = {}
    _rev_ant: dict[str, set[str]] = {}
    for _hw in sorted(by_word):
        _e = by_word[_hw]
        for _t in _extract_rel_words(_e.get("synonyms")):
            if _t in by_word and _t != _hw:
                _rev_syn.setdefault(_t, set()).add(_hw)
        for _t in _extract_rel_words(_e.get("antonyms")):
            if _t in by_word and _t != _hw:
                _rev_ant.setdefault(_t, set()).add(_hw)

    _sym_syn_added = 0
    _sym_ant_added = 0
    for _hw in sorted(by_word):
        _e = by_word[_hw]
        _cur_s = _e.get("synonyms") or []
        if _flat_str_list(_cur_s) and len(_cur_s) < 6 and _hw in _rev_syn:
            _existing_s = {x.strip().lower() for x in _cur_s} | {_hw}
            _new_s = list(_cur_s)
            for _src in sorted(_rev_syn[_hw]):
                if len(_new_s) >= 6:
                    break
                if _src in _existing_s:
                    continue
                _new_s.append(_src)
                _existing_s.add(_src)
                _sym_syn_added += 1
            if _new_s != _cur_s:
                _e["synonyms"] = _new_s
        _cur_a = _e.get("antonyms") or []
        if _flat_str_list(_cur_a) and len(_cur_a) < 5 and _hw in _rev_ant:
            _existing_a = {x.strip().lower() for x in _cur_a} | {_hw}
            _new_a = list(_cur_a)
            for _src in sorted(_rev_ant[_hw]):
                if len(_new_a) >= 5:
                    break
                if _src in _existing_a:
                    continue
                _new_a.append(_src)
                _existing_a.add(_src)
                _sym_ant_added += 1
            if _new_a != _cur_a:
                _e["antonyms"] = _new_a
    if _sa_cur_syn or _sa_cur_ant or _sym_syn_added or _sym_ant_added:
        print(f"[synant-sym] curated(syn=+{_sa_cur_syn}, ant=+{_sa_cur_ant}) | sym_added(syn=+{_sym_syn_added}, ant=+{_sym_ant_added})")

    # Curated CET-4/6 confusables patch + bidirectional symmetry closure (in-bank, deterministic)
    _conf_patch_path = WORKSPACE / "scripts" / "confusables_curated_patch.json"
    _conf_patch: dict[str, list[str]] = {}
    _c6_conf_cur = 0
    _c6_conf_sym = 0
    if _conf_patch_path.exists():
        _conf_patch = json.loads(_conf_patch_path.read_text(encoding="utf-8"))
        for _hw in sorted(_conf_patch):
            if _hw not in by_word:
                continue
            _e = by_word[_hw]
            _cur_c = [str(x).strip().lower() for x in (_e.get("confusables") or []) if str(x).strip()]
            _seen_c = set(_cur_c) | {_hw}
            _new_c = list(_cur_c)
            for _t in sorted(_conf_patch[_hw]):
                if len(_new_c) >= 6:
                    break
                _tl = _t.strip().lower()
                if _tl in by_word and _tl not in _seen_c:
                    _new_c.append(_tl)
                    _seen_c.add(_tl)
                    _c6_conf_cur += 1
            if _new_c != _cur_c:
                _e["confusables"] = _new_c
    _rev_conf6: dict[str, set[str]] = {}
    for _hw in sorted(by_word):
        for _t in (by_word[_hw].get("confusables") or []):
            _tl = str(_t).strip().lower()
            if _tl in by_word and _tl != _hw:
                _rev_conf6.setdefault(_tl, set()).add(_hw)
    for _hw in sorted(by_word):
        if _hw not in _rev_conf6:
            continue
        _e = by_word[_hw]
        _cur_c = [str(x).strip().lower() for x in (_e.get("confusables") or []) if str(x).strip()]
        if len(_cur_c) >= 6:
            continue
        _seen_c = set(_cur_c) | {_hw}
        _new_c = list(_cur_c)
        for _src in sorted(_rev_conf6[_hw]):
            if len(_new_c) >= 6:
                break
            if _src not in _seen_c:
                _new_c.append(_src)
                _seen_c.add(_src)
                _c6_conf_sym += 1
        if _new_c != _cur_c:
            _e["confusables"] = _new_c
    if _c6_conf_cur or _c6_conf_sym:
        print(f"[conf-sym] CET-6 curated=+{_c6_conf_cur}, sym_added=+{_c6_conf_sym}")

    # Ensure curated CET-6 words also populate synonyms/antonyms in standardized array form compatible with UI wings
    # (note: existing UI renderSideWings supports both string[] and [{sense, items}]!)
    cet6_all = sorted(by_word.values(), key=lambda x: str(x["word"]).lower())

    # Build primary learning pack cet6_exam_5300 (non-basic core words backed by external refs or LayerA/polysemy)
    # and attach non-core derivative satellite words onto their parent headword's derivatives list (capped at 8).
    def _is_cet6_exam_core(entry: dict[str, Any]) -> bool:
        if entry.get("isBasic"):
            return False
        hw_l = str(entry.get("word") or "").lower()
        return bool(
            entry.get("cetFreq", 0) > 0
            or entry.get("inRefTxt")
            or entry.get("isUnexpected")
            or entry.get("sourceTag") in {"layerA", "layerA+B", "cet_ref_merged"}
            or (hw_l in _ext_meta and (_ext_meta[hw_l].get("cetFreq") or _ext_meta[hw_l].get("inRefTxt")))
        )

    cet6_exam_5300 = [w for w in cet6_all if _is_cet6_exam_core(w)]
    core_hw_set = {str(w["word"]).lower() for w in cet6_exam_5300}

    _SAT_SUFFIX_RULES = [
        ("ation", "ate"), ("tion", "te"), ("tion", "t"), ("sion", "de"), ("sion", "d"),
        ("ment", ""), ("ness", ""), ("ity", ""), ("ity", "e"), ("ably", "able"), ("ibly", "ible"),
        ("ally", "al"), ("ally", ""), ("ily", "y"), ("ly", ""), ("ly", "e"), ("ful", ""), ("less", ""),
        ("able", ""), ("able", "e"), ("ible", ""), ("ible", "e"), ("ous", ""), ("ous", "e"),
        ("al", ""), ("al", "e"), ("ic", ""), ("ic", "y"), ("ist", ""), ("ism", ""),
        ("er", ""), ("er", "e"), ("or", ""), ("or", "e"), ("ize", ""), ("ize", "y"),
        ("ise", ""), ("ing", ""), ("ing", "e"), ("ed", ""), ("ed", "e"), ("es", ""), ("s", ""),
    ]

    def _deriv_headword(val: Any) -> str:
        s = str(val or "").strip()
        if not s:
            return ""
        return re.split(r"[\s(\[（]+", s, maxsplit=1)[0].strip().lower()

    sat_attached_deriv = 0
    sat_already_linked = 0
    existing_core_derivs: set[str] = set()
    for _cw in cet6_exam_5300:
        _dedup_d: list[Any] = []
        _seen_dh: set[str] = {str(_cw["word"]).lower()}
        for _d in (_cw.get("derivatives") or []):
            _dh = _deriv_headword(_d)
            if not _dh or _dh in _seen_dh:
                continue
            _seen_dh.add(_dh)
            _dedup_d.append(_d)
            existing_core_derivs.add(_dh)
        if _dedup_d != list(_cw.get("derivatives") or []):
            _cw["derivatives"] = _dedup_d

    for _rw in cet6_all:
        _rwl = str(_rw["word"]).lower()
        if _rwl in core_hw_set or _rw.get("isBasic"):
            continue
        if _rwl in existing_core_derivs:
            sat_already_linked += 1
            continue
        for _suf, _rep in _SAT_SUFFIX_RULES:
            if _rwl.endswith(_suf) and len(_rwl) - len(_suf) >= 3:
                _base = _rwl[: -len(_suf)] + _rep
                if _base in core_hw_set and _base != _rwl and _base in by_word:
                    _parent = by_word[_base]
                    _cur_d = list(_parent.get("derivatives") or [])
                    _cur_heads = {_deriv_headword(x) for x in _cur_d}
                    if _rwl not in _cur_heads and len(_cur_d) < 8:
                        _cur_d.append(_rwl)
                        _parent["derivatives"] = _cur_d
                        existing_core_derivs.add(_rwl)
                        sat_attached_deriv += 1
                    break
    print(f"[sat-mount] cet6_exam_5300={len(cet6_exam_5300)} | newly_attached_deriv={sat_attached_deriv}, already_linked_deriv={sat_already_linked}")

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
            "name": "CET-6 六级全量底库（含拓展/派生词）",
            "track": "cet6",
            "isTotal": True,
            "words": cet6_all,
        },
        "cet6_exam_5300": {
            "id": "cet6_exam_5300",
            "name": "CET-6 六级核心精简（默认主学·挂载派生）",
            "track": "cet6",
            "isTotal": False,
            "words": cet6_exam_5300,
        },
        "cet6_delta": {
            "id": "cet6_delta",
            "name": "CET-6 六级增量词（剔除四级重叠）",
            "track": "cet6",
            "isTotal": False,
            "words": cet6_delta,
        },
        "cet6_xwd_roots": {
            "id": "cet6_xwd_roots",
            "name": "CET-6 高频词根核心精编（新文道词根族）",
            "track": "cet6",
            "isTotal": False,
            "words": cet6_xwd_roots,
        },
        "cet6_core_dayan": {
            "id": "cet6_core_dayan",
            "name": "CET-6 高频精编核心词（含助记/真题）",
            "track": "cet6",
            "isTotal": False,
            "words": cet6_core_dayan,
        },
        "cet6_polysemy": {
            "id": "cet6_polysemy",
            "name": "CET-6 学术熟词生义专项",
            "track": "cet6",
            "isTotal": False,
            "words": cet6_polysemy,
        },
        "cet6_writing": {
            "id": "cet6_writing",
            "name": "CET-6 写作/翻译升阶正式词",
            "track": "cet6",
            "isTotal": False,
            "words": cet6_writing,
        },
    }

    # Update words_data.js additively (preserve ALL curated fields, exact 3,137 entries!)
    c4_enriched = 0
    c4_deriv_synced = 0
    c4_conf_synced = 0
    c4_fluff_stripped = 0
    for w in cet4_words:
        hw = str(w.get("word", "")).strip().lower()
        _c4_old_a = str(w.get("analysis") or "")
        _c4_new_a = _strip_middle_fluff(_c4_old_a)
        if _c4_new_a != _c4_old_a:
            w["analysis"] = _c4_new_a
            c4_fluff_stripped += 1
        root_val = _extract_root_from_cet4_group(str(w.get("group", "")))
        if root_val and not w.get("root"):
            w["root"] = root_val
            c4_enriched += 1
        if hw in unexpected_set:
            w["isUnexpected"] = True
        if bwf.is_basic_word(hw, bool(w.get("isUnexpected"))):
            w["isBasic"] = True
        elif "isBasic" in w:
            w["isBasic"] = False
        w["examLevel"] = "cet4+cet6" if hw in by_word else "cet4"
        if not w.get("freq") and hw in ecdict:
            fr = extract_freq_rank(ecdict[hw])
            if fr > 0:
                w["freq"] = fr

        if hw in LEGACY_COLLOCATION_FIXES:
            w["collocation"] = LEGACY_COLLOCATION_FIXES[hw]
        if _deboil_path.exists():
            _pfixes_c4 = (_db.get("phonetic_fixes") or {})
            if hw in _pfixes_c4 and hw in {"hoist", "nod"}:
                w["phonetic"] = _pfixes_c4[hw]
        _c4_aup = (_etym_patch.get("cet4_analysis_upgrades") or {}).get(hw)
        if _c4_aup:
            w["analysis"] = _c4_aup["analysis"]
            w["analysis_type"] = _c4_aup["analysis_type"]
            w["mnemonic_type"] = _normalize_mnemonic_type(w)

        # Selectively sync WordNet derivatives & verified confusables (never overwrite existing curated fields)
        wn_e = wn_relations.get(hw) or {}
        if wn_e.get("derivatives"):
            derivs = _clean_rel_words(wn_e["derivatives"], hw, 5)
            if derivs:
                before_d = list(w.get("derivatives") or [])
                merged_d = _merge_unique_str_list(before_d, derivs, hw, 5)
                if merged_d != before_d:
                    w["derivatives"] = merged_d
                    c4_deriv_synced += 1
        if hw in cc_confusables:
            confs = _clean_rel_words(cc_confusables[hw], hw, 4)
            if confs:
                before_c = list(w.get("confusables") or [])
                merged_c = _merge_unique_str_list(before_c, confs, hw, 4)
                if merged_c != before_c:
                    w["confusables"] = merged_c
                    c4_conf_synced += 1
        # Additively backfill empty synonyms/antonyms ONLY (never overwrite curated CET-4 fields!)
        if not w.get("synonyms"):
            _syn_cand = (_wn_extra_rels.get(hw) or {}).get("synonyms") or wn_e.get("synonyms") or []
            _syn_clean = _clean_rel_words(_syn_cand, hw, 4)
            if _syn_clean:
                w["synonyms"] = _syn_clean
        if not w.get("antonyms"):
            _ant_cand = (_wn_extra_rels.get(hw) or {}).get("antonyms") or wn_e.get("antonyms") or []
            _ant_clean = _clean_rel_words(_ant_cand, hw, 2)
            if _ant_clean:
                w["antonyms"] = _ant_clean

        # Inject external reference metadata into CET-4 (never overwrite w.freq BNC/COCA rank!)
        _em4 = _ext_meta.get(hw)
        if _em4:
            if _em4.get("cetFreq"):
                w["cetFreq"] = int(_em4["cetFreq"])
            if _em4.get("cefr"):
                w["cefr"] = str(_em4["cefr"])
            if _em4.get("isCet6Core"):
                w["isCet6Core"] = True
            if _em4.get("isAcademic"):
                w["isAcademic"] = True
            if _em4.get("isAdvanced"):
                w["isAdvanced"] = True
            if _em4.get("inRefTxt"):
                w["inRefTxt"] = True
        _hrc_cm4 = (_hrc_data.get("core_meanings") or {}).get(hw)
        if _hrc_cm4:
            w["coreMeaning"] = str(_hrc_cm4).strip()

    # CET-4 curated empty-slot syn/ant + confusables + bidirectional flat-list symmetry closure
    _c4_map = {str(w["word"]).strip().lower(): w for w in cet4_words}
    _c4_cur_syn = 0
    _c4_cur_ant = 0
    _c4_conf_cur = 0
    _c4_conf_sym = 0
    _c4_syn_sym = 0
    _c4_ant_sym = 0
    if _sa_patch_path.exists():
        _sa_p4 = json.loads(_sa_patch_path.read_text(encoding="utf-8"))
        for _hw, _val in sorted(_sa_p4.items()):
            if _hw not in _c4_map:
                continue
            _w4 = _c4_map[_hw]
            if not _w4.get("synonyms") and _val.get("synonyms"):
                _w4["synonyms"] = [x for x in _val["synonyms"] if x.lower() != _hw][:5]
                _c4_cur_syn += 1
            if not _w4.get("antonyms") and _val.get("antonyms"):
                _w4["antonyms"] = [x for x in _val["antonyms"] if x.lower() != _hw][:4]
                _c4_cur_ant += 1
    if _conf_patch:
        for _hw in sorted(_conf_patch):
            if _hw not in _c4_map:
                continue
            _w4 = _c4_map[_hw]
            _cur_c = [str(x).strip().lower() for x in (_w4.get("confusables") or []) if str(x).strip()]
            _seen_c = set(_cur_c) | {_hw}
            _new_c = list(_cur_c)
            for _t in sorted(_conf_patch[_hw]):
                if len(_new_c) >= 6:
                    break
                _tl = _t.strip().lower()
                if _tl in _c4_map and _tl not in _seen_c:
                    _new_c.append(_tl)
                    _seen_c.add(_tl)
                    _c4_conf_cur += 1
            if _new_c != _cur_c:
                _w4["confusables"] = _new_c
    _rev_c4_conf: dict[str, set[str]] = {}
    _rev_c4_syn: dict[str, set[str]] = {}
    _rev_c4_ant: dict[str, set[str]] = {}
    for _hw in sorted(_c4_map):
        _w4 = _c4_map[_hw]
        for _t in (_w4.get("confusables") or []):
            _tl = str(_t).strip().lower()
            if _tl in _c4_map and _tl != _hw:
                _rev_c4_conf.setdefault(_tl, set()).add(_hw)
        for _t in _extract_rel_words(_w4.get("synonyms")):
            if _t in _c4_map and _t != _hw:
                _rev_c4_syn.setdefault(_t, set()).add(_hw)
        for _t in _extract_rel_words(_w4.get("antonyms")):
            if _t in _c4_map and _t != _hw:
                _rev_c4_ant.setdefault(_t, set()).add(_hw)
    for _hw in sorted(_c4_map):
        _w4 = _c4_map[_hw]
        if _hw in _rev_c4_conf:
            _cur_c = [str(x).strip().lower() for x in (_w4.get("confusables") or []) if str(x).strip()]
            if len(_cur_c) < 6:
                _seen_c = set(_cur_c) | {_hw}
                _new_c = list(_cur_c)
                for _src in sorted(_rev_c4_conf[_hw]):
                    if len(_new_c) >= 6:
                        break
                    if _src not in _seen_c:
                        _new_c.append(_src)
                        _seen_c.add(_src)
                        _c4_conf_sym += 1
                if _new_c != _cur_c:
                    _w4["confusables"] = _new_c
        _cur_s = _w4.get("synonyms") or []
        if _flat_str_list(_cur_s) and len(_cur_s) < 6 and _hw in _rev_c4_syn:
            _seen_s = {x.strip().lower() for x in _cur_s} | {_hw}
            _new_s = list(_cur_s)
            for _src in sorted(_rev_c4_syn[_hw]):
                if len(_new_s) >= 6:
                    break
                if _src not in _seen_s:
                    _new_s.append(_src)
                    _seen_s.add(_src)
                    _c4_syn_sym += 1
            if _new_s != _cur_s:
                _w4["synonyms"] = _new_s
        _cur_a = _w4.get("antonyms") or []
        if _flat_str_list(_cur_a) and len(_cur_a) < 5 and _hw in _rev_c4_ant:
            _seen_a = {x.strip().lower() for x in _cur_a} | {_hw}
            _new_a = list(_cur_a)
            for _src in sorted(_rev_c4_ant[_hw]):
                if len(_new_a) >= 5:
                    break
                if _src not in _seen_a:
                    _new_a.append(_src)
                    _seen_a.add(_src)
                    _c4_ant_sym += 1
            if _new_a != _cur_a:
                _w4["antonyms"] = _new_a
    if any((_c4_cur_syn, _c4_cur_ant, _c4_conf_cur, _c4_conf_sym, _c4_syn_sym, _c4_ant_sym)):
        print(f"[rel-sym] CET-4 curated(syn=+{_c4_cur_syn}, ant=+{_c4_cur_ant}, conf=+{_c4_conf_cur}) | sym(syn=+{_c4_syn_sym}, ant=+{_c4_ant_sym}, conf=+{_c4_conf_sym})")

    # Write compact words_data.js
    WORDS_JS.write_text(_build_cet4_js_compact(c4_prefix, cet4_words), encoding="utf-8")

    # Write compact deduplicated cet6_words_data.js
    out_js = _build_js_compact(rules_data, new_packs)
    if "localStorage" in out_js:
        raise RuntimeError("localStorage leaked into cet6_words_data.js!")
    CET6_JS.write_text(out_js, encoding="utf-8")
    new_file_bytes = CET6_JS.stat().st_size

    cet6_delta_eff = [w for w in cet6_delta if not w.get("isBasic")]
    cet6_all_eff = [w for w in cet6_all if not w.get("isBasic")]
    after_delta_eff = _compute_track_metrics(cet6_delta_eff)
    after_all_eff = _compute_track_metrics(cet6_all_eff)

    report = {
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "cet6_file_size_mb": {
            "before": round(orig_file_bytes / 1024 / 1024, 2),
            "after": round(new_file_bytes / 1024 / 1024, 2),
            "bytes": new_file_bytes,
            "saved_pct": round((1 - new_file_bytes / orig_file_bytes) * 100, 1) if orig_file_bytes else 0,
        },
        "counts": {
            "cet4": len(cet4_words),
            "cet6_all_before": len(orig_all),
            "cet6_all_after": len(cet6_all),
            "cet6_delta": len(cet6_delta),
            "cet6_delta_eff": len(cet6_delta_eff),
            "cet6_all_eff": len(cet6_all_eff),
            "cet6_xwd_roots": len(cet6_xwd_roots),
            "cet6_core_dayan": len(cet6_core_dayan),
            "cet6_polysemy": len(cet6_polysemy),
            "cet6_writing": len(cet6_writing),
            "dropped_garbage": dropped,
            "typos_fixed": typos_fixed,
            "added_from_ecdict_cet6": added_from_ecdict,
            "meanings_fixed": meanings_fixed,
            "phonetics_filled": phonetics_filled,
            "pos_filled": pos_filled,
            "c4_synced_overlaps": c4_synced,
            "c4_root_added": c4_enriched,
            "c4_deriv_synced": c4_deriv_synced,
            "c4_conf_synced": c4_conf_synced,
            "morpho_filled": morpho_filled,
            "wn_base_analysis_filled": wn_base_analysis_filled,
            "wn_base_group_inherited": wn_base_group_inherited,
            "wn_syn_filled": wn_syn_filled,
            "wn_ant_filled": wn_ant_filled,
            "wn_deriv_filled": wn_deriv_filled,
            "cc_colloc_filled": cc_colloc_filled,
            "cc_conf_filled": cc_conf_filled,
            "curated_delta_filled": curated_delta_filled,
            "confusables_linked": conf_linked,
            "derivatives_linked": deriv_linked,
        },
        "cet6_all_coverage": _compute_track_metrics(cet6_all),
        "cet6_delta_coverage": _compute_track_metrics(cet6_delta),
        "cet6_delta_eff_before": before_delta_eff,
        "cet6_delta_eff_after": after_delta_eff,
        "cet6_all_eff_before": before_all_eff,
        "cet6_all_eff_after": after_all_eff,
    }
    # Write basic words report
    basic_report = {
        "rule": "B1 + B2_CONCRETE_WORDS (protecting isUnexpected & B3_PROTECTED_WORDS)",
        "cet4_basic_count": sum(1 for w in cet4_words if w.get("isBasic")),
        "cet4_effective_count": sum(1 for w in cet4_words if not w.get("isBasic")),
        "cet6_all_basic_count": sum(1 for w in cet6_all if w.get("isBasic")),
        "cet6_all_effective_count": sum(1 for w in cet6_all if not w.get("isBasic")),
        "cet6_delta_basic_count": sum(1 for w in cet6_delta if w.get("isBasic")),
        "cet6_delta_effective_count": sum(1 for w in cet6_delta if not w.get("isBasic")),
        "cet6_xwd_roots_basic_count": sum(1 for w in cet6_xwd_roots if w.get("isBasic")),
        "cet6_core_dayan_basic_count": sum(1 for w in cet6_core_dayan if w.get("isBasic")),
        "cet6_polysemy_basic_count": sum(1 for w in cet6_polysemy if w.get("isBasic")),
        "cet6_writing_basic_count": sum(1 for w in cet6_writing if w.get("isBasic")),
        "cet4_basic_words": sorted(w["word"] for w in cet4_words if w.get("isBasic")),
        "cet6_delta_basic_words": sorted(w["word"] for w in cet6_delta if w.get("isBasic")),
    }
    (WORKSPACE / "scripts" / "basic_words_report.json").write_text(
        json.dumps(basic_report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[basic] Report saved -> scripts/basic_words_report.json | "
          f"CET-4 basic={basic_report['cet4_basic_count']} (eff {basic_report['cet4_effective_count']}), "
          f"CET-6 all basic={basic_report['cet6_all_basic_count']} (eff {basic_report['cet6_all_effective_count']}), "
          f"CET-6 delta basic={basic_report['cet6_delta_basic_count']} (eff {basic_report['cet6_delta_effective_count']}), "
          f"polysemy basic={basic_report['cet6_polysemy_basic_count']}, writing basic={basic_report['cet6_writing_basic_count']}")

    import random
    rng = random.Random(20261220)

    def _pick30(pool: list[Any]) -> list[Any]:
        if len(pool) <= 30:
            return list(pool)
        return rng.sample(pool, 30)

    # Also ensure sample_pool_group_analysis includes newly grouped Phase-3 words with analysis
    if len(sample_pool_group_analysis) < 30:
        seen_ga = {x["word"] for x in sample_pool_group_analysis}
        for w in cet6_delta_eff:
            hw = w["word"].lower()
            if hw not in seen_ga and w.get("group") != cr.UNGROUPED_LABEL and w.get("analysis"):
                sample_pool_group_analysis.append({
                    "word": hw,
                    "base_word": "",
                    "group": w["group"],
                    "root": w.get("root", ""),
                    "analysis_type": w.get("analysis_type", ""),
                    "analysis": w["analysis"],
                })
                seen_ga.add(hw)

    phase3_audit = {
        "seed": 20261220,
        "cet6_file_size_bytes": new_file_bytes,
        "cet6_file_size_mib": round(new_file_bytes / 1024 / 1024, 3),
        "cet6_delta_eff_before": before_delta_eff,
        "cet6_delta_eff_after": after_delta_eff,
        "cet6_all_eff_before": before_all_eff,
        "cet6_all_eff_after": after_all_eff,
        "pool_sizes": {
            "derivatives": len(sample_pool_deriv),
            "confusables": len(sample_pool_conf),
            "group_analysis": len(sample_pool_group_analysis),
            "collocation": len(sample_pool_colloc),
        },
        "samples": {
            "derivatives_30": _pick30(sample_pool_deriv),
            "confusables_30": _pick30(sample_pool_conf),
            "group_analysis_30": _pick30(sample_pool_group_analysis),
            "collocation_30": _pick30(sample_pool_colloc),
        },
    }
    PHASE3_AUDIT_JSON.write_text(json.dumps(phase3_audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[enrich] Phase 3 sample audit saved -> {PHASE3_AUDIT_JSON.name}")

    REPORT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
