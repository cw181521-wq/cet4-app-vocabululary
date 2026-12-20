#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate compact, reproducible scripts/crosscheck_fixes_data.json from the
one-time etymology.csv cross-check audit so enrich_wordbanks.py remains
fast, deterministic, and independent of the 456 MB CSV.
"""
from __future__ import annotations

import json
import pathlib

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
OUT = WORKSPACE / "scripts" / "crosscheck_fixes_data.json"

# 1. Exact meaning / analysis OCR & merged-headword fixes
MEANING_FIXES: dict[str, str] = {
    "chancellor": "（英国）财政大臣；总理，大学校长",
    "clergy": "（总称）神职人员，牧师",
    "contrive": "谋划，策划；设计，设法做到",
    "dispatch": "派遣；发送；迅速处理；公文",
    "empty": "空的；空洞的；倒空；使成为空的",
    "intrinsically": "本质地，内在地，固有地",
    "lawyer": "律师，法学家",
    "less": "更少的；较少的；较少地",
    "parachute": "降落伞；跳伞；伞降，空投",
    "patronize": "表现出高人一等的姿态对待；光顾，资助",
    "ruler": "统治者；尺子，直尺",
    "sarcasm": "讽刺，挖苦，嘲笑",
    "simply": "简单地，朴素地；仅仅，简直",
    "small": "小的，少的，微小的",
    "static": "静止的，停滞的；静电",
    "string": "细绳，一串，弦",
    "sulfur": "硫，硫磺；硫磺色；用硫磺处理",
    "tyre": "轮胎；给…装轮胎",
    "vulgar": "粗俗的，庸俗的；平民，百姓",
    "wheel": "轮，车轮；旋转",
}

ANALYSIS_FIXES: dict[str, str] = {
    "contrive": "源自中古英语 contreven（经古法语 controver “构想/发现”） -> 谋划，策划，设计。",
    "desperate": "源自拉丁语 dēspērātus（de- 失去 + sperare 希望），经中古英语 desperate 进入英语 -> 不顾一切的，危急的。",
    "intricate": "源自拉丁语 intrīcātus（in- 进入 + tricae 纠缠），经中古英语 intricate 进入英语 -> 错综复杂的，难理解的。",
    "radium": "源自法语 radioactif（源自拉丁语 radius “射线”）+ -ium（元素后缀） -> 镭。",
    "scold": "源自古诺尔斯语 skald（诗人/讽刺者），经中古英语 scolde 进入英语 -> 责骂，训斥。",
    "tyre": "源自中古英语 tire（车轮外箍/装束） -> 轮胎；给…装轮胎。",
    "lawyer": "构词演变：law（法律）+ -yer（从事…者）-> 律师，法学家。",
    "ruler": "源自 rule（统治/规则）+ -er（人/器具）-> 统治者；尺子，直尺。",
    "simply": "构词演变：simple（简单的）+ -ly（副词后缀）-> 简单地，朴素地。",
    "small": "源自古英语 smæl（细小的，狭窄的），非拉丁词根（按义关联 min/mini 群） -> 小的，少的。",
    "string": "源自古英语 streng（绳索，弦），与拉丁 strict/strain 同源（PIE *streyg- “拉紧”） -> 细绳，一串，弦。",
    "wheel": "源自古英语 hwēol（轮子，与希腊语 kyklos “圆环”同源，非拉丁 rot 词根） -> 轮，车轮。",
    "empty": "源自古英语 ǣmettig（空闲的，空的，非拉丁 vac 词根；按义关联 vac/van 群） -> 空的；空洞的；倒空。",
}

# 2. High-value Wiktionary-verified cognates moved from 未归族 into existing root families
CURATED_COGNATE_GROUPS: dict[str, dict[str, str]] = {
    "artifact": {
        "group": "【02. fac / fact / fect / fic / ficient 做/制作/产生】",
        "root": "fac / fact",
        "analysis": "构词演变：拉丁语 ars/arti-（技艺）+ factum（制造，源自 fac/fact “做”）-> 人工制品，手工艺品。",
        "analysis_type": "构词",
    },
    "deed": {
        "group": "【02. fac / fact / fect / fic / ficient 做/制作/产生】",
        "root": "fac / fact",
        "analysis": "源自古英语 dǣd（行为，源自 PIE *dʰeh₁- “放置/做”，与 do、拉丁语 fac- 同源） -> 行为，事迹，契约。",
        "analysis_type": "词源",
    },
    "duke": {
        "group": "【11. duc / duct 引导/带领/带来】",
        "root": "duc / duct",
        "analysis": "源自拉丁语 dux/ducis（领导者，与 duc/duct “引导”同源），经古法语 duc 进入英语 -> 公爵，君主。",
        "analysis_type": "词源",
    },
    "envious": {
        "group": "【09. vid / vis / view 看/看见/视线】",
        "root": "vid / vis",
        "analysis": "源自拉丁语 invidiōsus（in- 对… + vidēre “看”，即“斜眼嫉视”），经古法语 envios 进入英语 -> 嫉妒的，羡慕的。",
        "analysis_type": "构词",
    },
    "envisage": {
        "group": "【09. vid / vis / view 看/看见/视线】",
        "root": "vid / vis",
        "analysis": "构词演变：en-（使/进入）+ visage（面容，源自拉丁语 vidēre/visus “看”）-> 设想，展望。",
        "analysis_type": "构词",
    },
    "idol": {
        "group": "【09. vid / vis / view 看/看见/视线】",
        "root": "vid / vis",
        "analysis": "源自古希腊语 eidōlon（影像/神像，源自 PIE *weyd- “看见”，与 vid/vis 同源） -> 偶像，神像。",
        "analysis_type": "词源",
    },
    "avenge": {
        "group": "【10. dic / dict 说/指示/断定/宣称】",
        "root": "dic / dict",
        "analysis": "源自古法语 avengier（追溯至拉丁语 vindicāre = vim 力量 + dīcere “宣判/主张”，与 dic/dict 同源） -> 为…报仇。",
        "analysis_type": "词源",
    },
    "vengeance": {
        "group": "【10. dic / dict 说/指示/断定/宣称】",
        "root": "dic / dict",
        "analysis": "源自古法语 vengeance（源自拉丁语 vindicāre “伸张/惩处”，内含 dic/dict “宣判”） -> 复仇，报复。",
        "analysis_type": "词源",
    },
    "sedentary": {
        "group": "【19. sed / sid / sess 坐/停留/安置/沉淀】",
        "root": "sed / sid / sess",
        "analysis": "源自拉丁语 sedentārius（源自 sedēre “坐”，与 sed/sid/sess 同源） -> 久坐的，定居的。",
        "analysis_type": "构词",
    },
    "siege": {
        "group": "【19. sed / sid / sess 坐/停留/安置/沉淀】",
        "root": "sed / sid / sess",
        "analysis": "源自古法语 siege（原义“坐/围坐阵地”，源自拉丁语 sedēre “坐”） -> 围攻，包围。",
        "analysis_type": "词源",
    },
    "besiege": {
        "group": "【19. sed / sid / sess 坐/停留/安置/沉淀】",
        "root": "sed / sid / sess",
        "analysis": "构词演变：be-（围绕/处于）+ siege（围攻，源自拉丁语 sedēre “坐”）-> 围攻，包围。",
        "analysis_type": "构词",
    },
    "genre": {
        "group": "【13. gen / gener / gent 出生/产生/种类/高贵】",
        "root": "gen / gener / gent",
        "analysis": "借自法语 genre（类别/体裁，源自拉丁语 genus/generis “出生，种类”） -> 体裁，类型，流派。",
        "analysis_type": "词源",
    },
    "nation": {
        "group": "【13. gen / gener / gent 出生/产生/种类/高贵】",
        "root": "gen / gener / gent",
        "analysis": "源自拉丁语 nātiō（出生/族群，源自 PIE *ǵenh₁- “生育”，与 gen 同源），经古法语 nacion 进入英语 -> 国家，民族。",
        "analysis_type": "词源",
    },
    "native": {
        "group": "【13. gen / gener / gent 出生/产生/种类/高贵】",
        "root": "gen / gener / gent",
        "analysis": "源自拉丁语 nātīvus（天生的，源自 PIE *ǵenh₁- “生育”，与 gen 同源） -> 本土的，本地人，天生的。",
        "analysis_type": "词源",
    },
    "renaissance": {
        "group": "【13. gen / gener / gent 出生/产生/种类/高贵】",
        "root": "gen / gener / gent",
        "analysis": "借自法语 renaissance（re- 再 + naître 出生，与 gen 同源 PIE *ǵenh₁-） -> 文艺复兴，新生，复兴。",
        "analysis_type": "构词",
    },
    "add": {
        "group": "【55. don / dot / dow 赠送/给予】",
        "root": "don / dot / dow",
        "analysis": "源自拉丁语 addere（ad- 向 + dare “给予”，与 don 同源 PIE *deh₃-） -> 添加，增加。",
        "analysis_type": "词源",
    },
    "datum": {
        "group": "【55. don / dot / dow 赠送/给予】",
        "root": "don / dot / dow",
        "analysis": "借自拉丁语 datum（“所给予的事实/已知数”，dare “给予”的过去分词，与 don 同源） -> 数据，资料（复数 data）。",
        "analysis_type": "词源",
    },
    "editor": {
        "group": "【55. don / dot / dow 赠送/给予】",
        "root": "don / dot / dow",
        "analysis": "源自拉丁语 ēditor（ē- 向外 + dare “给出/发行”，即“发布者”，与 don 同源） -> 编辑，主编。",
        "analysis_type": "构词",
    },
    "tradition": {
        "group": "【55. don / dot / dow 赠送/给予】",
        "root": "don / dot / dow",
        "analysis": "源自拉丁语 trāditiō（trā- 越过 + dare “交付/给予”，即“代代相传”，与 don 同源） -> 传统，惯例。",
        "analysis_type": "构词",
    },
    "treason": {
        "group": "【55. don / dot / dow 赠送/给予】",
        "root": "don / dot / dow",
        "analysis": "源自拉丁语 trāditiō（“把…交出去/出卖”，与 tradition 同源，含 dare “给予”） -> 叛国罪，背叛。",
        "analysis_type": "词源",
    },
    "abort": {
        "group": "【ori 升起/开始】",
        "root": "ori",
        "analysis": "源自拉丁语 aborīrī（ab- 偏离 + orīrī “升起/出生”，即“未能降生”） -> 流产，中止，夭折。",
        "analysis_type": "构词",
    },
    "metaphor": {
        "group": "【23. fer / phor 运载/带来/承受】",
        "root": "fer / phor",
        "analysis": "源自古希腊语 metaphorá（meta- 越过/转移 + pher-/phor- “携带”，即“义项迁移”） -> 隐喻，暗喻。",
        "analysis_type": "构词",
    },
    "ensue": {
        "group": "【30. sequ / secut 跟随/伴随】",
        "root": "sequ / secut",
        "analysis": "源自古法语 ensivre（en- +拉丁语 sequī “跟随”，与 sequ/secut 同源） -> 继而发生，随后出现。",
        "analysis_type": "词源",
    },
    "suite": {
        "group": "【30. sequ / secut 跟随/伴随】",
        "root": "sequ / secut",
        "analysis": "借自法语 suite（“随从/一套相连之物”，源自拉丁语 sequī “跟随”） -> 套房，套件，组曲。",
        "analysis_type": "词源",
    },
    "lieutenant": {
        "group": "【20. ten / tain / tin 握/持/容纳/保持】",
        "root": "ten / tain / tin",
        "analysis": "源自法语 lieutenant（lieu 位置 + tenant 握有/持有，源自拉丁语 tenēre） -> 中尉，副职，副手。",
        "analysis_type": "构词",
    },
    "tenure": {
        "group": "【20. ten / tain / tin 握/持/容纳/保持】",
        "root": "ten / tain / tin",
        "analysis": "源自古法语 tenure（源自拉丁语 tenēre “握住/持有”，与 ten/tain/tin 同源） -> 任期，终身职位，占有权。",
        "analysis_type": "词源",
    },
    "elegant": {
        "group": "【leg / lect 读/说/收集】",
        "root": "leg / lect",
        "analysis": "源自拉丁语 ēlegāns（ē- 出 + legere “挑选”，即“精挑细选的”） -> 优雅的，精致的。",
        "analysis_type": "构词",
    },
    "elite": {
        "group": "【leg / lect 读/说/收集】",
        "root": "leg / lect",
        "analysis": "借自法语 élite（源自拉丁语 ēligere “选拔/挑出”，与 leg/lect 同源） -> 精英，精锐。",
        "analysis_type": "词源",
    },
    "poise": {
        "group": "【33. pend / pens 悬挂/称重/付出/依赖】",
        "root": "pend / pens",
        "analysis": "源自古法语 peser（称重，源自拉丁语 pēnsāre，与 pend/pens 同源） -> 镇定，仪态，保持平衡。",
        "analysis_type": "词源",
    },
    "ponder": {
        "group": "【33. pend / pens 悬挂/称重/付出/依赖】",
        "root": "pend / pens",
        "analysis": "源自拉丁语 ponderāre（权衡重量，源自 pondus “重量”，与 pend/pens 同源） -> 沉思，仔细考虑。",
        "analysis_type": "词源",
    },
    "stress": {
        "group": "【79. strict / strain / string 拉紧/紧缚】",
        "root": "strict / strain / string",
        "analysis": "截短自 distress（源自拉丁语 distringere “拉紧/约束”，与 strict/strain 同源） -> 压力，强调，重音。",
        "analysis_type": "词源",
    },
    "skeptic": {
        "group": "【08. spec / spect / spic 看/查验/审视】",
        "root": "spec / spect / spic",
        "analysis": "源自古希腊语 skeptikós（“审视/怀疑考察的”，PIE *speḱ- “看”，与 spec 同源） -> 怀疑论者，持怀疑态度的人。",
        "analysis_type": "词源",
    },
}

# 3. Native Germanic/Old Norse words whose old `analysis` falsely cited a Latin root
#    (keep `group` for semantic navigation, replace `analysis` with honest origin + note).
GERMANIC_HONEST_ORIGIN_FIXES: dict[str, dict[str, str]] = {
    "another": {"analysis": "合成词：an（一个）+ other（另一个，古英语 ōþer；非拉丁词根 alter） -> 再一个的，另一个。", "analysis_type": "复合"},
    "begin": {"analysis": "源自古英语 beginnan（原义“切入/开始”，非拉丁词根 ori；按义关联 ori 群） -> 开始，着手。", "analysis_type": "词源"},
    "beginning": {"analysis": "构词演变：begin（开始，古英语 beginnan）+ -ing（名词后缀） -> 开端，开始。", "analysis_type": "派生"},
    "bestow": {"analysis": "构词演变：be-（使/置于）+ stow（古英语 stōw “场所/放置”，非拉丁 tribut） -> 赠与，授予。", "analysis_type": "构词"},
    "care": {"analysis": "源自古英语 caru/cearu（忧虑/照料，非拉丁 cur；按义关联 cur 群） -> 关心，照料，介意。", "analysis_type": "词源"},
    "daylight": {"analysis": "合成词：day（白天）+ light（光线，古英语 lēoht；按义关联 light/luc 群） -> 日光，白昼。", "analysis_type": "复合"},
    "do": {"analysis": "源自古英语 dōn（做/放置，PIE *dʰeh₁-；与拉丁语 fac- 语义与远源相通） -> 做，从事。", "analysis_type": "词源"},
    "ear": {"analysis": "源自古英语 ēare（耳朵，PIE *h₂ows-；非拉丁 audi，按义关联 audi 群） -> 耳朵，倾听。", "analysis_type": "词源"},
    "else": {"analysis": "源自古英语 elles（“其他的”，与拉丁 alter 非同源词根，按义关联） -> 其他的，别的。", "analysis_type": "词源"},
    "follow": {"analysis": "源自古英语 folgian（跟随，非拉丁 sequ；按义关联 sequ 群） -> 跟随，接着。", "analysis_type": "词源"},
    "former": {"analysis": "源自古英语 forma（最初的，非拉丁 form “形状”） -> 以前的，前任的。", "analysis_type": "词源"},
    "have": {"analysis": "源自古英语 habban（持有，非拉丁 cap；与拉丁 habēre 音形巧合非同源） -> 拥有，持有。", "analysis_type": "词源"},
    "hawk": {"analysis": "源自古英语 hafoc（鹰，原始日耳曼语 *habukaz，非拉丁 cap） -> 鹰，隼。", "analysis_type": "词源"},
    "head": {"analysis": "源自古英语 hēafod（头，与拉丁 caput 同属远源 PIE *kaput-） -> 头，首端，率领。", "analysis_type": "词源"},
    "heavy": {"analysis": "源自古英语 hefig（“难以举起的”，与 heave 同源，非拉丁 cap） -> 沉重的，剧烈的。", "analysis_type": "词源"},
    "hold": {"analysis": "源自古英语 healdan（握住/守卫，非拉丁 habit/hibit；按义关联） -> 握住，保有，容纳。", "analysis_type": "词源"},
    "input": {"analysis": "合成词：in（向内）+ put（放置，古英语 pūtian；非拉丁 pon/pos） -> 输入，投入。", "analysis_type": "复合"},
    "keep": {"analysis": "源自古英语 cēpan（照看/保留，非拉丁 serv；按义关联 serv 群） -> 保持，保留，坚持。", "analysis_type": "词源"},
    "law": {"analysis": "借自古诺尔斯语 *lagu（“放置下来的规矩”，与 lay 同源，非拉丁 jur） -> 法律，法则。", "analysis_type": "词源"},
    "leader": {"analysis": "构词演变：lead（引导，古英语 lǣdan）+ -er（人；非拉丁 duc） -> 领袖，领导人。", "analysis_type": "派生"},
    "least": {"analysis": "源自古英语 lǣst（lǣs “更少”的最高级，非拉丁 min） -> 最少，最小。", "analysis_type": "词源"},
    "less": {"analysis": "源自古英语 lǣssa（更少的，非拉丁 min；按义关联 min 群） -> 更少的，较少地。", "analysis_type": "词源"},
    "like": {"analysis": "源自古英语 līc（“同一形态/相似”，非拉丁 simil；按义关联 simil 群） -> 像…一样；喜欢。", "analysis_type": "词源"},
    "little": {"analysis": "源自古英语 lȳtel（小的，非拉丁 min；按义关联 min 群） -> 小的，少量的。", "analysis_type": "词源"},
    "look": {"analysis": "源自古英语 lōcian（看/注视，非拉丁 spec；按义关联 spec 群） -> 看，显得，看起来。", "analysis_type": "词源"},
    "make": {"analysis": "源自古英语 macian（制作/塑造，非拉丁 fac；按义关联 fac 群） -> 制造，使成为。", "analysis_type": "词源"},
    "meantime": {"analysis": "合成词：mean（中间，源自古法语 meien）+ time（时间） -> 其间，同时。", "analysis_type": "复合"},
    "other": {"analysis": "源自古英语 ōþer（另一个，非拉丁 alter；按义关联 alter 群） -> 其他的，另一。", "analysis_type": "词源"},
    "rainbow": {"analysis": "合成词：rain（雨）+ bow（弓/弧形，古英语 boga；非拉丁 lig） -> 彩虹。", "analysis_type": "复合"},
    "read": {"analysis": "源自古英语 rǣdan（解释/阅读，原义“推测/解读”，非拉丁 leg） -> 阅读，读懂。", "analysis_type": "词源"},
    "reading": {"analysis": "构词演变：read（阅读，古英语 rǣdan）+ -ing（行为/读物） -> 阅读，读物。", "analysis_type": "派生"},
    "saw": {"analysis": "源自古英语 sagu（锯子，原始日耳曼语 *sagō，与拉丁 secāre “切”同源） -> 锯子；锯开。", "analysis_type": "词源"},
    "shear": {"analysis": "源自古英语 scieran（裁剪，PIE *(s)ker- “切”，非拉丁 sect） -> 剪，修剪。", "analysis_type": "词源"},
    "sink": {"analysis": "源自古英语 sincan（下沉，非拉丁 merg；按义关联 merg 群） -> 下沉，沉没。", "analysis_type": "词源"},
    "stab": {"analysis": "源自中古英语 stabbe（可能源自古英语相关刺击词，非拉丁 sta） -> 刺，戳。", "analysis_type": "词源"},
    "staff": {"analysis": "源自古英语 stæf（棍棒/支柱，引申为“支撑机构的人员”，非拉丁 sta） -> 全体职员；手杖。", "analysis_type": "词源"},
    "stalk": {"analysis": "源自古英语 stealc（茎干/潜行，非拉丁 sta；按义关联） -> 跟踪，潜近；茎。", "analysis_type": "词源"},
    "stir": {"analysis": "源自古英语 styrian（搅动/移动，非拉丁 turb；按义关联 turb 群） -> 搅拌，搅动，激起。", "analysis_type": "词源"},
    "stitch": {"analysis": "源自古英语 stice（刺痛/一针，与 stick 同源，非拉丁 sta） -> 一针，缝合；刺痛。", "analysis_type": "词源"},
    "strength": {"analysis": "源自古英语 strengþu（strong “强壮”的名词化，非拉丁 val/fort） -> 力量，力气，优势。", "analysis_type": "派生"},
    "take": {"analysis": "借自古诺尔斯语 taka（抓取/拿取，非拉丁 cap；按义关联 cap 群） -> 拿，取，花费。", "analysis_type": "词源"},
    "thank": {"analysis": "源自古英语 þanc（感谢/善意，与 think 同源，非拉丁 grat） -> 谢谢，感谢。", "analysis_type": "词源"},
    "threshold": {"analysis": "源自古英语 þerscold（踩踏/脱粒的门槛，非拉丁 habit） -> 门槛，开端，阈值。", "analysis_type": "词源"},
    "twilight": {"analysis": "合成词：twi-（双/二，古英语）+ light（光线，即昼夜交替的微光） -> 暮光，黎明，黄昏。", "analysis_type": "复合"},
    "uphold": {"analysis": "合成词：up（向上）+ hold（握住/支撑，古英语 healdan） -> 支持，维护，维持。", "analysis_type": "复合"},
    "wedding": {"analysis": "源自古英语 weddung（订婚/誓约，来自 wed “许诺”，非拉丁 gage） -> 婚礼。", "analysis_type": "词源"},
    "withhold": {"analysis": "合成词：with-（向后/反对，古英语）+ hold（握住/保留） -> 扣留，拒绝给予，隐瞒。", "analysis_type": "复合"},
}

def main() -> int:
    payload = {
        "meaning_fixes": MEANING_FIXES,
        "analysis_fixes": ANALYSIS_FIXES,
        "curated_cognate_groups": CURATED_COGNATE_GROUPS,
        "germanic_honest_origin_fixes": GERMANIC_HONEST_ORIGIN_FIXES,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"[crosscheck] Wrote {OUT} | meaning_fixes={len(MEANING_FIXES)}, "
        f"analysis_fixes={len(ANALYSIS_FIXES)}, cognates={len(CURATED_COGNATE_GROUPS)}, "
        f"germanic={len(GERMANIC_HONEST_ORIGIN_FIXES)}"
    )
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
