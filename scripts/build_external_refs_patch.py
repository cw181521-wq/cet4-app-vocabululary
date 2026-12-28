#!/usr/bin/env python3
"""Build scripts/external_refs_patch.json from cet_full_list.json + 4 六级-乱序.txt,
and merge verified OCR/meaning/root fixes into scripts/deboilerplate_patch.json.

Inputs:
  - d:/DownLoad/cet_full_list.json
  - d:/DownLoad/4 六级-乱序.txt
  - local ecdict.csv / wordnet_cet6_relations.json / wn_extra_synant.json (in conversation scratch)
"""

from __future__ import annotations

import csv
import json
import pathlib
import re
import sys
from typing import Any

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
SCRATCH = pathlib.Path(r"C:\Users\Administrator\.gemini\antigravity\brain\0227b8cd-6c13-40d4-988b-61c71d140822\scratch")
FULL_JSON = pathlib.Path(r"d:\DownLoad\cet_full_list.json")
REF_TXT = pathlib.Path(r"d:\DownLoad\4 六级-乱序.txt")
OUT_PATCH = WORKSPACE / "scripts" / "external_refs_patch.json"
DEBOIL_PATCH = WORKSPACE / "scripts" / "deboilerplate_patch.json"
BACKUP_DEBOIL = SCRATCH / "local_v448_backup" / "deboilerplate_patch.json"

STAR_NEW_WORDS = [
    "slash", "haven", "overturn", "lottery", "cliche", "strand", "hectic",
    "havoc", "skull", "stipulate", "amass", "assorted", "chant", "spine",
]
DUAL_NEW_WORDS = [
    "bracket", "worldwide", "preview", "deadline", "oxygen", "quota", "deadly",
    "hack", "ongoing", "toll", "dual", "authorize", "clarity", "coupon",
    "hijack", "beverage", "bully", "clause", "aisle", "paperback", "brochure",
    "memorandum", "briefcase", "cholesterol", "cornerstone", "biochemistry",
    "bowel", "telecommunications", "given", "odds",
]

# Hand-curated etymology, root group, collocation & clean meanings for all 44 new CET-6 words
CURATED_NEW: dict[str, dict[str, Any]] = {
    # --- 14 CET-6 Core ★ words ---
    "slash": {
        "pos": "v. / n.",
        "meaning": "大幅削减，砍；猛砍，划开；斜杠（/）",
        "group": "【核心扩展：词源与派生】",
        "root": "slash",
        "analysis": "源自古法语 eslachier（猛撕、扯裂），拟声与撕裂动作画面融合 -> 猛砍、划开 -> 引申为大幅削减（预算、价格等）及斜杠符号。",
        "analysis_type": "词源",
        "collocation": "slash prices/costs; slash the budget; slash a tire",
        "synonyms": ["cut", "reduce", "trim", "slice"],
        "antonyms": ["boost", "increase", "raise"],
        "stressSyllables": "slash",
    },
    "haven": {
        "pos": "n.",
        "meaning": "港湾，港口；避风港，安全庇护所",
        "group": "【核心扩展：词源与派生】",
        "root": "haven",
        "analysis": "源自古英语 hæfen（容纳船只的港湾），与 have（持有、容纳）远亲同源 -> 能容纳船只躲避风浪的地方 -> 港湾、安全庇护所（如 tax haven 避税港）。",
        "analysis_type": "词源",
        "collocation": "safe haven; tax haven; wildlife haven",
        "synonyms": ["sanctuary", "refuge", "shelter", "harbor"],
        "antonyms": ["hazard"],
        "stressSyllables": "HA·ven",
    },
    "overturn": {
        "pos": "v. / n.",
        "meaning": "推翻，废止（裁决/政府）；（使）翻倒，掀翻",
        "group": "【复合词：意象拼合】",
        "root": "over+turn",
        "analysis": "over-（翻转/越过）+ turn（转动、翻动）-> 把原本朝上的面彻底翻过去 -> 掀翻、翻倒 -> 抽象引申为推翻（政权、原判）。",
        "analysis_type": "复合",
        "collocation": "overturn a verdict/ruling; overturn a government; overturn a car",
        "synonyms": ["reverse", "overthrow", "topple", "repeal"],
        "antonyms": ["uphold", "confirm"],
        "stressSyllables": "o·ver·TURN",
    },
    "lottery": {
        "pos": "n.",
        "meaning": "彩票，摸彩；碰运气的事",
        "group": "【核心扩展：词源与派生】",
        "root": "lot",
        "analysis": "源自日耳曼语 lot（抽签、份额）+ 借自意大利语 lotteria -> 靠抽签决定中奖份额的游戏 -> 彩票、抽奖；引申为全凭运气的事。",
        "analysis_type": "词源",
        "collocation": "win the lottery; lottery ticket; genetic lottery",
        "synonyms": ["raffle", "sweepstake", "gamble"],
        "antonyms": [],
        "stressSyllables": "LOT·ter·y",
    },
    "cliche": {
        "pos": "n. / adj.",
        "meaning": "陈词滥调，老生常谈；老套的",
        "group": "【核心扩展：词源与派生】",
        "root": "cliche",
        "analysis": "源自法语 cliché（铅印制版时金属落下的“咔哒”声，引申为固定铅版）-> 反复套用固定模板 -> 陈词滥调、老套的说法。",
        "analysis_type": "词源",
        "collocation": "old/tired cliche; become a cliche; avoid cliches",
        "synonyms": ["platitude", "truism", "stereotype"],
        "antonyms": ["originality"],
        "stressSyllables": "cli·CHE",
    },
    "strand": {
        "pos": "n. / v.",
        "meaning": "（绳、线、头发的）股，缕；要素，脉络；使搁浅，使滞留",
        "group": "【核心扩展：词源与派生】",
        "root": "strand",
        "analysis": "古英语 strand 原指“海滩、水边”；船只被困在海滩上即“搁浅、滞留”。名词“一缕、一股”则来自中世纪荷兰语 strene（丝线、发缕）。",
        "analysis_type": "词源",
        "collocation": "a strand of hair; strand passengers; key strands of policy",
        "synonyms": ["thread", "fiber", "maroon", "abandon"],
        "antonyms": ["rescue"],
        "stressSyllables": "strand",
    },
    "hectic": {
        "pos": "adj.",
        "meaning": "忙乱的，繁忙紧张的；（尤指发烧时）面红的",
        "group": "【核心扩展：词源与派生】",
        "root": "hectic",
        "analysis": "源自希腊语 hektikos（持续的、习惯性的，医学上指持续高热状态）-> 由高烧时的急促亢奋引申为日程紧凑、忙得喘不过气的。",
        "analysis_type": "词源",
        "collocation": "hectic schedule/pace; hectic lifestyle; hectic week",
        "synonyms": ["frantic", "frenzied", "busy", "chaotic"],
        "antonyms": ["calm", "leisurely"],
        "stressSyllables": "HEC·tic",
    },
    "havoc": {
        "pos": "n.",
        "meaning": "大破坏，浩劫；混乱，骚乱",
        "group": "【核心扩展：词源与派生】",
        "root": "havoc",
        "analysis": "源自古法语战争口令 cry havoc!（发出劫掠信号，允许士兵大肆抢夺破坏）-> 劫掠造成的惨重破坏与混乱（常配 wreak/cause havoc）。",
        "analysis_type": "词源",
        "collocation": "wreak havoc on; cause/create havoc; play havoc with",
        "synonyms": ["devastation", "destruction", "chaos", "ruin"],
        "antonyms": ["order", "harmony"],
        "stressSyllables": "HAV·oc",
    },
    "skull": {
        "pos": "n.",
        "meaning": "颅骨，头骨；脑袋",
        "group": "【核心扩展：词源与派生】",
        "root": "skull",
        "analysis": "源自古诺尔斯语 skalle（圆壳、瓢状容器），与 shell（外壳）概念相通 -> 像硬壳一样保护大脑的骨腔 -> 颅骨、头骨。",
        "analysis_type": "词源",
        "collocation": "fractured skull; skull and crossbones; thick skull",
        "synonyms": ["cranium", "head"],
        "antonyms": [],
        "stressSyllables": "skull",
    },
    "stipulate": {
        "pos": "v.",
        "meaning": "（明确）规定，约定；以…为条件",
        "group": "【核心扩展：词源与派生】",
        "root": "stipul",
        "analysis": "拉丁语 stipulari（在订立契约时郑重询问并口头承诺，源自 stipula 折断麦秆为凭的古俗）+ -ate（动词后缀）-> 在合同或规则中明确规定、约定。",
        "analysis_type": "构词",
        "collocation": "stipulate that; stipulate conditions/terms; as stipulated by law",
        "synonyms": ["specify", "require", "prescribe", "mandate"],
        "antonyms": ["waive"],
        "stressSyllables": "STIP·u·late",
    },
    "amass": {
        "pos": "v.",
        "meaning": "积聚，积累（财富、知识、数据等）",
        "group": "【核心扩展：词源与派生】",
        "root": "mass",
        "analysis": "a-（ad- 趋向/使成为）+ mass（大团、大量，源自拉丁语 massa）-> 使事物聚成一大堆 -> 大量积聚、积累。",
        "analysis_type": "构词",
        "collocation": "amass a fortune; amass wealth/evidence/data",
        "synonyms": ["accumulate", "gather", "collect", "compile"],
        "antonyms": ["squander", "disperse"],
        "stressSyllables": "a·MASS",
    },
    "assorted": {
        "pos": "adj.",
        "meaning": "各种各样的，混杂的；分类的",
        "group": "【21. sort 种类/分类】",
        "root": "sort",
        "analysis": "as-（ad- 趋向/加强）+ sort（种类、分类，源自拉丁语 sors）+ -ed（形容词后缀）-> 按各类挑选搭配凑在一起的 -> 各种各样的、什锦的。",
        "analysis_type": "构词",
        "collocation": "assorted chocolates/fruits; assorted colors/sizes",
        "synonyms": ["varied", "diverse", "miscellaneous", "mixed"],
        "antonyms": ["uniform", "identical"],
        "stressSyllables": "as·SORT·ed",
    },
    "chant": {
        "pos": "v. / n.",
        "meaning": "反复齐喊，吟诵，咏唱；圣歌，反复喊叫的口号",
        "group": "【58. cant / chant / cent 唱/歌】",
        "root": "cant/chant",
        "analysis": "源自拉丁语 cantare（歌唱、吟唱，与 accent/enchant/incentive 同源），经古法语 chanter 进入英语 -> 有节奏地反复吟唱或齐声高喊。",
        "analysis_type": "构词",
        "collocation": "chant slogans; a victory chant; Buddhist chant",
        "synonyms": ["sing", "recite", "intone", "slogan"],
        "antonyms": [],
        "stressSyllables": "chant",
    },
    "spine": {
        "pos": "n.",
        "meaning": "脊柱，脊椎；（植物的）刺；（书的）书脊；骨气",
        "group": "【核心扩展：词源与派生】",
        "root": "spin",
        "analysis": "源自拉丁语 spina（尖刺、脊椎骨节的棘突）-> 由尖刺引申为贯穿人体背部如棘刺列阵的脊柱，以及书本背面的书脊。",
        "analysis_type": "词源",
        "collocation": "spine injury; down the spine; book spine; have a spine",
        "synonyms": ["backbone", "vertebra", "thorn", "courage"],
        "antonyms": [],
        "stressSyllables": "spine",
    },

    # --- 30 dual-verified (JSON + TXT) high-value words ---
    "bracket": {
        "pos": "n. / v.",
        "meaning": "括号；档次，等级段（尤指收入/年龄）；支架；把…归入同一类",
        "group": "【核心扩展：词源与派生】",
        "root": "bracket",
        "analysis": "源自拉丁语 braca（撑木）与法语 braguette，原指托住木板的直角支架 -> 形状类似托架的符号“括号”，并引申为划分出来的区间档次（如 tax bracket 税档）。",
        "analysis_type": "词源",
        "collocation": "income/tax/age bracket; in brackets; bracket together",
        "synonyms": ["category", "group", "range", "parenthesis"],
        "antonyms": [],
        "stressSyllables": "BRACK·et",
    },
    "worldwide": {
        "pos": "adj. / adv.",
        "meaning": "全世界的，世界范围的；在世界各地",
        "group": "【复合词：意象拼合】",
        "root": "world+wide",
        "analysis": "world（世界）+ wide（宽广的、遍及的）-> 横跨整个世界的 -> 全球范围的、世界各地。",
        "analysis_type": "复合",
        "collocation": "worldwide phenomenon; sell worldwide; worldwide recognition",
        "synonyms": ["global", "international", "universal"],
        "antonyms": ["local", "domestic"],
        "stressSyllables": "WORLD·wide",
    },
    "preview": {
        "pos": "n. / v.",
        "meaning": "预览，预映，预演；预告，提前审视",
        "group": "【10. vid / vis / view 看/见】",
        "root": "vid/vis",
        "analysis": "pre-（提前/预先）+ view（观看、视野，与 review/interview 同源）-> 在正式上映或发布前先看一遍 -> 预览、预展、预告。",
        "analysis_type": "构词",
        "collocation": "sneak preview; movie preview; preview a document",
        "synonyms": ["trailer", "advance", "sample"],
        "antonyms": ["review"],
        "stressSyllables": "PRE·view",
    },
    "deadline": {
        "pos": "n.",
        "meaning": "最后期限，截止日期",
        "group": "【复合词：意象拼合】",
        "root": "dead+line",
        "analysis": "dead（死的、不可逾越的）+ line（界线）-> 原为美国内战时期战俘营的警戒线（越线即被射杀），后演变为新闻业及职场不可逾越的截稿/截止时间。",
        "analysis_type": "复合",
        "collocation": "meet/miss a deadline; tight deadline; extend a deadline",
        "synonyms": ["cutoff", "limit", "expiration"],
        "antonyms": [],
        "stressSyllables": "DEAD·line",
    },
    "oxygen": {
        "pos": "n.",
        "meaning": "氧，氧气",
        "group": "【核心扩展：词源与派生】",
        "root": "oxy+gen",
        "analysis": "源自希腊语 oxys（尖锐的、酸的）+ -gen（产生…的物质，如 hydrogen/nitrogen）-> 早期化学家以为它是成酸元素，故命名“成酸之源”即氧气。",
        "analysis_type": "构词",
        "collocation": "oxygen supply/level; breathe oxygen; oxygen mask",
        "synonyms": [],
        "antonyms": [],
        "stressSyllables": "OX·y·gen",
    },
    "quota": {
        "pos": "n.",
        "meaning": "配额，限额；定量，定额，指标",
        "group": "【核心扩展：词源与派生】",
        "root": "quot",
        "analysis": "源自拉丁语 quota（多少、应占的份额，与 quote 引用、quotient 商数同源）-> 按比例分给各方或允许进出的固定份量 -> 配额、限额、指标。",
        "analysis_type": "构词",
        "collocation": "import/sales quota; meet a quota; strict quota system",
        "synonyms": ["allowance", "allocation", "share", "ration"],
        "antonyms": [],
        "stressSyllables": "QUO·ta",
    },
    "deadly": {
        "pos": "adj. / adv.",
        "meaning": "致命的；极其有效的；极度的，十足的",
        "group": "【核心扩展：词源与派生】",
        "root": "dead",
        "analysis": "dead（死亡）+ -ly（形容词后缀，表“具有…特征的”）-> 会招致死亡的 -> 致命的；口语中引申为“极度的（如 deadly silence 死寂）”。",
        "analysis_type": "构词",
        "collocation": "deadly disease/weapon; deadly silence; deadly serious",
        "synonyms": ["fatal", "lethal", "mortal"],
        "antonyms": ["harmless", "benign"],
        "stressSyllables": "DEAD·ly",
    },
    "hack": {
        "pos": "v. / n.",
        "meaning": "非法侵入（计算机系统）；猛砍，乱劈；应付，忍受；黑客",
        "group": "【核心扩展：词源与派生】",
        "root": "hack",
        "analysis": "源自古英语 haccian（粗暴地劈砍，拟声词）-> 劈开、切开 -> 计算机领域引申为强行撬开/攻破系统，并派生 hacker（黑客）。",
        "analysis_type": "词源",
        "collocation": "hack into a system; life hack; hack away at",
        "synonyms": ["chop", "breach", "crack"],
        "antonyms": [],
        "stressSyllables": "hack",
    },
    "ongoing": {
        "pos": "adj.",
        "meaning": "正在进行的，持续的，不间断的",
        "group": "【复合词：意象拼合】",
        "root": "on+go",
        "analysis": "on（持续推进）+ going（行进中的）-> 仍在向前运转未停歇的 -> 正在进行的、持续不断的。",
        "analysis_type": "复合",
        "collocation": "ongoing process/debate; ongoing investigation; ongoing support",
        "synonyms": ["continuous", "continuing", "persistent", "current"],
        "antonyms": ["completed", "finished"],
        "stressSyllables": "ON·go·ing",
    },
    "toll": {
        "pos": "n. / v.",
        "meaning": "伤亡人数，损失；代价；通行费（过路/过桥费）；敲钟",
        "group": "【核心扩展：词源与派生】",
        "root": "toll",
        "analysis": "“通行费”源自古英语 toll（征税，与希腊语 telos 税赋同源）-> 引申为灾害/战争索取的“代价、伤亡数（death toll）”。“敲钟”则源于中古英语拟声拉钟动作。",
        "analysis_type": "词源",
        "collocation": "take a heavy toll on; death toll; toll road/bridge",
        "synonyms": ["fee", "charge", "cost", "casualty"],
        "antonyms": [],
        "stressSyllables": "toll",
    },
    "dual": {
        "pos": "adj.",
        "meaning": "双重的，两部分的，二元的",
        "group": "【核心扩展：词源与派生】",
        "root": "du",
        "analysis": "源自拉丁语 dualis（成双的，词根 du- 表“二”，与 duet 二重奏、duplicate 复制、duplex 双工同源）-> 双重的、两面的。",
        "analysis_type": "构词",
        "collocation": "dual citizenship; dual role/purpose; dual language",
        "synonyms": ["double", "twofold", "twin", "binary"],
        "antonyms": ["single", "sole"],
        "stressSyllables": "DU·al",
    },
    "authorize": {
        "pos": "v.",
        "meaning": "授权，批准，委托（亦作 authorise）",
        "group": "【核心扩展：词源与派生】",
        "root": "author",
        "analysis": "author（作者/创制者，拉丁语 auctor 推进者、保证人）+ -ize（动词后缀，使…）-> 赋予某人官方资格或权力 -> 授权、批准。",
        "analysis_type": "构词",
        "collocation": "authorize payment; authorize sb. to do sth.; legally authorized",
        "synonyms": ["approve", "empower", "permit", "sanction"],
        "antonyms": ["forbid", "prohibit", "veto"],
        "stressSyllables": "AU·thor·ize",
    },
    "clarity": {
        "pos": "n.",
        "meaning": "清楚，清晰，明晰；透明，清澈",
        "group": "【33. clar / clear 清楚/明白】",
        "root": "clar",
        "analysis": "clar（清楚、明亮，拉丁语 clarus，与 clarify/declare 同源）+ -ity（抽象名词后缀）-> 明亮清晰的程度 -> 清晰、明晰、澄澈。",
        "analysis_type": "构词",
        "collocation": "clarity of thought/expression; greater clarity; visual clarity",
        "synonyms": ["clearness", "lucidity", "precision", "transparency"],
        "antonyms": ["ambiguity", "vagueness", "confusion"],
        "stressSyllables": "CLAR·i·ty",
    },
    "coupon": {
        "pos": "n.",
        "meaning": "优惠券，折扣券；配给券；息票",
        "group": "【核心扩展：词源与派生】",
        "root": "coup",
        "analysis": "源自法语 couper（剪裁、切下，与 coup 猛击同源）+ -on（名词后缀）-> 过去需要从报纸或债券上“剪下来”兑换的小纸片 -> 优惠券、息票。",
        "analysis_type": "词源",
        "collocation": "discount coupon; redeem a coupon; coupon code",
        "synonyms": ["voucher", "ticket", "token"],
        "antonyms": [],
        "stressSyllables": "COU·pon",
    },
    "hijack": {
        "pos": "v. / n.",
        "meaning": "劫持（飞机、车辆）；挟持，强行接管（会议/议题）",
        "group": "【复合词：意象拼合】",
        "root": "hi+jack",
        "analysis": "源自美国禁酒令时期俚语，疑来自招呼声 “Hi, Jack!” 或 high（在公路上）+ jack（打劫）-> 拦路抢劫货物 -> 引申为劫持交通工具或强行把持议题。",
        "analysis_type": "词源",
        "collocation": "hijack a plane; hijack the agenda/conversation",
        "synonyms": ["seize", "kidnap", "commandeer"],
        "antonyms": ["release"],
        "stressSyllables": "HI·jack",
    },
    "beverage": {
        "pos": "n.",
        "meaning": "饮料（正式用语，指除水以外的各种饮品）",
        "group": "【核心扩展：词源与派生】",
        "root": "bib/bev",
        "analysis": "源自拉丁语 bibere（喝，与 imbibe 吸收、bibulous 嗜酒的同源）经古法语 bevrage -> 供人饮用的液体 -> 饮料（常与 food and beverage 连用）。",
        "analysis_type": "词源",
        "collocation": "food and beverage; alcoholic/soft beverage; hot beverages",
        "synonyms": ["drink", "refreshment"],
        "antonyms": [],
        "stressSyllables": "BEV·er·age",
    },
    "bully": {
        "pos": "v. / n.",
        "meaning": "欺负，欺凌，威吓；恃强凌弱者，恶霸",
        "group": "【核心扩展：词源与派生】",
        "root": "bully",
        "analysis": "源自中世纪荷兰语 boele（爱人、好哥们），早期英语含“好汉、吹牛勇猛者”之意，后语义贬化为“虚张声势、欺软怕硬者” -> 恶霸、欺凌。",
        "analysis_type": "词源",
        "collocation": "bully classmates; school bully; cyber bully",
        "synonyms": ["intimidate", "harass", "oppress", "tyrant"],
        "antonyms": ["protect", "defend"],
        "stressSyllables": "BUL·ly",
    },
    "clause": {
        "pos": "n.",
        "meaning": "（法律文件/合同的）条款，款项；（语法的）从句，子句",
        "group": "【11. clud / clus / clos 关闭/结束】",
        "root": "clud/clus",
        "analysis": "源自拉丁语 clausa（关闭、收束的完整单元，与 conclude/include/enclose 同源）-> 法律或句子中相对独立完整收束的一段 -> 条款、从句。",
        "analysis_type": "构词",
        "collocation": "contract clause; relative clause; confidentiality clause",
        "synonyms": ["provision", "stipulation", "term", "article"],
        "antonyms": [],
        "stressSyllables": "clause",
    },
    "aisle": {
        "pos": "n.",
        "meaning": "（剧场、教室、飞机、超市等的）过道，走道，通道",
        "group": "【核心扩展：词源与派生】",
        "root": "aisle",
        "analysis": "源自拉丁语 ala（翅膀、侧翼）经古法语 aile -> 教堂建筑两侧翼廊般的步行通道（拼写受 island 影响插入不发音的 s）-> 过道、通道。",
        "analysis_type": "词源",
        "collocation": "aisle seat; walk down the aisle; supermarket aisle",
        "synonyms": ["corridor", "passage", "gangway", "walkway"],
        "antonyms": [],
        "stressSyllables": "aisle",
    },
    "paperback": {
        "pos": "n. / adj.",
        "meaning": "平装书，简装本；平装的",
        "group": "【复合词：意象拼合】",
        "root": "paper+back",
        "analysis": "paper（纸质）+ back（书脊/封面背衬）-> 封面和书背均用纸板而非硬壳装订的书 -> 平装本（对应 hardcover 精装本）。",
        "analysis_type": "复合",
        "collocation": "paperback edition; in paperback; paperback novel",
        "synonyms": ["softcover"],
        "antonyms": ["hardcover"],
        "stressSyllables": "PA·per·back",
    },
    "brochure": {
        "pos": "n.",
        "meaning": "小册子，宣传手册（通常介绍产品或旅游信息）",
        "group": "【核心扩展：词源与派生】",
        "root": "brochure",
        "analysis": "源自法语 brocher（缝合、装订）+ -ure（名词后缀）-> 用线或钉简单装订成册的印刷品 -> 宣传手册、小册子。",
        "analysis_type": "词源",
        "collocation": "travel/tourist brochure; glossy brochure; product brochure",
        "synonyms": ["pamphlet", "leaflet", "booklet", "catalog"],
        "antonyms": [],
        "stressSyllables": "bro·CHURE",
    },
    "memorandum": {
        "pos": "n.",
        "meaning": "备忘录；备忘书，纪要（常简写为 memo）",
        "group": "【核心扩展：词源与派生】",
        "root": "memor",
        "analysis": "源自拉丁语 memorandum（应该被记住的事，memor 记忆 + -andum 动名词后缀，与 memory/commemorate 同源）-> 提醒要事的书面便笺 -> 备忘录、纪要。",
        "analysis_type": "构词",
        "collocation": "memorandum of understanding (MOU); internal memorandum",
        "synonyms": ["memo", "note", "reminder", "directive"],
        "antonyms": [],
        "stressSyllables": "mem·o·RAN·dum",
    },
    "briefcase": {
        "pos": "n.",
        "meaning": "公文包，手提箱",
        "group": "【复合词：意象拼合】",
        "root": "brief+case",
        "analysis": "brief（法律案情摘要/简报）+ case（箱子、套）-> 原指律师用来装诉讼简报的手提皮箱 -> 公文包。",
        "analysis_type": "复合",
        "collocation": "leather briefcase; carry a briefcase",
        "synonyms": ["portfolio", "satchel"],
        "antonyms": [],
        "stressSyllables": "BRIEF·case",
    },
    "cholesterol": {
        "pos": "n.",
        "meaning": "胆固醇",
        "group": "【核心扩展：词源与派生】",
        "root": "chole+ster",
        "analysis": "源自希腊语 chole（胆汁）+ stereos（固体的）+ -ol（醇类化学后缀）-> 最初从胆结石中分离出来的固体醇类 -> 胆固醇。",
        "analysis_type": "构词",
        "collocation": "high/low cholesterol; cholesterol level; lower cholesterol",
        "synonyms": [],
        "antonyms": [],
        "stressSyllables": "cho·LES·ter·ol",
    },
    "cornerstone": {
        "pos": "n.",
        "meaning": "基石，奠基石；最重要的基础，支柱",
        "group": "【复合词：意象拼合】",
        "root": "corner+stone",
        "analysis": "corner（拐角）+ stone（石头）-> 建筑拐角处支撑两面墙交汇的关键奠基石 -> 抽象引申为制度、理论或成功的根本基石。",
        "analysis_type": "复合",
        "collocation": "cornerstone of democracy/policy; form the cornerstone",
        "synonyms": ["foundation", "basis", "bedrock", "pillar"],
        "antonyms": [],
        "stressSyllables": "COR·ner·stone",
    },
    "biochemistry": {
        "pos": "n.",
        "meaning": "生物化学",
        "group": "【复合词：意象拼合】",
        "root": "bio+chem",
        "analysis": "bio-（生命、生物）+ chemistry（化学）-> 研究生命体内化学物质与反应过程的学科 -> 生物化学。",
        "analysis_type": "复合",
        "collocation": "major in biochemistry; molecular biochemistry",
        "synonyms": [],
        "antonyms": [],
        "stressSyllables": "bi·o·CHEM·is·try",
    },
    "bowel": {
        "pos": "n.",
        "meaning": "肠，肠道；（常复数）内部深处",
        "group": "【核心扩展：词源与派生】",
        "root": "bowel",
        "analysis": "源自拉丁语 botellus（小香肠，botulus 的指小词）-> 因肠管盘绕形似香肠而得名 -> 肠，肠道；引申为地球或建筑的内部深处。",
        "analysis_type": "词源",
        "collocation": "bowel movement; bowel cancer; in the bowels of the earth",
        "synonyms": ["intestine", "gut"],
        "antonyms": [],
        "stressSyllables": "BOW·el",
    },
    "telecommunications": {
        "pos": "n.",
        "meaning": "电信，远程通信（常缩写为 telecom）",
        "group": "【复合词：意象拼合】",
        "root": "tele+commun",
        "analysis": "tele-（远距离）+ communications（通信、联络）-> 通过电信号、光纤等进行的远距离通信 -> 电信。",
        "analysis_type": "复合",
        "collocation": "telecommunications industry/network/sector",
        "synonyms": ["telecom"],
        "antonyms": [],
        "stressSyllables": "tel·e·com·mu·ni·CA·tions",
    },
    "given": {
        "pos": "prep. / adj.",
        "meaning": "考虑到，鉴于；特定的，已知的；有…倾向的",
        "group": "【核心扩展：词源与派生】",
        "root": "give",
        "analysis": "由 give（给出）的过去分词演变而来 -> “已经作为前提给出的条件” -> 引申为介词“鉴于，考虑到”与形容词“特定的，已知的”。",
        "analysis_type": "引申",
        "collocation": "given that; at any given time; given the circumstances",
        "synonyms": ["considering", "assuming", "specified"],
        "antonyms": [],
        "stressSyllables": "GIV·en",
    },
    "odds": {
        "pos": "n.",
        "meaning": "可能性，几率；赔率；不和，分歧（at odds）；不利条件",
        "group": "【核心扩展：词源与派生】",
        "root": "odd",
        "analysis": "odd（奇数的、不均等的）+ -s（复数名词化）-> 原指赌局双方不均等的筹码比例 -> 赔率、几率，以及“意见不合（at odds）”“逆境（against all odds）”。",
        "analysis_type": "引申",
        "collocation": "against all odds; at odds with; the odds are that",
        "synonyms": ["probability", "likelihood", "chances"],
        "antonyms": [],
        "stressSyllables": "odds",
    },
}

# Verified OCR/corrupt meaning fixes (checked against ecdict.csv + cet_full_list.json + human review)
CURATED_OCR_MEANING_FIXES: dict[str, str] = {
    "absence": "缺席，不在场；缺乏，没有",
    "abstraction": "抽象，抽象概念；出神，发呆",
    "accept": "接受，收下；同意，认可；领受",
    "acceptance": "接受，接纳；验收，接收；承认，认可",
    "access": "进入，接入；使用权，机会；通道，入口",
    "activate": "激活，使活化；启动，使活动",
    "actually": "实际上，事实上；竟然",
    "aesthetics": "美学，美学理论；艺术美，审美观念",
    "aggressive": "侵略的，好斗的；有进取心的，敢作敢为的",
    "alas": "唉，哎呀（表示遗憾、悲伤或同情）",
    "allied": "联合的，同盟的；有关的，相关的",
    "alongside": "在旁边，靠拢着；与…一起",
    "ambitious": "有抱负的，雄心勃勃的；有野心的",
    "analytic": "分析的，解析的；善于分析的",
    "apprehension": "忧虑，担忧；理解，领悟；逮捕",
    "apt": "易于…的，有…倾向的；恰当的；聪明的",
    "assassinate": "暗杀，行刺",
    "assassination": "暗杀，行刺",
    "assumption": "假定，设想；承担，采取；推测",
    "atom": "原子；微粒，微量",
    "attendance": "出席，出席人数；到场；护理，照料",
    "automate": "使自动化，自动操作",
    "bearing": "轴承；关系，影响；举止，姿态；忍受；方位",
    "before": "在…以前；在…前面；之前",
    "bestow": "把…赠与，授予，给予",
    "bunch": "束，串，捆；一群，一伙",
    "cap": "便帽，军帽；盖，罩；上限；覆盖于…顶端",
    "cautious": "小心的，谨慎的",
    "chief": "主要的，首要的；首领，领袖",
    "commemoration": "纪念，纪念活动，纪念仪式",
    "complicate": "使复杂，使难懂；使卷入",
    "comply": "遵守，遵从；应允，顺从",
    "composer": "作曲家，创作者；调停人",
    "confession": "认罪，供认；坦白，承认",
    "congratulate": "祝贺，向…致贺词",
    "consequence": "结果，后果；重要性，重大意义",
    "container": "容器；集装箱",
    "continual": "不断的，频繁的；连续的",
    "contrary": "相反的，矛盾的；反对，相反",
    "convey": "传送，运送；表达，传达；传播",
    "conviction": "定罪，判罪；坚定的信仰，确信",
    "coup": "政变；成功之举，妙招",
    "creative": "创造性的，有创意的；创作的",
    "criticism": "批评，批判；评论",
    "criticize": "批评，指责；评论",
    "decimal": "十进位的，小数的；小数，十进制",
    "deficiency": "缺乏，不足；缺点，缺陷",
    "delusion": "错觉，妄想；欺骗",
    "depose": "免职，罢黜；作证；沉淀",
    "designation": "指定，委任；名称，称号",
    "desirable": "值得向往的，可取的，令人满意的",
    "despite": "不管，不顾，尽管",
    "destined": "注定的，预定的；开往…的",
    "determination": "决心，果断；决定；测定，确定",
    "determine": "决定，确定；查明；下定决心",
    "directly": "直接地；立即，马上",
    "disagreement": "不一致，分歧；争论",
    "discrimination": "歧视；辨别，识别力",
    "distil": "蒸馏，提炼；提取…的精华；滴下（亦作 distill）",
    "do": "做，干；办，从事；行，可以",
    "dot": "点，圆点；小圆点；在…上加点，星罗棋布",
    "drunk": "喝醉了的；酒徒（drink 的过去分词）",
    "editorial": "社论；社论的，编辑的",
    "elegant": "优雅的，端庄的，雅致的",
    "energize": "给予…能量，激励，使充满活力；给…通电",
    "essence": "本质，实质；精华",
    "exactly": "确切地，恰好；正是；完全",
    "excess": "过量的，额外的；过量，过剩，超额；无节制",
    "exit": "出口；退场，退出",
    "fairy": "仙女，精灵，小仙子；幻想的，虚构的",
    "farther": "更远地；更远的，进一步的",
    "fertilize": "施肥，使肥沃；使受精",
    "finish": "完成，结束；结尾",
    "flirt": "调情，打情骂俏；轻率地考虑（flirt with）；调情者",
    "foil": "箔，金属箔；陪衬者；挫败，阻止",
    "foremost": "最先的，最初的，最重要的；首要地",
    "further": "更远地，进一步地；更远的；增进，促进",
    "geographical": "地理的，地理学的；地区的",
    "glamour": "魅力，吸引力，魔力（亦作 glamor）",
    "gland": "腺，腺体",
    "gloomy": "阴沉的，阴暗的；令人沮丧的，忧郁的",
    "grown-up": "成长的，成熟的，成人的；成年人",
    "headquarters": "总部，司令部，总店，总局",
    "heavy": "重的；大量的，密集的；剧烈的，繁重的；沉重的，忧郁的",
    "hold": "拿着，握住；持有，保持；举行；容纳；船舱",
    "huddle": "蜷缩，依偎；挤成一团；杂乱的一堆",
    "importance": "重要性，重要",
    "important": "重要的，重大的；有势力的",
    "incapable": "无能力的，不能的；无资格的",
    "inclusive": "包括的，包含的；范围广的；包容的",
    "indirect": "间接的；迂回的；不坦率的",
    "information": "信息，消息，资料；情报；通知",
    "initiative": "主动性，主动精神；倡议，新方案；创始的，起始的",
    "inorganic": "无机的，无生物的",
    "inscription": "铭刻，题字；碑文，铭文",
    "insignificant": "无意义的，微不足道的；低微的",
    "instead": "代替，顶替；反而，却",
    "insure": "给…保险；确保，保证",
    "intent": "意图，目的；专心的，热切的",
    "inverse": "相反的，倒转的，反转的；相反之物",
    "involve": "包含，涉及；使卷入，连累",
    "irregular": "不规则的，不整齐的；非正规的",
    "irregularity": "不规则，不整齐；违规行为",
    "keep": "保持，保存；坚持；遵守；饲养",
    "lamp": "灯；照射",
    "legend": "传说，传奇故事；传奇人物；图例",
    "like": "喜欢；像，如同；比如；相似的",
    "limitation": "限制，局限，缺陷；限度",
    "line": "线，线条；排，行；路线；加衬里于",
    "look": "看，瞧；显得，看起来；外观",
    "lump": "块，肿块，团；大批；使成块状，把…归并",
    "make": "使，令；制造，做；赚得",
    "manufacturer": "制造商，制造厂，厂商",
    "message": "信息，消息；启示，要旨；寓意",
    "midwife": "助产士，接生员；促成者；助产，促成",
    "movement": "运动，动作，活动；移动，转移",
    "movie": "电影；电影院",
    "narrative": "叙述性的；叙述，记叙文；故事",
    "navigation": "导航；航行，航海；航运",
    "notwithstanding": "虽然，尽管；尽管如此",
    "obedience": "服从，顺从；听从",
    "object": "物体；对象，客体；目标；宾语；反对，不赞成",
    "objection": "反对，异议；不喜欢",
    "oblige": "迫使，责成；施恩惠于，帮…的忙",
    "obscene": "淫秽的，猥亵的；道德败坏的，令人厌恶的",
    "occur": "发生，出现；存在；想起，想到",
    "organization": "组织，团体；机构；安排",
    "original": "最初的，原始的；新颖的，原创的；原作，原文",
    "other": "另外的，其他的，别的",
    "otherwise": "否则，要不然；除此之外，在其他方面",
    "overvalue": "对…评价过高，高估，过分重视",
    "partner": "伙伴，搭档；合伙人；配偶",
    "party": "党派，政党；聚会；一方，当事人",
    "perceive": "察觉，感知；理解，领悟",
    "perfectly": "完全地，很，十分；完美地",
    "platform": "平台；站台，月台；政纲，党纲",
    "please": "请；使愉快，使满意；喜欢，愿意",
    "porcelain": "瓷，瓷器；瓷制的",
    "postal": "邮政的，邮局的",
    "preclude": "阻止，排除，妨碍",
    "premature": "过早的，提早的；不成熟的；早产的",
    "premise": "前提，假设；房产，场所；以…为前提",
    "presence": "出席，到场；存在；仪态，风度",
    "procedure": "程序，步骤；手续；过程",
    "produce": "生产，制造；产生，导致；出示；演出；农产品",
    "prohibition": "禁止，禁令，禁律",
    "promise": "承诺，许诺，答应；预示，有望；诺言",
    "province": "省；领域，范围；职权",
    "raw": "生的，未煮的；原始的，未加工的；生疏的，无经验的",
    "reactor": "反应器；反应堆",
    "reader": "读者；读物，读本",
    "reading": "阅读，读；读物；读数",
    "recorder": "记录者；录音机",
    "recovery": "恢复，复原；痊愈；重获",
    "rectify": "纠正，校正；调整；精馏",
    "rehabilitation": "康复，复原；（权利、名誉等的）恢复",
    "relativity": "相对论；相关性",
    "reminiscent": "使人联想的，怀旧的，追忆往事的",
    "remove": "移动，搬开，移除；脱掉；开除；迁移",
    "rent": "租，租赁；租金",
    "repose": "休息，安睡；安详，宁静",
    "representation": "代表，代理；陈述，描述；表现",
    "residual": "剩余的，残留的；残差",
    "respectable": "可敬的，值得尊敬的；体面的，人格高尚的",
    "rest": "休息，安睡；剩余部分；靠，搁",
    "restraint": "抑制，遏制，克制；约束措施",
    "riddle": "谜，谜语；难解之谜",
    "rule": "统治，支配；裁定，裁决；规则，条例；习惯",
    "scenario": "设想，可能发生的情况；方案；剧本，情节梗概",
    "scripture": "圣经，圣书；经文",
    "seat": "座位；席位；所在地；使就座",
    "similarly": "类似地，同样地，相似地",
    "sit": "坐，就座；坐落；参加（考试）",
    "situation": "形势，处境，状况；位置，场所；职位，职务",
    "skeptic": "怀疑论者，持怀疑态度的人",
    "slightly": "稍微，略微，有点",
    "staff": "工作人员，全体职员；参谋；配备人员",
    "stage": "阶段，时期；舞台；戏剧；筹划，上演",
    "stand": "站，立；坐落；忍受；架，台；立场",
    "statement": "声明，陈述；报表，清单",
    "stationary": "静止的，固定的，不动的",
    "steel": "钢，钢铁",
    "stir": "搅拌，搅动；激动，轰动；煽动，鼓动",
    "storage": "贮藏，存储；保管；仓库，贮藏量",
    "straighten": "把…弄直，拉直；挺直；整顿",
    "straightforward": "简单的，易懂的；正直的，坦率的",
    "strangle": "扼死，勒死，绞死；压制，扼杀",
    "strengthen": "加强，增强，巩固",
    "subdivide": "细分，再分",
    "succeed": "成功；继任，接替；继承；接在…之后",
    "succession": "连续，一系列；继任，继承；后裔",
    "tail": "尾巴，尾部；跟踪者；尾随，跟踪",
    "take": "拿，抓，取；拿走；花（时间）；吃，服用",
    "tangle": "（使）纠结，（使）缠结；纠纷；缠结的一团",
    "tensile": "张力的，拉力的；能伸长的，可延展的",
    "thorn": "（植物茎上的）刺；带刺的灌木；麻烦事",
    "timely": "及时的，适时的",
    "traverse": "横越，横切，横断",
    "understand": "理解，懂得；听懂；获悉",
    "undertaking": "任务，事业，项目；承诺，保证",
    "undesirable": "不合需要的，不受欢迎的，讨厌的",
    "urine": "尿，尿液，小便",
    "verse": "诗，韵文；诗行，诗节",
    "video": "视频，录像；电视的，录像的",
    "voice": "声音，嗓音；意见，发言权；语态；表达",
    "waste": "浪费，消耗；无用的，荒芜的；废物，垃圾",
    "wasteful": "浪费的，挥霍的；破坏性的",
}


def extract_ecdict_phone(row: dict[str, str]) -> str:
    ph = (row.get("phonetic") or "").strip()
    if not ph:
        return ""
    ph = ph.replace("є", "e").replace("^", "").replace("\\", "").strip("/")
    return f"/{ph}/" if ph else ""


def clean_uk_phone(raw: str) -> str:
    if not raw:
        return ""
    first = raw.split(";")[0].strip()
    first = first.replace("є", "e")
    if first and not first.startswith("/"):
        first = f"/{first.strip('/')}/"
    return first


def main() -> int:
    # 1. Load cet_full_list.json
    full_rows = json.loads(FULL_JSON.read_text(encoding="utf-8"))["四六级词汇词频排序表"]
    full_map: dict[str, dict[str, Any]] = {}
    for r in full_rows:
        wl = (r.get("单词") or "").strip().lower()
        if not wl:
            continue
        if wl not in full_map:
            full_map[wl] = r

    # 2. Load 4 六级-乱序.txt set
    ref_txt_words: set[str] = set()
    for line in REF_TXT.read_text(encoding="utf-8-sig").splitlines():
        s = line.strip()
        if "\t" in s:
            ref_txt_words.add(s.split("\t", 1)[0].strip().lower())

    # 3. Load ecdict + WordNet relations for target new words
    target_set = set(STAR_NEW_WORDS) | set(DUAL_NEW_WORDS)
    ec_rows: dict[str, dict[str, str]] = {}
    with open(SCRATCH / "ecdict.csv", "r", encoding="utf-8", errors="replace") as f:
        for row in csv.DictReader(f):
            wl = (row.get("word") or "").strip().lower()
            if wl in target_set:
                ec_rows[wl] = row

    wn_rel = json.loads((SCRATCH / "wordnet_cet6_relations.json").read_text(encoding="utf-8"))
    wn_rel_map = wn_rel.get("relations") or wn_rel
    wn_extra = (json.loads((WORKSPACE / "scripts" / "wn_extra_synant.json").read_text(encoding="utf-8"))).get("relations") or {}

    # 4. Build 44 new CET-6 words
    new_words_out: list[dict[str, Any]] = []
    for hw in STAR_NEW_WORDS + DUAL_NEW_WORDS:
        cur = CURATED_NEW[hw]
        fr = full_map.get(hw) or {}
        ec = ec_rows.get(hw) or {}
        wn = wn_rel_map.get(hw) or {}
        we = wn_extra.get(hw) or {}

        ph_uk = clean_uk_phone(str(fr.get("英式音标") or ""))
        ph_ec = extract_ecdict_phone(ec)
        ph_main = ph_uk or ph_ec

        # Frequency rank from ecdict (smaller = more common)
        bnc_rank = 0
        for fk in ("bnc", "frq"):
            try:
                val = int(ec.get(fk) or 0)
                if val > 0:
                    bnc_rank = val
                    break
            except ValueError:
                pass

        # Derivatives & confusables from WordNet
        derivs = [d for d in (wn.get("derivatives") or []) if isinstance(d, str) and d.lower() != hw][:5]
        confs = [c for c in (wn.get("confusables") or []) if isinstance(c, str) and c.lower() != hw][:4]

        syns = list(dict.fromkeys((cur.get("synonyms") or []) + (we.get("synonyms") or [])))[:5]
        ants = list(dict.fromkeys((cur.get("antonyms") or []) + (we.get("antonyms") or [])))[:3]

        entry: dict[str, Any] = {
            "word": hw,
            "phonetic": ph_main,
            "phoneticUk": ph_uk,
            "phoneticUs": ph_ec if ph_ec and ph_ec != ph_uk else "",
            "pos": cur["pos"],
            "meaning": cur["meaning"],
            "part": "核心高频词根精编",
            "group": cur["group"],
            "root": cur["root"],
            "analysis_type": cur["analysis_type"],
            "analysis": cur["analysis"],
            "mnemonic_type": cur["analysis_type"],
            "mnemonicAlt": "",
            "examLevel": "cet6",
            "sourceTag": "cet_ref_merged",
            "freq": bnc_rank,
            "isUnexpected": hw in {"given", "odds", "strand", "toll"},
            "isBasic": False,
            "stressSyllables": cur.get("stressSyllables", ""),
            "derivatives": derivs,
            "confusables": confs,
            "paraphraseGroup": "",
            "writingUpgrade": "",
            "register": "formal" if hw in {"stipulate", "amass", "authorize", "memorandum", "beverage", "cornerstone", "preclude"} else "",
            "examRefs": [],
            "synonyms": syns,
            "antonyms": ants,
            "collocation": cur.get("collocation", ""),
            "sentenceEn": "",
            "sentenceCn": "",
        }
        new_words_out.append(entry)

    # 5. Build cet_meta mapping for ALL matched words (incl. UK/US alternate spellings!)
    cet_meta: dict[str, dict[str, Any]] = {}
    def _ensure(k: str) -> dict[str, Any]:
        return cet_meta.setdefault(k, {})

    for wl, r in full_map.items():
        meta: dict[str, Any] = {}
        try:
            cf = int(r.get("词频") or 0)
        except ValueError:
            cf = 0
        if cf > 0:
            meta["cetFreq"] = cf
        cefr = r.get("CEFR等级")
        if cefr in {"A1", "A2", "B1", "B2", "C1", "C2"}:
            meta["cefr"] = cefr
        if r.get("六级"):
            meta["isCet6Core"] = True
        if r.get("学术词汇"):
            meta["isAcademic"] = True
        if r.get("高级词汇"):
            meta["isAdvanced"] = True
        if wl in ref_txt_words:
            meta["inRefTxt"] = True
        if meta:
            cet_meta[wl] = meta
        # Also propagate to alternate spellings (e.g. rigor <-> rigour, distill <-> distil)
        alt = r.get("其他拼写")
        if alt and isinstance(alt, str):
            for p in re.split(r"[;,/，；\s]+", alt):
                al = p.strip().lower()
                if al and al != wl and re.match(r"^[a-z\-]+$", al):
                    am = dict(meta)
                    am["altOf"] = wl
                    cet_meta.setdefault(al, am)

    # Ensure well-known UK/US variant pairs propagate cet_meta cleanly
    variant_pairs = [
        ("distill", "distil"), ("esthetic", "aesthetic"), ("favor", "favour"),
        ("flavor", "flavour"), ("glamor", "glamour"), ("neighborhood", "neighbourhood"),
        ("offence", "offense"), ("paralyse", "paralyze"), ("practice", "practise"),
        ("rigor", "rigour"), ("willful", "wilful"),
    ]
    for a, b in variant_pairs:
        if a in cet_meta and b not in cet_meta:
            am = dict(cet_meta[a])
            am["altOf"] = a
            cet_meta[b] = am
        elif b in cet_meta and a not in cet_meta:
            am = dict(cet_meta[b])
            am["altOf"] = b
            cet_meta[a] = am

    # Also mark words present ONLY in ref_txt
    for wl in ref_txt_words:
        if wl not in cet_meta:
            cet_meta[wl] = {"inRefTxt": True}

    patch = {
        "meta": {
            "sources": ["cet_full_list.json", "4 六级-乱序.txt"],
            "new_cet6_count": len(new_words_out),
            "star_core_new": len(STAR_NEW_WORDS),
            "dual_verified_new": len(DUAL_NEW_WORDS),
            "cet_meta_entries": len(cet_meta),
        },
        "new_cet6_words": new_words_out,
        "cet_meta": cet_meta,
    }
    OUT_PATCH.write_text(json.dumps(patch, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_PATCH}: new_words={len(new_words_out)}, cet_meta={len(cet_meta)}")

    # 6. Merge backup 17 fixes + curated OCR meaning fixes into scripts/deboilerplate_patch.json
    db = json.loads(DEBOIL_PATCH.read_text(encoding="utf-8"))
    bak = json.loads(BACKUP_DEBOIL.read_text(encoding="utf-8")) if BACKUP_DEBOIL.exists() else {}

    mf = db.setdefault("meaning_fixes", {})
    au = db.setdefault("analysis_upgrades", {})
    gr = db.setdefault("group_root_fixes", {})

    added_bak = 0
    for k, v in (bak.get("meaning_fixes") or {}).items():
        if k not in mf:
            mf[k] = v
            added_bak += 1
    for k, v in (bak.get("analysis_upgrades") or {}).items():
        if k not in au:
            au[k] = v
            added_bak += 1
    for k, v in (bak.get("group_root_fixes") or {}).items():
        if k not in gr:
            gr[k] = v
            added_bak += 1

    # Curated OCR meaning fixes take precedence over rough older strings where clearly better
    added_ocr = 0
    updated_ocr = 0
    for k, v in CURATED_OCR_MEANING_FIXES.items():
        if k not in mf:
            mf[k] = v
            added_ocr += 1
        elif mf[k] != v:
            # Keep backup's very specific curated meaning fixes for steal/streak/tan/trek/reshuffle/oriental/divine/malicious/preset
            if k not in {"steal", "streak", "tan", "trek", "reshuffle", "oriental", "divine", "malicious", "preset", "coup", "distil", "fertilize", "automate"}:
                mf[k] = v
                updated_ocr += 1
    DEBOIL_PATCH.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Merged into {DEBOIL_PATCH}: from_backup={added_bak}, ocr_added={added_ocr}, ocr_updated={updated_ocr}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
