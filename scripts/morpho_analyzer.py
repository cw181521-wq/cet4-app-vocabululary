#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Conservative morphological derivation & CET-4 boilerplate etymology fixes.

Exports:
  - BOILERPLATE_PHRASE
  - CET4_BOILERPLATE_FIXES (47 verified etymology/onomatopoeia/extension entries)
  - analyze_word(word, meaning, pos, known_words, root_hint="") -> dict | None

Design principle: 宁缺毋滥 (zero fake roots, zero homophones, zero folk etymology).
"""
from __future__ import annotations

import re
from typing import Any

BOILERPLATE_PHRASE = "由原始生活画面逐步沉淀出抽象稳定的核心语义"

# ==============================================================================
# 1. All 47 CET-4 boilerplate entries rewritten with real etymology / origins
# ==============================================================================
CET4_BOILERPLATE_FIXES: dict[str, dict[str, str]] = {
    "average": {
        "analysis_type": "词源",
        "analysis": (
            "源自古法语 avarie（追溯至阿拉伯语 'awār“货物受损”），"
            "原指海运货物受损后由各货主按比例共同分摊的海损费用，"
            "后引申为按比例均摊计算出的数值 -> 平均数；平均的；均分。"
        ),
    },
    "triumph": {
        "analysis_type": "词源",
        "analysis": (
            "源自拉丁语 triumphus（经古法语 triumphe 进入英语，可能经伊特鲁里亚语借自希腊语 "
            "thriambos“酒神颂歌”），原指古罗马统帅战胜归来入城接受欢呼的凯旋仪式 "
            "-> 胜利，凯旋；获得巨大成功。"
        ),
    },
    "fancy": {
        "analysis_type": "词源",
        "analysis": (
            "由 fantasy（幻想，源自希腊语 phantasia“显现、想象”）经中古英语缩略演变而来，"
            "早期指想象力与奇思妙想，后引申出“喜爱、别致精巧、昂贵华丽”等义 "
            "-> 想象力；喜好；昂贵的，别致的；想要。"
        ),
    },
    "bug": {
        "analysis_type": "词源",
        "analysis": (
            "本义“虫子”词源尚无定论（可能关联中古英语 bugge“怪物、妖怪”）；"
            "19 世纪起工程界用其指代机器或电路的故障隐患（早于 1947 年继电器飞蛾轶事），"
            "后在计算机领域专指程序漏洞 -> 虫子；程序隐患漏洞；窃听器；打扰。"
        ),
    },
    "dash": {
        "analysis_type": "拟声",
        "analysis": (
            "源自中古英语动词 dasshen，模拟物体猛然撞击、拍打时的急促声响（具拟声与音义象征色彩），"
            "后引申为猛冲、猛击以及一笔划过的标点符号 -> 猛冲，飞奔；猛击；破折号。"
        ),
    },
    "tap": {
        "analysis_type": "拟声",
        "analysis": (
            "同形两源：① 作“轻叩、轻拍”时为拟声词，模拟指节轻击硬面的短促声响；"
            "② 作“水龙头、塞子”时源自古英语 tæppa（木桶塞子），开启塞口取液引申出“开发、利用（资源）” "
            "-> 轻叩，轻拍；水龙头；开发，利用。"
        ),
    },
    "volcano": {
        "analysis_type": "词源",
        "analysis": (
            "源自意大利语 vulcano，溯源至拉丁语 Vulcanus（古罗马火神与锻造之神沃尔坎），"
            "古人认为埃特纳山等喷火之地是火神的地下锻造炉，故以此得名 -> 火山。"
        ),
    },
    "magnetic": {
        "analysis_type": "构词",
        "analysis": (
            "magnet-（天然磁石，溯至希腊语 Magnētis lithos“小亚细亚玛格尼西亚所产之石”）+ "
            "-ic（形容词后缀）-> 磁性的，有磁力的；有强烈吸引力的。"
        ),
    },
    "palace": {
        "analysis_type": "词源",
        "analysis": (
            "源自古法语 palais，溯源至拉丁语 Palatium，原指古罗马七丘之一的帕拉蒂尼山（Mons Palatinus），"
            "奥古斯都等罗马皇帝在此修建皇宫，后泛指王宫及宏伟殿堂 -> 王宫，皇宫；富丽堂皇的宏伟殿堂。"
        ),
    },
    "alarm": {
        "analysis_type": "词源",
        "analysis": (
            "源自古法语 alarme，借自意大利语战斗号令 all'arme!（alle arme“拿起武器！”），"
            "原指敌袭时拉响的备战警报呼喊，后引申为惊慌与报警装置 -> 警报；惊慌；报警。"
        ),
    },
    "lump": {
        "analysis_type": "词源",
        "analysis": (
            "源自中古英语 lumpe（可能借自斯堪的纳维亚语或低地德语同源词，本义“粗糙不规则的厚块”），"
            "后引申出肿块、归并在一起及勉强忍受 -> 小块，硬块；肿块；归并；勉强忍受。"
        ),
    },
    "panic": {
        "analysis_type": "词源",
        "analysis": (
            "源自希腊语 panikon（经法语 panique 进入英语），本义“与山林牧神潘（Pan）有关的”；"
            "古希腊人相信牧神潘会在旷野突发异响惊扰人与兽群，后专指突发性的集体恐慌 "
            "-> 恐慌，惊慌失措；使恐慌失措。"
        ),
    },
    "hygiene": {
        "analysis_type": "词源",
        "analysis": (
            "源自法语 hygiène，溯源至希腊语 hygieinē (technē)“保持健康之术”，"
            "来自形容词 hygiēs（健康的），与古希腊健康女神许癸厄亚（Hygieia）同源 "
            "-> 卫生，卫生学；保健学。"
        ),
    },
    "fury": {
        "analysis_type": "词源",
        "analysis": (
            "源自拉丁语 furia（狂怒、疯狂，动词 furere“发狂”），古罗马神话中复数 Furiae "
            "指追罚罪人的复仇三女神 -> 暴怒，狂怒；狂暴。"
        ),
    },
    "lag": {
        "analysis_type": "词源",
        "analysis": (
            "16 世纪起见于英语，词源不完全确定（可能与中古英语方言 lag“落后的、最后的”"
            "及斯堪的纳维亚语同源词有关），原指行动拖沓掉队 -> 落后，滞后于；间隔，滞后时间。"
        ),
    },
    "pat": {
        "analysis_type": "拟声",
        "analysis": (
            "14 世纪拟声/音义象征词，模拟手掌轻拍软面或物体轻落时发出的轻微声响；"
            "名词“小块（如黄油块）”源于拍平塑形的小团，形容词“恰好的、脱口而出的”属后续引申 "
            "-> 轻拍，抚摩；小块；恰好的。"
        ),
    },
    "rip": {
        "analysis_type": "词源",
        "analysis": (
            "15 世纪后期见于英语，词源尚无定论（倾向关联低地德语或弗里西亚语中表示“猛拉、划开”的同源动词，"
            "兼具短促爆破的音义象征色彩）-> 猛撕，扯开撕裂；强行扯下；裂口，裂缝。"
        ),
    },
    "scream": {
        "analysis_type": "拟声",
        "analysis": (
            "源自中古英语 scremen（可能与古挪威语 skræma“惊吓”及日耳曼语发声词根同源），"
            "以清擦音组合模拟骤然迸发的尖锐高喊 -> 尖叫，发出一声声刺耳惨叫；呼啸；尖叫声。"
        ),
    },
    "shiver": {
        "analysis_type": "词源",
        "analysis": (
            "源自中古英语 chiveren / shiveren（13 世纪，本义“颤抖、打冷战”，早期多作 chiver，"
            "兼具语音颤动感），指因严寒或惊惧引发的身体细碎抖动 -> 打颤，发抖，战栗；冷颤。"
        ),
    },
    "slap": {
        "analysis_type": "拟声",
        "analysis": (
            "17 世纪见于英语（可能借自低地德语 slapp 或直接拟声），"
            "模拟摊开的手掌击中皮肤或桌面时发出的清脆“啪”声 -> 巴掌拍打，猛击；拍打声，耳光。"
        ),
    },
    "stale": {
        "analysis_type": "词源",
        "analysis": (
            "源自中古英语 stale（学界多认为关联古法语 estale“站立静置”或古挪威语同源词，"
            "溯至印欧语根 stā-“站立”），原指酒液久置失味，后引申为食物变硬不鲜、观念陈腐与人感到倦怠 "
            "-> 不新鲜的，发硬变味的；倦怠厌倦的。"
        ),
    },
    "whistle": {
        "analysis_type": "拟声",
        "analysis": (
            "源自古英语 hwistlian（“吹口哨、发出嘶鸣”），典型拟声词，"
            "模拟气流急促穿过收紧双唇或狭窄气孔时的尖锐声响 -> 口哨，哨子；汽笛声；吹口哨，鸣笛。"
        ),
    },
    "bang": {
        "analysis_type": "拟声",
        "analysis": (
            "16 世纪见于英语（可能借自古挪威语 banga“敲打、捶击”或直接拟声），"
            "模拟重物猛烈撞击、摔门或枪炮响动时的“砰”然巨响 -> 砰的一声巨响；猛烈撞击，猛摔。"
        ),
    },
    "boom": {
        "analysis_type": "拟声",
        "analysis": (
            "中古英语拟声词（类似荷兰语 bommen“击鼓发声”），模拟低沉绵长的隆隆轰鸣声；"
            "19 世纪后期美式英语中引申为经济、产值或人口的爆发式增长 -> 轰鸣；激增，繁荣昌盛；繁荣期。"
        ),
    },
    "crash": {
        "analysis_type": "拟声",
        "analysis": (
            "14 世纪中古英语拟声词，模拟器物剧烈撞击粉碎时的刺耳声响，"
            "现代英语引申至车辆碰撞、飞机坠毁、市场暴跌与系统崩溃 -> 碰撞，坠毁；暴跌；撞车。"
        ),
    },
    "gasp": {
        "analysis_type": "词源",
        "analysis": (
            "源自古挪威语 geispa（“打哈欠”），经中古英语 gaspen 演变而来，"
            "由张口深吸气的动作引申为震惊、痛苦或窒息时倒抽冷气 -> 倒抽一口冷气；大口喘气；喘息声。"
        ),
    },
    "hiss": {
        "analysis_type": "拟声",
        "analysis": (
            "源自中古英语 hissen（14 世纪末），典型拟声词，模拟蛇吐信或蒸汽自细缝喷出时的“嘶嘶”摩擦声，"
            "后引申为压低喉咙怒斥与发出嘘声喝倒彩 -> 发出嘶嘶声；厉声斥责；喝倒彩。"
        ),
    },
    "jerk": {
        "analysis_type": "词源",
        "analysis": (
            "16 世纪中叶见于英语，拼写变异自较早动词 yerk（“猛拉、甩动、抽打”），"
            "本义为突发而短促的扯拽或肌肉痉挛 -> 猛拉，猝然一扯；抽搐；肌肉抽动。"
        ),
    },
    "murmur": {
        "analysis_type": "拟声",
        "analysis": (
            "源自拉丁语 murmur（“低沉的嗡嗡声、潺潺声、低语”），经古法语 murmure 进入英语，"
            "以重叠音节模拟连续模糊的低声嘟囔或流水声，医学上指“心脏杂音” -> 小声低语，嘟囔；潺潺声；心脏杂音。"
        ),
    },
    "mutter": {
        "analysis_type": "拟声",
        "analysis": (
            "14 世纪中古英语拟声词（类似低地德语 mutteren），"
            "以低沉闭唇音模拟含糊不清的喃喃自语与小声抱怨 -> 喃喃自语，低声抱怨；咕哝声。"
        ),
    },
    "pant": {
        "analysis_type": "词源",
        "analysis": (
            "15 世纪源自古法语 pantoisier（“气喘吁吁、窒息”），"
            "多认为其经俗拉丁语溯至希腊语 phantasia（“梦魇压胸导致的喘息”），后引申为“热切渴望” "
            "-> 气喘吁吁，大口喘气；热切渴望；喘息声。"
        ),
    },
    "sigh": {
        "analysis_type": "拟声",
        "analysis": (
            "源自中古英语 sighen（溯至古英语 sīcan“叹息、抽咽”），属拟声词，"
            "模拟胸中长气缓缓呼出时轻柔绵长的叹息声 -> 叹气，叹息；轻鸣；叹息声。"
        ),
    },
    "sniff": {
        "analysis_type": "拟声",
        "analysis": (
            "14 世纪中古英语拟声词，模拟通过鼻腔短促吸气以辨别气味时的轻响，"
            "后引申为“嗅出、察觉”及轻蔑地嗤之以鼻 -> 抽动鼻子嗅，深吸气闻；嗅出；吸鼻声。"
        ),
    },
    "snore": {
        "analysis_type": "拟声",
        "analysis": (
            "源自中古英语 snoren（14 世纪），与 snort（喷鼻息）同源的拟声词，"
            "模拟睡眠中呼吸道随呼吸振动产生的低沉鼾声 -> 打鼾，打呼噜；鼾声。"
        ),
    },
    "sob": {
        "analysis_type": "拟声",
        "analysis": (
            "源自中古英语 sobben（12 世纪末），兼具拟声特征（可能关联古英语 seofian“哀叹”），"
            "模拟哭泣时因抽气断续而发出的短促抽噎声 -> 抽泣，啜泣，抽噎。"
        ),
    },
    "spit": {
        "analysis_type": "拟声",
        "analysis": (
            "源自古英语 spittan（日耳曼语族拟声词根，与 spew 同源，模仿向外喷吐气息与唾液的爆破音）"
            "-> 吐痰，吐出；唾液。"
        ),
    },
    "yell": {
        "analysis_type": "拟声",
        "analysis": (
            "源自古英语 giellan / gellan（“大叫、嚎叫、发出尖声”），属日耳曼语发声拟声动词（与 yowl 同源）"
            "-> 大叫，吼叫；呐喊喝彩；叫喊声。"
        ),
    },
    "quiz": {
        "analysis_type": "词源",
        "analysis": (
            "18 世纪后期出现于英语（早指“古怪滑稽的人”或“捉弄、嘲弄”，19 世纪美式英语发展出“盘问、小测验”义）；"
            "具体词源尚无定论（流传的“都柏林剧院老板一夜造词”已被词源学界认定为后世附会传说）"
            "-> 小测验，知识竞赛；盘问。"
        ),
    },
    "blizzard": {
        "analysis_type": "词源",
        "analysis": (
            "19 世纪美式英语新词，最早（约 1829 年）指猛烈的打击、齐射或痛击，"
            "1870 年代起在美国中西部用于指代伴随狂风的暴风雪（具体词源存疑，可能具拟声色彩）"
            "-> 暴风雪，大风雪。"
        ),
    },
    "ocean": {
        "analysis_type": "词源",
        "analysis": (
            "源自古法语 occean，溯源至拉丁语 oceanus 与希腊语 Ōkeanos（古希腊神话中环绕世界陆地的大洋神俄刻阿诺斯），"
            "与内海（sea）相对，指广阔大洋 -> 海洋，大海；洋。"
        ),
    },
    "typhoon": {
        "analysis_type": "词源",
        "analysis": (
            "近代借词，融合了两股来源：一是粤语“大风”（daai⁶ fung¹，早期音译作 touffon）；"
            "二是希腊语 typhōn（“旋风、风暴巨人”，经阿拉伯语 ṭūfān 传播并影响英文拼写），"
            "专指西北太平洋热带气旋 -> 台风。"
        ),
    },
    "street": {
        "analysis_type": "词源",
        "analysis": (
            "源自古英语 strǣt，早期借自晚期拉丁语 via strāta（“铺平石块的道路”，"
            "strāta 为 sternere“铺平”的过去分词），原指古罗马石砌大道，后泛指城镇街道 "
            "-> 街道，街道两旁建筑物。"
        ),
    },
    "bear": {
        "analysis_type": "词源",
        "analysis": (
            "实为两个同形异源古英语词：① 动词“忍受、承担、生育”源自古英语 beran（印欧语根 bher-“携带、运载”，"
            "与 birth、burden 及拉丁词根 fer- 同源）；② 名词“熊”源自古英语 bera（印欧语根 bher-“棕色”，"
            "意为“棕色的野兽”，与 brown 同源）-> 忍受；承担；生育；熊。"
        ),
    },
    "double": {
        "analysis_type": "词源",
        "analysis": (
            "源自古法语 doble，溯源至拉丁语 duplus（duo“二” + -plus“折叠/倍”，与 duplex 同源），"
            "核心意象为对折成两层 -> 两倍的；翻倍。"
        ),
    },
    "easy": {
        "analysis_type": "词源",
        "analysis": (
            "源自古法语 aisié（aisier“使舒适、使便利”的过去分词，与 ease 同源，"
            "进一步溯至拉丁语 adjacēns“紧邻在旁、触手可及”），由安逸便利引申为毫无阻碍 "
            "-> 容易的，简单的；舒适的。"
        ),
    },
    "element": {
        "analysis_type": "词源",
        "analysis": (
            "源自古法语 element，溯源至拉丁语 elementum（本义“构成事物的基本组分、字母或原理”，"
            "用以对译希腊哲学中的“元素”，拉丁语更早词源尚有争议）-> 要素，元素；成分。"
        ),
    },
    "hedge": {
        "analysis_type": "引申",
        "analysis": (
            "源自古英语 hecg（“树篱、灌木围栏”），原指用于界定与防护农田的密集灌木屏障，"
            "后引申为言语回避及金融领域反向建仓以抵消风险敞口 -> 对冲；套期保值。"
        ),
    },
}

# ==============================================================================
# 2. Strict Whitelists & Guardrails for Morphological Derivation
# ==============================================================================

# Words that must NEVER be split by Mode 1 or Mode 2 (opaque / native / deceptive)
OPAQUE_BLOCKLIST: set[str] = {
    "abide", "abundant", "about", "above", "abuse", "adult", "afraid", "again",
    "against", "agenda", "agony", "agree", "ahead", "alarm", "alias", "alibi",
    "alien", "alike", "alive", "allow", "ally", "alone", "along", "already",
    "alter", "always", "amaze", "amber", "amend", "among", "amount", "angel",
    "anger", "angle", "angry", "animal", "ankle", "annoy", "annual", "answer",
    "apart", "appeal", "appear", "apple", "apply", "april", "apron", "aroma",
    "arrow", "aside", "asset", "atlas", "attic", "audit", "august", "aunt",
    "author", "autumn", "avatar", "avoid", "await", "awake", "award", "aware",
    "awful", "awkward", "azure",
    "bacon", "badge", "baker", "balance", "banana", "bandit", "banish", "banner",
    "banter", "barrel", "barren", "barter", "basket", "batter", "battle", "beacon",
    "beaver", "become", "before", "behave", "behind", "behold", "belief", "belong",
    "better", "beyond", "bishop", "bitter", "blizzard", "blossom", "blunder",
    "border", "borrow", "bother", "bottle", "bottom", "boulder", "bracket",
    "branch", "breast", "breeze", "bridge", "bright", "broker", "bronze", "brother",
    "brutal", "bubble", "bucket", "budget", "buffer", "bullet", "bundle", "burden",
    "bureau", "butter", "button",
    "cabbage", "cabin", "cable", "cactus", "camera", "campus", "canal", "cancel",
    "cancer", "candle", "candy", "cannon", "canyon", "canvas", "carbon", "career",
    "carpet", "carrot", "castle", "casual", "cater", "cattle", "caution", "cavern",
    "cavity", "cease", "celery", "cellar", "cement", "censor", "census", "center",
    "centre", "cereal", "chance", "change", "chapel", "charge", "charity", "charter",
    "chatter", "cheese", "cherry", "choice", "choose", "chorus", "church", "cigar",
    "cinema", "circle", "circus", "citizen", "citrus", "clatter", "clever", "client",
    "climax", "clinic", "closet", "clover", "cluster", "cobble", "coffee", "collar",
    "column", "combat", "comedy", "comfort", "common", "compass", "complex", "comprise",
    "concert", "condemn", "confirm", "copper", "coral", "corner", "corpse", "cotton",
    "coupon", "couple", "course", "cousin", "cover", "cradle", "crater", "crease",
    "credit", "crevice", "cricket", "crimson", "crisis", "crispy", "critic", "crouch",
    "crucial", "crystal", "cuddle", "cunning", "cupboard", "curious", "cursor",
    "curtain", "cushion", "custom", "cutter", "cylinder",
    "dagger", "damage", "danger", "dazzle", "deadlock", "decade", "decimal",
    "decorate", "decree", "degree", "deity", "delay", "delete", "delicate", "delight",
    "deliver", "demand", "demon", "dental", "depart", "derby", "derive", "desert",
    "design", "desire", "detail", "device", "devise", "devote", "diaper", "diesel",
    "differ", "dignity", "dilemma", "dinner", "direct", "disaster", "discus",
    "disease", "disgust", "dismal", "district", "divine", "doctor", "dollar",
    "domain", "donate", "donkey", "double", "dragon", "drawer", "driver", "drizzle",
    "drought", "durable", "during",
    "eager", "eagle", "early", "earnest", "eastern", "echo", "editor", "effort",
    "either", "elbow", "elder", "elect", "elegant", "element", "eleven", "embark",
    "embody", "emerge", "empire", "employ", "enable", "energy", "engine", "enough",
    "ensure", "entire", "entity", "envelop", "envy", "equal", "equity", "eraser",
    "errand", "escape", "escort", "essay", "estate", "esteem", "ethics", "ethnic",
    "event", "every", "exact", "exam", "excel", "excess", "exotic", "expand",
    "expert", "exploit", "expose", "extend", "extent", "extra",
    "fable", "fabric", "facade", "facial", "factor", "faculty", "falter", "family",
    "famine", "famous", "farmer", "fashion", "father", "fathom", "fatigue", "fault",
    "favor", "favour", "feather", "feature", "federal", "feeble", "fellow", "female",
    "fender", "fertile", "fever", "fiber", "fibre", "fiddle", "fierce", "figure",
    "filter", "final", "finger", "finish", "finite", "flavor", "flavour", "flicker",
    "flight", "flower", "fluent", "flutter", "focus", "fodder", "follow", "forbid",
    "forest", "forever", "forget", "forgive", "former", "forum", "fossil", "foster",
    "fountain", "fragile", "fragment", "frail", "frame", "frank", "freeze", "frenzy",
    "friday", "friend", "fringe", "front", "frost", "frozen", "frug", "fruit",
    "funeral", "funnel", "furious", "furnace", "future",
    "gadget", "galaxy", "gallery", "gallon", "gallop", "gamble", "gander", "garage",
    "garden", "garlic", "garment", "garter", "gather", "gender", "general", "genius",
    "genre", "gentle", "genuine", "gesture", "giggle", "ginger", "glacier", "glance",
    "glamour", "glamor", "glitter", "global", "gloomy", "glossy", "gloves", "goblin",
    "gospel", "gossip", "govern", "grammar", "grasp", "gravel", "gravity", "greasy",
    "grocer", "grocery", "ground", "grotto", "grumble", "guitar", "gutter",
    "habit", "hammer", "hamper", "handle", "happen", "harbor", "harbour", "harness",
    "harvest", "hazard", "health", "heaven", "hectic", "height", "helium", "helmet",
    "herald", "heroin", "heroine", "hinder", "history", "hobble", "holiday", "hollow",
    "honest", "honey", "honor", "honour", "horizon", "horror", "hostel", "hostile",
    "hover", "humble", "humour", "humor", "hunger", "hungry", "hurdle", "husband",
    "hybrid", "hygiene", "hymn",
    "icicle", "ideal", "idiom", "idiot", "idle", "ignore", "image", "impact",
    "impulse", "income", "indeed", "index", "indigo", "indoor", "infant", "inland",
    "inmate", "innate", "inner", "insect", "inside", "insist", "intact", "intake",
    "intend", "intent", "intern", "invade", "invent", "invert", "invest", "invite",
    "ironic", "irony", "island", "issue", "ivory",
    "jacket", "jargon", "jealous", "jelly", "jester", "jewel", "jigsaw", "jingle",
    "jitter", "jolly", "journal", "journey", "judge", "juggle", "juice", "jumble",
    "jungle", "junior", "juror", "justice",
    "kernel", "kettle", "kidney", "kindle", "kitten", "knuckle",
    "label", "labor", "labour", "ladder", "lagoon", "lament", "lantern", "larder",
    "laser", "lasso", "latent", "later", "latter", "launch", "laurel", "lawyer",
    "layer", "leader", "league", "leather", "lecture", "legacy", "legend", "legion",
    "leisure", "lemon", "lender", "length", "leopard", "lesson", "lethal", "letter",
    "level", "lever", "liable", "liberal", "liberty", "library", "license", "licence",
    "licorice", "lignin", "lilac", "limit", "linear", "linen", "linger", "liquid",
    "liquor", "listen", "literal", "litter", "little", "liver", "lizard", "lobby",
    "lobster", "local", "locate", "locker", "locust", "lodge", "logic", "lonely",
    "loosen", "lotion", "lottery", "lounge", "loyal", "lumber", "lunar", "lurch",
    "luster", "lustre", "luxury", "lyric",
    "machine", "magnet", "maiden", "majesty", "major", "malice", "mallet", "mammal",
    "manage", "mango", "manner", "manor", "mantle", "manual", "manure", "marble",
    "margin", "marine", "market", "marrow", "marshal", "martin", "martyr", "marvel",
    "mascot", "master", "matter", "mature", "maximum", "mayor", "meadow", "meager",
    "meagre", "measure", "medal", "median", "medical", "medium", "melody", "melon",
    "member", "memoir", "memory", "menace", "mend", "mental", "mentor", "mercury",
    "mercy", "merge", "merit", "mermaid", "message", "metal", "meteor", "meter",
    "method", "metre", "metric", "middle", "midget", "mighty", "mildew", "miller",
    "mimic", "mingle", "mineral", "minimum", "minor", "minute", "miracle", "mirror",
    "misery", "missile", "mission", "mister", "mobile", "model", "modern", "modest",
    "module", "moment", "monday", "money", "monitor", "monkey", "monster", "month",
    "monument", "moody", "moral", "morale", "morsel", "mortal", "mortar", "mosaic",
    "mosque", "mother", "motion", "motive", "motor", "mottle", "mould", "mount",
    "mouse", "mouth", "muffin", "muffle", "mumble", "murder", "murmur", "muscle",
    "museum", "music", "musket", "mustard", "muster", "mutter", "mutton", "mutual",
    "muzzle", "myriad", "mystery", "mystic", "myth",
    "naive", "napkin", "narrow", "nation", "native", "nature", "nausea", "naval",
    "navel", "nectar", "needle", "neither", "nephew", "nerve", "nether", "nettle",
    "neutral", "never", "nickel", "niece", "nimble", "nobble", "noble", "nobody",
    "nodule", "noise", "nomad", "noodle", "normal", "north", "nostril", "notice",
    "notion", "novel", "nozzle", "nudge", "number", "numeral", "nurse", "nutmeg",
    "nylon",
    "oasis", "obese", "object", "oblige", "oblong", "ocean", "octave", "ocular",
    "oddity", "offend", "offer", "office", "offset", "often", "olive", "omega",
    "omelet", "onion", "onward", "opaque", "open", "opera", "opium", "option",
    "oracle", "orange", "orbit", "orchid", "order", "organ", "orient", "origin",
    "ornate", "orphan", "osprey", "other", "otter", "ought", "ounce", "oust",
    "outer", "outfit", "outrage", "outside", "oval", "oven", "over", "overt",
    "oxygen", "oyster",
    "packet", "paddle", "pagan", "palace", "palate", "palette", "pallet", "paltry",
    "pamper", "panda", "panel", "panic", "pansy", "pantry", "paper", "parade",
    "parcel", "pardon", "parent", "parish", "parity", "parlor", "parody", "parrot",
    "parson", "party", "pastor", "pastry", "patent", "patrol", "patron", "patter",
    "pattern", "pause", "pebble", "pedal", "peddle", "pelican", "pellet", "pencil",
    "penny", "people", "pepper", "period", "perish", "permit", "person", "petal",
    "petrol", "pewter", "phase", "phenol", "phonon", "phrase", "piano", "pickle",
    "picnic", "piece", "pigeon", "pillar", "pillow", "pilot", "pimple", "pincer",
    "pinyin", "pirate", "pistol", "piston", "pitch", "pivot", "pixel", "pizza",
    "placid", "plague", "planet", "plank", "plant", "plasma", "plaster", "plastic",
    "plate", "plaza", "please", "pledge", "plenty", "plight", "plunge", "plural",
    "plush", "pocket", "poetry", "poison", "poker", "polar", "police", "policy",
    "polish", "polite", "pollen", "poncho", "ponder", "poodle", "poplar", "poplin",
    "popular", "porch", "portal", "porter", "poster", "potato", "potion", "potter",
    "poultry", "powder", "power", "praise", "prance", "prayer", "preach", "prefer",
    "prefix", "pretty", "price", "prick", "pride", "priest", "primal", "prime",
    "prince", "print", "prior", "prism", "prison", "private", "prize", "probe",
    "profit", "promo", "prompt", "prone", "prong", "proof", "proper", "prose",
    "proton", "proud", "prove", "proxy", "prune", "psalm", "public", "puddle",
    "puffin", "pulley", "pulpit", "pulse", "pummel", "pumpkin", "punch", "pundit",
    "punish", "pupil", "puppet", "puppy", "purge", "purple", "purse", "pursue",
    "puzzle", "python",
    "quaint", "quaker", "qualm", "quarry", "quart", "quarter", "quartz", "quash",
    "quaver", "queen", "quell", "quench", "query", "quest", "queue", "quibble",
    "quick", "quiet", "quill", "quilt", "quince", "quiver", "quorum", "quota",
    "quote",
    "rabbi", "rabbit", "rabble", "rabid", "rabies", "racket", "radar", "radish",
    "radium", "radius", "raffle", "rafter", "raisin", "rally", "ramble", "ranch",
    "rancor", "random", "ranger", "ransom", "rapier", "raptor", "rascal", "rather",
    "ratio", "ration", "rattle", "ravage", "raven", "ravine", "razor", "realm",
    "reason", "rebel", "reboot", "rebuke", "rebut", "recoil", "record", "rector",
    "reddit", "redox", "reduce", "reefer", "refer", "refine", "refute", "regain",
    "regal", "regard", "regent", "regime", "region", "regret", "reign", "relish",
    "remain", "remark", "remedy", "remind", "remote", "remove", "render", "renown",
    "rental", "repair", "repel", "repent", "report", "rescue", "resend", "resent",
    "resort", "result", "retail", "retain", "retire", "retort", "return", "revel",
    "reveal", "revere", "revert", "review", "revile", "revise", "revive", "revolt",
    "reward", "rhythm", "ribbon", "riddle", "ridge", "rifle", "right", "rigid",
    "rigor", "rigour", "rinse", "ripple", "risen", "ritual", "rival", "river",
    "rivet", "roast", "robin", "robot", "robust", "rocket", "rodent", "roost",
    "rosary", "rostrum", "rotary", "rotten", "rough", "round", "route", "router",
    "rover", "rowdy", "royal", "rubble", "rudder", "rugged", "ruler", "rumble",
    "rumor", "rumour", "runner", "rural", "russet", "rustic", "rustle",
    "saber", "sabre", "sachem", "sachet", "sacred", "saddle", "safari", "saffron",
    "salad", "salary", "saliva", "salmon", "salon", "saloon", "salute", "salve",
    "sample", "sandal", "sanity", "satin", "satire", "sauce", "saucer", "sauna",
    "savage", "savory", "scarab", "scarce", "scare", "scarf", "scene", "scent",
    "scheme", "school", "scope", "scorch", "score", "scorn", "scout", "scowl",
    "scrap", "scrape", "scream", "screen", "screw", "scribe", "scrim", "script",
    "scroll", "scrub", "scuff", "sculp", "scythe", "season", "second", "secret",
    "sector", "secure", "sedan", "seethe", "seize", "seldom", "select", "semen",
    "senate", "sender", "senior", "sense", "sensor", "sentry", "sequel", "serene",
    "serial", "series", "sermon", "serum", "server", "sesame", "settle", "seven",
    "sever", "several", "severe", "sewer", "shadow", "shaft", "shake", "shall",
    "shame", "shape", "share", "shark", "sharp", "shatter", "shave", "shawl",
    "shear", "sheath", "sheen", "sheep", "sheer", "sheet", "shelf", "shell",
    "shelter", "sheriff", "sherry", "shield", "shift", "shine", "shire", "shirk",
    "shirt", "shiver", "shock", "short", "should", "shout", "shove", "shovel",
    "shower", "shred", "shrew", "shrewd", "shriek", "shrill", "shrimp", "shrine",
    "shrink", "shroud", "shrub", "shrug", "shuck", "shunt", "shutter", "shuttle",
    "sicken", "sickle", "siege", "siesta", "sieve", "signal", "signet", "silent",
    "silica", "silly", "silver", "similar", "simmer", "simper", "simple", "since",
    "sinew", "single", "siren", "sister", "sixty", "sizzle", "skate", "skein",
    "sketch", "skewer", "skill", "skimp", "skirt", "skull", "skunk", "slang",
    "slant", "slash", "slate", "slave", "slayer", "sleek", "sleep", "sleet",
    "sleeve", "sleigh", "sleuth", "slice", "slick", "slide", "slight", "slime",
    "sling", "slink", "sliver", "slogan", "sloop", "slope", "sloth", "slouch",
    "slough", "sludge", "slump", "slurry", "smack", "small", "smart", "smash",
    "smear", "smell", "smelt", "smile", "smirk", "smite", "smith", "smoke",
    "smother", "smudge", "snack", "snafu", "snail", "snake", "snare", "snarl",
    "snatch", "sneak", "sneer", "sneeze", "snide", "sniff", "snipe", "snoop",
    "snooze", "snore", "snort", "snout", "sober", "soccer", "social", "socket",
    "sodium", "soften", "solder", "solemn", "solid", "solute", "solve", "somber",
    "sombre", "sonata", "sonic", "soothe", "sorbet", "sordid", "sorrow", "sorry",
    "sound", "source", "south", "soviet", "space", "spade", "spank", "spare",
    "spark", "spasm", "spate", "spawn", "speak", "spear", "speech", "speed",
    "spell", "spend", "sphere", "spice", "spider", "spike", "spill", "spine",
    "spiral", "spire", "spirit", "spite", "splash", "splat", "splay", "spleen",
    "splice", "splint", "split", "spoil", "spoke", "sponge", "spoof", "spook",
    "spool", "spoon", "spore", "sport", "spout", "sprain", "spray", "spread",
    "spree", "sprig", "spring", "sprint", "sprite", "sprout", "spruce", "spume",
    "spurn", "spurt", "squad", "squat", "squawk", "squeak", "squeal", "squid",
    "squint", "squire", "squirm", "squirt", "squish", "stable", "stack", "staff",
    "stage", "staid", "stain", "stair", "stake", "stale", "stalk", "stall",
    "stamp", "stance", "stand", "stanza", "staple", "starch", "stare", "stark",
    "start", "starve", "state", "static", "stator", "statue", "stature", "status",
    "stave", "stead", "steady", "steak", "steal", "steam", "steed", "steel",
    "steep", "steer", "stench", "stent", "steno", "steppe", "stereo", "stern",
    "stick", "stiff", "stifle", "stile", "still", "stilt", "sting", "stink",
    "stint", "stipe", "stitch", "stock", "stoic", "stoke", "stole", "stomp",
    "stone", "stony", "stool", "stoop", "store", "stork", "storm", "story",
    "stout", "stove", "strap", "straw", "stray", "streak", "stream", "street",
    "stress", "strew", "strict", "stride", "strife", "strike", "string", "strip",
    "stripe", "strive", "strobe", "stroke", "stroll", "strong", "strop", "stroud",
    "strown", "struck", "strung", "strut", "stucco", "study", "stuff", "stump",
    "stunt", "stupid", "stupor", "sturdy", "stutter", "style", "stylus", "stymie",
    "suave", "subtle", "suburb", "sudden", "suffer", "sugar", "suite", "suitor",
    "sulky", "sullen", "sully", "sulfur", "sultan", "sultry", "sumac", "summer",
    "summit", "summon", "sundry", "sunken", "super", "superb", "supper", "supple",
    "supply", "surety", "surge", "surly", "surrey", "survey", "swallow", "swamp",
    "swarm", "swash", "swath", "swear", "sweat", "sweep", "sweet", "swell",
    "swerve", "swift", "swill", "swine", "swing", "swipe", "swirl", "swish",
    "switch", "swivel", "swoon", "swoop", "sword", "symbol", "synod", "syntax",
    "syrup", "system",
    "table", "tablet", "taboo", "tackle", "tactic", "tailor", "taint", "taken",
    "talent", "tallow", "tally", "talon", "tamale", "tamper", "tandem", "tangle",
    "tango", "tannin", "taper", "tapir", "tardy", "target", "tariff", "tarmac",
    "tarnish", "tarot", "tarry", "tartan", "tassel", "taste", "tatter", "tattle",
    "tattoo", "taunt", "tautly", "tavern", "tawny", "teapot", "tease", "tedium",
    "teeter", "teller", "temper", "temple", "tempo", "tempt", "tenant", "tender",
    "tendon", "tenet", "tennis", "tenon", "tenor", "tense", "tensor", "tenter",
    "tenure", "tepid", "terrace", "terror", "tether", "thank", "thatch", "theme",
    "thence", "theory", "there", "these", "thesis", "thick", "thief", "thigh",
    "thimble", "thing", "think", "third", "thirst", "thistle", "thong", "thorn",
    "thorough", "those", "though", "thrall", "thrash", "thread", "threat", "three",
    "thresh", "thrice", "thrift", "thrill", "thrive", "throat", "throb", "throe",
    "throne", "throng", "throve", "throw", "thrum", "thrush", "thrust", "thumb",
    "thump", "thunder", "thwack", "thwart", "thyme", "tiara", "tibia", "ticket",
    "tickle", "tidal", "tidbit", "tiddler", "tiffin", "tiger", "tight", "tiller",
    "timber", "timid", "tinder", "tinge", "tingle", "tinker", "tinkle", "tinsel",
    "tippet", "tipple", "tipsy", "tiptoe", "tirade", "tissue", "titan", "tithe",
    "title", "titter", "toast", "toddle", "toffee", "toggle", "toilet", "token",
    "tomato", "tomb", "tongue", "tonic", "tonnage", "tonsil", "topaz", "topic",
    "topple", "torch", "torpid", "torque", "torrent", "torso", "torte", "tortoise",
    "torture", "total", "totem", "totter", "touch", "tough", "toupee", "tousle",
    "towel", "tower", "toxic", "toxin", "trace", "track", "tract", "trade",
    "tragic", "trail", "train", "trait", "tramp", "trance", "trash", "trauma",
    "travel", "trawl", "tread", "treat", "treble", "tremor", "trench", "trend",
    "triad", "tribe", "trick", "trifle", "trill", "trine", "tripe", "triple",
    "tripod", "trite", "triumph", "trivia", "troika", "troll", "tromp", "troop",
    "trope", "trophy", "tropic", "trough", "troupe", "trout", "trove", "trowel",
    "truant", "truce", "truck", "trudge", "truffle", "truism", "trump", "trunk",
    "truss", "trust", "truth", "try", "tryst", "tubal", "tuber", "tulip",
    "tulle", "tumble", "tumult", "tundra", "tunic", "tunnel", "turban", "turbid",
    "turbo", "tureen", "turmoil", "turnip", "turret", "turtle", "tussle", "tutor",
    "tuxedo", "twain", "twang", "tweak", "tweed", "tweet", "tweeze", "twelfth",
    "twelve", "twenty", "twerp", "twice", "twiddle", "twig", "twilight", "twill",
    "twine", "twinge", "twirl", "twist", "twitch", "twitter", "tycoon", "tyrant",
    "udder", "ulcer", "ultra", "umber", "umbra", "umpire", "uncle", "under",
    "union", "unique", "unison", "unit", "unite", "unity", "unless", "until",
    "upper", "upset", "urban", "urchin", "urgent", "urine", "usage", "usher",
    "usual", "usurp", "usury", "utmost", "utter",
    "vacant", "vacuum", "vagary", "vague", "valet", "valiant", "valid", "valley",
    "valour", "valor", "value", "valve", "vamp", "vampire", "vandal", "vanish",
    "vanity", "vapid", "vapor", "vapour", "varnish", "vault", "vaunt", "vector",
    "vegan", "vein", "vellum", "velour", "velvet", "venal", "vendor", "veneer",
    "venom", "vent", "venue", "verge", "vermin", "vernal", "verse", "vertex",
    "vesper", "vessel", "vest", "vestry", "veto", "vexed", "vial", "viand",
    "vibrate", "vicar", "vicinity", "victim", "victor", "video", "vigil", "vigor",
    "vigour", "vile", "villa", "villain", "vinous", "vinyl", "viola", "violet",
    "violin", "viper", "virgo", "virile", "virtue", "virus", "visage", "viscera",
    "viscous", "vision", "visit", "visor", "vista", "visual", "vital", "vivid",
    "vixen", "vocal", "vodka", "vogue", "voice", "void", "volley", "volume",
    "vomit", "voodoo", "vortex", "votive", "vouch", "vowel", "voyage", "vulcan",
    "vulgar", "vulture",
    "waddle", "waffle", "wafer", "wager", "waggle", "wagon", "waist", "waive",
    "waken", "walrus", "waltz", "wander", "wanton", "warden", "warble", "warrant",
    "warren", "wasabi", "wasp", "waste", "watch", "water", "wattle", "waver",
    "wean", "weapon", "weasel", "weather", "weave", "wedge", "weevil", "weigh",
    "weird", "welter", "wend", "whack", "whale", "wharf", "wheat", "wheedle",
    "wheel", "wheeze", "whelp", "whence", "where", "whet", "whether", "whey",
    "which", "whiff", "while", "whim", "whine", "whinny", "whip", "whirl",
    "whisk", "whisky", "whisper", "whist", "whistle", "white", "whiten", "whither",
    "whole", "wholly", "whoop", "whorl", "whose", "wicked", "wicker", "wicket",
    "widen", "widget", "widow", "width", "wield", "wiggle", "wild", "willow",
    "wimple", "wince", "winch", "window", "winnow", "winter", "wisdom", "witch",
    "wither", "witness", "wizard", "wobble", "woman", "wombat", "wonder", "wordy",
    "world", "worry", "worse", "worst", "worth", "would", "wound", "wrangle",
    "wrath", "wreak", "wreath", "wreck", "wrench", "wrest", "wrestle", "wretch",
    "wriggle", "wring", "wrinkle", "wrist", "write", "writhe", "wrong", "wrought",
    "yacht", "yahoo", "yeast", "yellow", "yield", "yodel", "yogurt", "yonder",
    "young", "youth", "yucca", "yule",
    "zealous", "zebra", "zenith", "zephyr", "zero", "zest", "zigzag", "zinc",
    "zipper", "zither", "zodiac", "zombie", "zone",
}

# Verified 3-letter base words allowed in Mode 1 derivation (prevents OCR fragments)
SAFE_3LETTER_BASES: set[str] = {
    "act", "add", "age", "aid", "aim", "air", "arc", "arm", "art", "ash", "ask",
    "awe", "bad", "bag", "ban", "bar", "bat", "bay", "bed", "beg", "bet", "bid",
    "big", "bit", "box", "boy", "bud", "bug", "bus", "buy", "cap", "car", "cat",
    "cow", "cry", "cup", "cut", "day", "die", "dig", "dim", "dip", "dog", "dot",
    "dry", "due", "ear", "eat", "egg", "ego", "end", "era", "eye", "fan", "far",
    "fat", "fed", "fee", "few", "fin", "fit", "fix", "fly", "fog", "fry", "fun",
    "fur", "gap", "gas", "get", "god", "gum", "gun", "gut", "gym", "hat", "hit",
    "hop", "hot", "hub", "hug", "hut", "ice", "ill", "ink", "ion", "jar", "jaw",
    "jet", "job", "jog", "joy", "key", "kid", "kin", "kit", "lab", "lag", "lap",
    "law", "lay", "leg", "let", "lid", "lie", "lip", "lit", "log", "lot", "low",
    "mad", "man", "map", "mat", "max", "mix", "mob", "mod", "mud", "mug", "nap",
    "net", "new", "nil", "nod", "nut", "oar", "odd", "off", "oil", "old", "opt",
    "orb", "ore", "out", "owe", "own", "pad", "pan", "par", "pat", "paw", "pay",
    "pen", "pet", "pie", "pin", "pit", "pop", "pot", "pry", "pub", "pun", "put",
    "rag", "ram", "ran", "rap", "rat", "raw", "ray", "red", "rid", "rig", "rim",
    "rip", "rob", "rod", "rot", "row", "rub", "rug", "run", "sad", "sap", "saw",
    "say", "sea", "see", "set", "sew", "shy", "sin", "sip", "sit", "six", "ski",
    "sky", "sly", "sob", "son", "sow", "spa", "spy", "sum", "sun", "tab", "tag",
    "tan", "tap", "tar", "tax", "tea", "ten", "tie", "tin", "tip", "toe", "top",
    "tow", "toy", "try", "tub", "tug", "two", "urn", "use", "van", "vet", "vie",
    "vow", "wag", "war", "wax", "way", "web", "wed", "wet", "wig", "win", "wit",
    "woe", "woo", "yes", "yet", "zip", "zoo",
}

# Prefix meanings for Mode 1 (base-word derivation), longest first
MODE1_PREFIXES: list[tuple[str, str]] = [
    ("inter", "相互/在…之间"),
    ("super", "超级/超越"),
    ("trans", "跨越/转移"),
    ("under", "不足/在…下"),
    ("over", "过度/在…上"),
    ("anti", "反/抗"),
    ("auto", "自动/自身"),
    ("non", "非/无"),
    ("mis", "错误/不当"),
    ("dis", "否定/相反"),
    ("pre", "预先/在前"),
    ("pro", "支持/向前"),
    ("sub", "次级/向下/再"),
    ("out", "超出/向外"),
    ("con", "共同/加强"),
    ("com", "共同/加强"),
    ("un", "否定/解除"),
    ("in", "否定/向内"),
    ("im", "否定/向内"),
    ("il", "否定"),
    ("ir", "否定"),
    ("re", "再次/回"),
    ("de", "向下/去除/否定"),
    ("co", "共同"),
]

# Contextual meanings for `in-` / `im-` when clearly spatial/causative instead of negative
IN_SPATIAL_WORDS: set[str] = {
    "indebted", "inborn", "indoor", "indoors", "inflow", "infold", "inland",
    "inlay", "inlet", "input", "inset", "inside", "intake", "inward", "inwards",
    "inbred", "inhouse", "inflame", "inform", "infuse", "inhale", "inject",
    "imbed", "implant", "imprint", "import", "impose", "imprison", "immerse",
    "induce", "inflate", "inscribe", "insert", "inspect", "inspire", "install",
    "intend", "involve", "inquire", "illuminate", "illustrate", "impart",
    "implication", "inclusive", "incursion", "indict", "induction", "ingenious",
    "imminent", "immigrate", "irrigate", "irritate", "impress", "impel",
}

# Preferred short glosses for polysemous base words in Mode 1 derivations
BASE_GLOSS_OVERRIDES: dict[str, str] = {
    "subject": "主体，主语",
    "pulse": "推动，搏动",
    "record": "记录，录制",
    "access": "接近，进入",
    "close": "关闭",
    "ignore": "忽视，不顾",
    "rectify": "纠正，校正",
    "set": "设置，装置",
    "rely": "依赖，依靠",
}

# False-positive base exclusions per prefix (prevents e.g. `re-` on `rectify`, `de-` on `decimal`)
PREFIX_FALSE_POSITIVES: dict[str, set[str]] = {
    "re": {
        "reach", "read", "ready", "real", "realm", "reap", "rear", "reason",
        "rebel", "recite", "reckon", "record", "recorder", "rectify", "rectification",
        "rector", "recent", "recipe", "recover", "recruit", "reduce", "reed",
        "reef", "reel", "refer", "referee", "refine", "reflect", "reform",
        "refrain", "refresh", "refuge", "refuse", "refute", "regain", "regard",
        "region", "register", "regret", "regular", "reign", "reindeer", "reject",
        "relate", "relax", "relay", "release", "relevant", "relic", "relief",
        "relieve", "religion", "rely", "remain", "remark", "remedy", "remember",
        "remind", "remote", "remove", "render", "rent", "repair", "repeat",
        "repel", "repent", "reply", "report", "represent", "reproach", "republic",
        "reputation", "request", "require", "rescue", "resemble", "resent",
        "reserve", "reside", "resign", "resist", "resolve", "resort", "respect",
        "respond", "rest", "restore", "result", "resume", "retail", "retain",
        "retire", "retreat", "return", "reveal", "revenge", "revenue", "reverse",
        "revert", "review", "revise", "revive", "revolt", "revolution", "reward",
        "redundant", "redundancy", "redress", "reconcile", "reconciliation",
        "recommend", "recollect", "recognize", "recognise", "rectangle",
        "rehearsal", "rehearse", "reinforce", "reiterate", "rejoice",
    },
    "de": {
        "dead", "deadlock", "deaf", "deal", "dear", "death", "debate", "debt",
        "decade", "decay", "deceive", "december", "decent", "decide", "decimal",
        "deck", "declare", "decline", "decorate", "decree", "dedicate", "deep",
        "deer", "default", "defeat", "defect", "defend", "defer", "define",
        "deform", "defy", "degree", "delay", "delete", "deliberate", "delicate",
        "delicacy", "delight", "deliver", "delta", "deluge", "demand", "demise",
        "demo", "democracy", "demon", "den", "denote", "dense", "dent", "dental",
        "deny", "depart", "depend", "depict", "deposit", "depress", "depth",
        "deputy", "derby", "derive", "descend", "describe", "desert", "deserve",
        "design", "desire", "desk", "despair", "desperate", "despise", "despite",
        "dessert", "destine", "destiny", "destroy", "detach", "detail", "detain",
        "detect", "deter", "determine", "detest", "devastate", "develop", "deviate",
        "device", "devil", "devise", "devote", "devour", "devout", "dew",
    },
    "in": {
        "inch", "incident", "incline", "include", "increase", "incredible",
        "indeed", "index", "india", "indicate", "indict", "indigenous", "indigo",
        "induce", "indulge", "industry", "infant", "infect", "infer", "infinite",
        "inflate", "inflict", "inform", "infuse", "inhabit", "inhale", "inherit",
        "inhibit", "initial", "initiate", "inject", "injure", "ink", "inn",
        "inner", "innocent", "innovate", "input", "inquire", "insect", "insert",
        "inside", "insight", "insist", "inspect", "inspire", "install", "instance",
        "instant", "instead", "instinct", "institute", "instruct", "instrument",
        "insult", "insure", "intact", "integral", "integrate", "intellect",
        "intend", "intense", "intent", "interact", "interest", "interim",
        "interior", "intern", "internal", "interpret", "interval", "intervene",
        "intimate", "into", "intrigue", "introduce", "intrude", "intuition",
        "invade", "invent", "invest", "invite", "invoke", "involve", "inward",
        "inaugurate", "incentive", "incest", "incidence", "incision", "incite",
        "incur", "induce", "infiltrate", "ingredient", "inherent", "inhibit",
    },
    "im": {
        "image", "imagine", "imitate", "immense", "immerse", "immigrate",
        "immune", "impact", "impair", "impart", "impede", "impel", "implement",
        "imply", "import", "impose", "impress", "imprint", "imprison", "improve",
        "improvise", "impulse",
    },
    "il": {
        "ill", "illness", "illuminate", "illusion", "illustrate", "illustration",
    },
    "ir": {
        "iron", "ironic", "irony", "irrigate", "irritate", "irk",
    },
    "dis": {
        "disc", "discard", "discern", "discipline", "disclose", "discourse",
        "discreet", "discrete", "discuss", "disdain", "disease", "disgust",
        "dish", "disk", "dismal", "dismay", "dismiss", "dispatch", "dispense",
        "disperse", "display", "dispose", "dispute", "disrupt",
        "dissect", "dissent", "dissolve", "distance", "distant", "distill",
        "distinct", "distinguish", "distort", "distract", "distress", "distribute",
        "district", "disturb", "disastrous", "disaster",
    },
    "con": {
        "conceal", "concede", "conceive", "concept", "concern", "concert",
        "concise", "conclude", "concrete", "condemn", "condense", "condition",
        "conduct", "cone", "confer", "confess", "confide", "confident", "confine",
        "confirm", "conflict", "conform", "confuse", "congregate", "congress",
        "conjure", "connect", "conquer", "conscience", "conscious", "consent",
        "conserve", "consider", "consist", "console", "consonant", "consort",
        "conspire", "constant", "constitute", "constrain", "construct", "consult",
        "consume", "contact", "contagion", "contain", "contemplate", "contempt",
        "contend", "content", "contest", "context", "continent", "continue",
        "contour", "contract", "contradict", "contrary", "contrast", "contribute",
        "control", "controversy", "convene", "convenient", "convention",
        "converge", "converse", "convert", "convey", "convict", "convince", "convoy",
        "consolidate", "constable",
    },
    "com": {
        "combat", "combine", "combustion", "come", "comedy", "comet", "comfort",
        "comic", "comma", "command", "commemorate", "commence", "commend",
        "comment", "commerce", "commit", "commodity", "common", "commute",
        "compact", "companion", "company", "compare", "compass", "compassion",
        "compatible", "compel", "compensate", "compete", "compile", "complain",
        "complement", "complete", "complex", "compliant", "complicate", "compliment",
        "comply", "component", "compose", "compound", "comprehend", "compress",
        "comprise", "compromise", "compute", "comrade",
    },
    "co": {
        "coach", "coal", "coarse", "coast", "coat", "cobra", "cocoa", "coconut",
        "code", "coffee", "coffin", "coin", "coincide", "coke", "cold", "collar",
        "collapse", "collect", "college", "collide", "colonel", "colony", "color",
        "colour", "column", "coma", "comb", "come", "cone", "cook", "cool",
        "coop", "cope", "copy", "coral", "cord", "core", "cork", "corn", "corner",
        "corps", "corpse", "correct", "corrupt", "cost", "costume", "cosy", "cot",
        "cottage", "cotton", "couch", "cough", "could", "council", "counsel",
        "count", "counter", "country", "county", "coup", "couple", "coupon",
        "courage", "course", "court", "cousin", "cove", "cover", "coward", "cozy",
    },
    "pre": {
        "preach", "precaution", "precede", "precious", "precipice", "precise",
        "predator", "predict", "preface", "prefer", "pregnant", "prejudice",
        "preliminary", "prelude", "premier", "premise", "premium", "prepare",
        "prescribe", "presence", "present", "preserve", "preside", "president",
        "press", "pressure", "prestige", "presume", "pretend", "pretty", "prevail",
        "prevent", "previous", "prey", "predicament", "preoccupation",
    },
    "pro": {
        "probable", "probation", "probe", "problem", "procedure", "proceed",
        "process", "proclaim", "procure", "prod", "prodigal", "prodigy", "produce",
        "product", "profane", "profess", "profile", "profit", "profound", "program",
        "progress", "prohibit", "project", "prolong", "prominent", "promise",
        "promote", "prompt", "prone", "prong", "pronoun", "pronounce", "proof",
        "prop", "propaganda", "propel", "proper", "property", "prophet",
        "proportion", "propose", "prose", "prosecute", "prospect", "prosper",
        "protect", "protein", "protest", "protocol", "proud", "prove", "proverb",
        "provide", "province", "provoke", "prow", "prowl", "proximate", "proxy",
    },
    "sub": {
        "subdue", "subject", "sublime", "submit", "subscribe", "subsequent",
        "subside", "subsidy", "subsist", "substance", "substitute", "subtle",
        "suburb", "subvert", "subpoena",
    },
    "un": {
        "uncle", "under", "undergo", "understand", "union", "unique", "unison",
        "unit", "unite", "unity", "universe", "universal", "university", "unless",
        "until", "unto",
    },
    "mis": {
        "miser", "miserable", "misery", "miss", "missile", "mission", "mist",
        "mistress", "mistletoe",
    },
    "over": {
        "overt", "overture", "overwhelm",
    },
    "under": {
        "understand",
    },
    "out": {
        "outer", "outrage", "ought", "outstrip",
    },
    "auto": {
        "author", "authority", "autumn",
    },
    "anti": {
        "anticipate", "antique", "antiquity", "antidote", "antonym", "antagonize",
    },
    "non": {
        "none", "noon", "nonchalant",
    },
    "super": {
        "superb", "superficial", "superior", "superlative", "superstition", "supervise",
    },
    "inter": {
        "interact", "interest", "interfere", "interim", "interior", "interject",
        "interlude", "intern", "internal", "interpret", "interrupt", "interval",
        "intervene",
    },
    "trans": {
        "trance", "transfer", "transfix", "transform", "transgress", "transient",
        "transit", "translate", "transmit", "transpire", "transplant", "transport",
        "transpose", "transverse", "transparent",
    },
}

# Suffix definitions for Mode 1, longest first
# Each tuple: (suffix, gloss, rule_kind)
MODE1_SUFFIXES: list[tuple[str, str, str]] = [
    ("ification", "名词后缀", "ify"),
    ("ization", "名词后缀", "ize"),
    ("isation", "名词后缀", "ise"),
    ("ability", "名词后缀", "able"),
    ("ibility", "名词后缀", "ible"),
    ("ically", "副词后缀", "ic"),
    ("ation", "名词后缀", "std"),
    ("ition", "名词后缀", "std"),
    ("ative", "形容词后缀", "std"),
    ("atory", "形容词后缀", "std"),
    ("ative", "形容词后缀", "std"),
    ("ment", "名词后缀", "std"),
    ("ness", "名词后缀", "std"),
    ("less", "无…的", "std"),
    ("able", "可…的", "std"),
    ("ible", "可…的", "std"),
    ("ance", "名词后缀", "ant_ence"),
    ("ence", "名词后缀", "ant_ence"),
    ("ancy", "名词后缀", "ant_ence"),
    ("ency", "名词后缀", "ant_ence"),
    ("ical", "形容词后缀", "ic"),
    ("ious", "…的", "std"),
    ("eous", "…的", "std"),
    ("ship", "身份/关系", "std"),
    ("hood", "状态/时期", "std"),
    ("ward", "朝…方向", "std"),
    ("wise", "以…方式", "std"),
    ("ion", "名词后缀", "ion"),
    ("sion", "名词后缀", "sion"),
    ("tion", "名词后缀", "tion"),
    ("ity", "名词后缀", "std"),
    ("ize", "动词后缀", "std"),
    ("ise", "动词后缀", "std"),
    ("ify", "动词后缀", "std"),
    ("ate", "动词/形容词后缀", "std"),
    ("ive", "形容词后缀", "std"),
    ("ous", "…的", "std"),
    ("ful", "充满…的", "std"),
    ("ant", "形容词/名词后缀", "std"),
    ("ent", "形容词/名词后缀", "std"),
    ("ism", "主义/现象", "std"),
    ("ist", "…者/家", "std"),
    ("ary", "形容词/名词后缀", "std"),
    ("ory", "形容词/名词后缀", "std"),
    ("ure", "名词后缀", "std"),
    ("age", "名词后缀", "std"),
    ("ess", "女性/雌性", "std"),
    ("ual", "形容词后缀", "std"),
    ("cy", "名词后缀", "cy"),
    ("al", "形容词/名词后缀", "std"),
    ("ic", "形容词后缀", "std"),
    ("ly", "副词/形容词后缀", "ly"),
    ("er", "…者/工具", "er"),
    ("or", "…者/器", "er"),
    ("ed", "形容词/过去分词后缀", "ed"),
    ("en", "使…/由…制成", "en"),
]

# Explicit suffixes where base matches require extra caution (avoid false splits)
SUFFIX_BLOCKLIST: dict[str, set[str]] = {
    "al": {
        "animal", "annual", "brutal", "canal", "casual", "central", "cereal",
        "choral", "coral", "dental", "equal", "fatal", "federal", "final",
        "fiscal", "floral", "funeral", "general", "ideal", "legal", "lethal",
        "liberal", "literal", "local", "loyal", "manual", "medal", "mental",
        "metal", "mineral", "moral", "mutual", "nasal", "neutral", "oral",
        "oval", "pedal", "petal", "plural", "portal", "primal", "radial",
        "rascal", "regal", "rival", "royal", "rural", "sandal", "serial",
        "several", "social", "spiral", "total", "tribal", "trivial", "usual",
        "verbal", "vital", "vocal", "abysmal", "capital", "cardinal", "carnal",
        "cathedral", "crystal", "digital", "decimal", "diurnal", "external",
        "internal", "journal", "marshal", "martial", "material", "maternal",
        "paternal", "medical", "mutual", "orbital", "original", "partial",
        "physical", "potential", "principal", "radical", "rational", "special",
        "spatial", "tactical", "technical", "temporal", "terminal", "thermal",
        "tropical", "vertical", "virtual", "visual",
    },
    "er": {
        "after", "alter", "anger", "answer", "banter", "barter", "batter",
        "better", "bitter", "border", "bother", "broker", "bunker", "butter",
        "camper", "cancer", "caper", "career", "cater", "center", "charter",
        "chatter", "cinder", "clatter", "copper", "corner", "cover", "crater",
        "dapper", "defer", "diaper", "differ", "dinner", "dollar", "draper",
        "eager", "either", "enter", "ever", "falter", "father", "feather",
        "fender", "fever", "filter", "finger", "flicker", "flower", "flutter",
        "foster", "gather", "gender", "glitter", "grocer", "gutter", "hammer",
        "hamper", "hinder", "hover", "hunger", "infer", "inner", "jitter",
        "ladder", "latter", "layer", "leather", "letter", "lever", "linger",
        "litter", "liver", "lower", "lumber", "manner", "master", "matter",
        "member", "meter", "mister", "mother", "murder", "mutter", "neither",
        "never", "number", "offer", "order", "other", "outer", "over", "pamper",
        "pander", "paper", "patter", "pepper", "peter", "pillar", "plaster",
        "ponder", "porter", "poster", "potter", "powder", "power", "prefer",
        "proper", "quaker", "quarter", "quiver", "rather", "razor", "refer",
        "render", "river", "rover", "rubber", "scatter", "shatter", "shelter",
        "shiver", "shower", "silver", "simmer", "simper", "sister", "slender",
        "sliver", "smolder", "sniper", "soccer", "solder", "sober", "spider",
        "splinter", "stagger", "stammer", "sticker", "suffer", "sugar", "summer",
        "super", "supper", "swagger", "swelter", "tamper", "taper", "temper",
        "tender", "tether", "tiger", "timber", "tinker", "together", "tower",
        "trigger", "ulcer", "under", "upper", "usher", "utter", "wafer",
        "wager", "wander", "water", "waver", "weather", "whether", "whisper",
        "winter", "wither", "wonder", "yonder", "zipper", "career", "corner",
        "lender", "binder", "boulder", "caliber", "chamber", "chapter", "charter",
        "cluster", "collar", "conquer", "crater", "dagger", "danger", "drawer",
        "fodder", "former", "garner", "ginger", "glacier", "hopper", "integer",
        "launder", "lobster", "monster", "mortar", "nectar", "oyster", "panther",
        "partner", "pauper", "platter", "plunder", "poultice", "premier", "primer",
        "rafter", "saucer", "sceptre", "scholar", "shudder", "shutter", "slander",
        "slaughter", "slumber", "smother", "soldier", "spatter", "sputter",
        "squander", "stature", "subter", "sweater", "tatter", "thruster", "toaster",
        "toddler", "tumbler", "vicar", "viper", "voucher", "welter", "whimper",
        "wrapper", "amber", "barker", "bitter", "blender", "blister", "blubber",
        "blunder", "bluster", "bolster", "butter", "censor", "cigar", "clever",
        "clutter", "consider", "cumber", "copper", "creeper", "danger", "deliver",
        "deter", "discover", "ember", "fiber", "flatter", "fodder", "foyer",
        "fritter", "gander", "garner", "gopher", "hammer", "harbor", "holster",
        "jester", "joker", "ledger", "limber", "lister", "locker", "looter",
        "loser", "lumber", "manger", "meander", "mender", "miler", "molder",
        "mutter", "neuter", "nipper", "number", "opener", "otter", "packer",
        "palmer", "pewter", "pincer", "pioneer", "poker", "proffer", "ranger",
        "rapper", "raster", "reefer", "register", "rigger", "riper", "roster",
        "rudder", "saber", "scam", "scamper", "schooner", "scooter", "shaker",
        "sham", "skewer", "slater", "slicker", "slipper", "smear", "smelter",
        "smug", "snapper", "sniffer", "snicker", "souter", "spanker", "sparker",
        "spinster", "stoker", "stroller", "stutter", "sucker", "sweeper", "swinger",
        "tanager", "tanker", "teaser", "tiller", "toiler", "topper", "tracer",
        "trailer", "trapper", "trekker", "trencher", "trimmer", "trouper", "tuber",
        "tugger", "tweeter", "vector", "vendor", "walnut", "wearer", "welder",
        "wicker", "winger", "wiper", "wrangler", "yapper",
    },
    "or": {
        "anchor", "arbor", "armor", "author", "candor", "censor", "color",
        "colour", "corridor", "cursor", "debtor", "decor", "doctor", "donor",
        "editor", "error", "factor", "favor", "favour", "fervor", "flavor",
        "flavour", "harbor", "harbour", "horror", "humor", "humour", "juror",
        "labor", "labour", "liquor", "major", "manor", "mayor", "mentor",
        "minor", "mirror", "motor", "neighbor", "odor", "odour", "pallor",
        "parlor", "pastor", "prior", "rancor", "razor", "rector", "rigor",
        "rigour", "rotor", "rumor", "rumour", "savior", "savor", "sector",
        "senior", "sensor", "splendor", "sponsor", "stator", "strait", "stupor",
        "suitor", "tailor", "tenor", "tensor", "terror", "tractor", "traitor",
        "tremor", "tumor", "tutor", "valor", "valour", "vapor", "vapour",
        "vector", "vendor", "victor", "vigor", "vigour", "visor", "warrior",
    },
    "ly": {
        "ally", "apply", "belly", "bully", "comply", "dolly", "early", "family",
        "folly", "gully", "holly", "holy", "imply", "jelly", "jolly", "july",
        "lily", "multiply", "only", "rally", "rely", "reply", "silly", "supply",
        "tally", "ugly", "anomaly", "assembly", "butterfly", "monopoly",
        "homily", "melancholy", "gadfly", "firefly", "dragonfly",
    },
    "ment": {
        "apartment", "cement", "comment", "complement", "compliment", "document",
        "element", "experiment", "ferment", "fragment", "garment", "implement",
        "increment", "instrument", "lament", "ligament", "moment", "monument",
        "ornament", "parliament", "pigment", "regiment", "rudiment", "sacrament",
        "sediment", "segment", "sentiment", "supplement", "temperament", "testament",
        "torment", "vehement",
    },
    "age": {
        "average", "bandage", "barrage", "beverage", "cabbage", "carnage",
        "cottage", "courage", "damage", "forage", "garbage", "garage", "heritage",
        "hostage", "image", "language", "leverage", "lineage", "luggage",
        "manage", "marriage", "massage", "message", "mirage", "mortgage",
        "outrage", "package", "page", "passage", "pillage", "plumage", "postage",
        "rampage", "ravage", "savage", "salvage", "sausage", "sewage", "stage",
        "storage", "suffrage", "teenage", "vintage", "voyage", "voltage", "village",
    },
    "ure": {
        "azure", "capture", "censure", "closure", "conjecture", "creature",
        "culture", "cure", "departure", "ensure", "failure", "feature", "figure",
        "fissure", "fixture", "fracture", "future", "gesture", "injure", "insure",
        "juncture", "lecture", "leisure", "lure", "manure", "mature", "measure",
        "mixture", "moisture", "nature", "nurture", "pasture", "picture",
        "pleasure", "posture", "pressure", "procedure", "puncture", "pure",
        "rapture", "rupture", "sculpture", "secure", "seizure", "signature",
        "stature", "structure", "sure", "suture", "temperature", "tenure",
        "texture", "torture", "treasure", "venture", "verdure", "vesture",
        "vulture",
    },
    "ate": {
        "abate", "agate", "ball", "climate", "crate", "create", "date", "debate",
        "delicate", "dictate", "donate", "estate", "fate", "gate", "grate",
        "hate", "irate", "late", "locate", "mate", "migrate", "mutate", "negate",
        "palate", "pirate", "plate", "prate", "private", "rate", "relate",
        "rotate", "sate", "sedate", "senate", "skate", "slate", "spate", "state",
        "stature", "update", "vacate", "vibrate", "violate",
    },
    "ize": {
        "baptize", "capsize", "chastise", "prize", "seize", "size",
    },
    "ise": {
        "advise", "apprise", "arise", "bruise", "chastise", "comprise", "concise",
        "cruise", "demise", "despise", "devise", "disguise", "enterprise",
        "excise", "exercise", "franchise", "guise", "improvise", "incise",
        "merchandise", "noise", "paradise", "poise", "praise", "precise",
        "premise", "promise", "raise", "revise", "rise", "sunrise", "supervise",
        "surmise", "surprise", "treatise", "wise",
    },
    "ion": {
        "anion", "billion", "bullion", "canyon", "cation", "champion", "companion",
        "criterion", "cushion", "dominion", "fashion", "legion", "lion", "lotion",
        "mansion", "million", "minion", "motion", "nation", "notion", "onion",
        "opinion", "option", "passion", "pension", "pinion", "potion", "ratio",
        "region", "religion", "scorpion", "session", "stallion", "station",
        "tension", "trillion", "union", "version",
    },
    "ic": {
        "attic", "basic", "civic", "classic", "clinic", "comic", "critic",
        "cubic", "cynic", "epic", "ethnic", "exotic", "fabric", "frantic",
        "garlic", "gothic", "hectic", "logic", "lyric", "magic", "mimic",
        "music", "mystic", "optic", "panic", "picnic", "plastic", "public",
        "relic", "rustic", "scenic", "sonic", "static", "stoic", "tactic",
        "tonic", "topic", "toxic", "tragic", "tropic", "tunic",
    },
    "ary": {
        "canary", "contrary", "diary", "estuary", "february", "granary", "january",
        "library", "literary", "military", "necessary", "ordinary", "primary",
        "quandary", "rosemary", "salary", "sanctuary", "secretary", "solitary",
        "summary", "temporary", "tributary", "various", "vocabulary", "weary",
    },
    "ory": {
        "category", "factory", "glory", "history", "ivory", "memory", "oratory",
        "ory", "pillory", "priory", "story", "territory", "theory", "victory",
    },
    "ive": {
        "archive", "arrive", "captive", "contrive", "derive", "deprive", "dive",
        "drive", "five", "forgive", "give", "hive", "live", "motive", "naive",
        "native", "olive", "passive", "revive", "strive", "survive", "thrive",
    },
    "ous": {
        "anxious", "callous", "chaos", "cautious", "conscious", "curious",
        "dubious", "enormous", "famous", "generous", "gorgeous", "hideous",
        "jealous", "luminous", "obvious", "pious", "precious", "previous",
        "serious", "tedious", "various", "vicious", "zealous",
    },
    "able": {
        "able", "cable", "capable", "enable", "fable", "gable", "liable",
        "probable", "sable", "stable", "table", "unable", "viable",
    },
    "ible": {
        "audible", "compatible", "credible", "edible", "eligible", "feasible",
        "horrible", "legible", "possible", "terrible", "visible",
    },
    "en": {
        "aspen", "barren", "batten", "burden", "chicken", "citizen", "dozen",
        "earthen", "eleven", "even", "garden", "given", "gluten", "haven",
        "heaven", "hidden", "hyphen", "kitchen", "kitten", "laden", "linden",
        "linen", "listen", "maiden", "mitten", "molten", "mullen", "oaken",
        "often", "omen", "open", "oven", "oxen", "pollen", "proven", "raven",
        "risen", "rotten", "satin", "seven", "silken", "siren", "sloven",
        "spoken", "stolen", "sudden", "sullen", "taken", "token", "woven",
        "written",
    },
    "ed": {
        "bed", "bleed", "breed", "creed", "deed", "feed", "fled", "greed",
        "heed", "indeed", "need", "proceed", "reed", "seed", "shed", "shred",
        "sled", "speed", "steed", "succeed", "tweed", "weed", "wicked", "wretched",
        "naked", "rugged", "sacred", "jagged", "beloved", "crooked", "dogged",
        "hatred", "kindred", "ragged", "hundred",
    },
    "ness": {
        "business", "harness", "witness",
    },
}

# ==============================================================================
# 3. Mode 2: Verified Classical Root + Affix Whitelist (100% full coverage)
# ==============================================================================
VERIFIED_PREFIXES_M2: list[tuple[str, str]] = [
    ("circum", "环绕/周围"),
    ("contra", "反对/相反"),
    ("counter", "反对/相对"),
    ("extra", "超出/以外"),
    ("hyper", "过度/超"),
    ("inter", "相互/在…之间"),
    ("intra", "在…内部"),
    ("intro", "向内"),
    ("micro", "微小"),
    ("multi", "多"),
    ("retro", "向后/回溯"),
    ("super", "上/超"),
    ("trans", "跨越/转移"),
    ("ultra", "超过/极端"),
    ("ante", "在前"),
    ("anti", "反对"),
    ("auto", "自身/自动"),
    ("bene", "好/善"),
    ("demo", "人民"),
    ("hemi", "半"),
    ("mal", "坏/恶"),
    ("mis", "错误"),
    ("non", "非"),
    ("per", "贯穿/彻底"),
    ("pre", "在前/预先"),
    ("pro", "向前/支持"),
    ("sub", "向下/次"),
    ("suc", "向下/接续"),
    ("sup", "向下/在…上"),
    ("sur", "在…上/超过"),
    ("sus", "向上/承受"),
    ("sym", "共同"),
    ("syn", "共同"),
    ("tele", "远距离"),
    ("uni", "一/单一"),
    ("abs", "离开"),
    ("com", "共同/加强"),
    ("con", "共同/加强"),
    ("col", "共同"),
    ("cor", "共同/加强"),
    ("dis", "分开/否定"),
    ("dif", "分开"),
    ("acc", "朝向/强调"),
    ("ac", "朝向/强调"),
    ("ad", "朝向/加强"),
    ("af", "朝向/加强"),
    ("ag", "朝向/加强"),
    ("al", "朝向/加强"),
    ("ap", "朝向/加强"),
    ("ar", "朝向/加强"),
    ("as", "朝向/加强"),
    ("at", "朝向/加强"),
    ("ab", "脱离/离开"),
    ("co", "共同"),
    ("de", "向下/离开/彻底"),
    ("di", "分开/二"),
    ("ex", "向外/出"),
    ("ef", "向外"),
    ("en", "使…/进入"),
    ("em", "使…/进入"),
    ("im", "向内/否定"),
    ("in", "向内/否定"),
    ("il", "否定/向内"),
    ("ir", "否定/向内"),
    ("ob", "朝向/反对"),
    ("oc", "朝向/反对"),
    ("of", "朝向/反对"),
    ("op", "朝向/反对"),
    ("re", "回/再次"),
    ("se", "分开/脱离"),
    ("un", "否定/解除"),
    ("e", "向外/出"),
]

# Verified Latin/Greek bound roots: (root_form, meaning, core_family)
# Only unmistakable classical roots with length >= 3!
VERIFIED_ROOTS_M2: list[tuple[str, str]] = [
    ("celer", "快/加速"),
    ("chron", "时间"),
    ("claim", "呼喊/宣称"),
    ("clam", "呼喊/宣称"),
    ("clar", "清楚/明亮"),
    ("clin", "倾斜"),
    ("clud", "关闭"),
    ("clus", "关闭"),
    ("cred", "相信/信任"),
    ("dict", "说/宣称"),
    ("duc", "引导/带领"),
    ("duct", "引导/带领"),
    ("equ", "相等/公平"),
    ("fac", "做/制造"),
    ("fact", "做/制造"),
    ("fect", "做/制造"),
    ("fic", "做/制造"),
    ("fer", "携带/运载"),
    ("fid", "信任/忠实"),
    ("fin", "界限/结束"),
    ("flect", "弯曲"),
    ("flex", "弯曲"),
    ("flu", "流动"),
    ("flux", "流动"),
    ("form", "形状/形式"),
    ("fort", "强壮/力量"),
    ("frag", "破碎"),
    ("frang", "破碎"),
    ("fug", "逃离"),
    ("fus", "倾倒/融合"),
    ("fund", "底部/倾倒"),
    ("gen", "产生/出生"),
    ("gener", "产生/种类"),
    ("geo", "地球/土地"),
    ("grad", "步/走"),
    ("gress", "步/走"),
    ("gram", "写/记录"),
    ("graph", "写/画"),
    ("grat", "感激/愉悦"),
    ("grav", "重/庄重"),
    ("griev", "悲伤/沉重"),
    ("greg", "聚集/群体"),
    ("hab", "持有/居住"),
    ("hibit", "持有/阻挡"),
    ("ject", "投掷/扔"),
    ("junct", "连接"),
    ("jur", "法律/发誓"),
    ("just", "正义/公正"),
    ("lect", "选择/读"),
    ("leg", "法律/读/选"),
    ("lev", "举起/轻"),
    ("liber", "自由"),
    ("lig", "绑定/联系"),
    ("loc", "地方/位置"),
    ("log", "说/学科"),
    ("loqu", "说话"),
    ("luc", "光/明亮"),
    ("lumin", "光/明亮"),
    ("magn", "大"),
    ("man", "手"),
    ("manu", "手"),
    ("mand", "命令/委托"),
    ("med", "中间"),
    ("medi", "中间"),
    ("memor", "记忆"),
    ("merg", "沉没/融合"),
    ("mers", "沉没/浸入"),
    ("migr", "迁移"),
    ("min", "小/突出"),
    ("mir", "惊奇/看"),
    ("miss", "送/派/发"),
    ("mit", "送/派/发"),
    ("mob", "移动"),
    ("mot", "移动"),
    ("mov", "移动"),
    ("mort", "死亡"),
    ("mut", "改变"),
    ("nat", "出生"),
    ("nav", "航行/船"),
    ("neg", "否定"),
    ("noc", "伤害"),
    ("nom", "名字/规律"),
    ("not", "知道/标记"),
    ("nov", "新"),
    ("nounc", "宣告"),
    ("nunc", "宣告"),
    ("ord", "秩序/顺序"),
    ("ordin", "秩序/顺序"),
    ("pac", "和平/平息"),
    ("part", "部分/分开"),
    ("path", "感受/疾病"),
    ("ped", "脚/教育"),
    ("pel", "推/驱使"),
    ("puls", "推/搏动"),
    ("pend", "悬挂/称重/支付"),
    ("pens", "悬挂/称重/支付"),
    ("pet", "追求/请求"),
    ("phon", "声音"),
    ("plac", "平息/讨好"),
    ("ple", "满/填"),
    ("plen", "满/丰"),
    ("plet", "满/完成"),
    ("plic", "折叠/交织"),
    ("ply", "折叠/运用"),
    ("pon", "放置"),
    ("pos", "放置"),
    ("posit", "放置"),
    ("port", "运载/携带"),
    ("pot", "力量/能"),
    ("prehend", "抓住/理解"),
    ("prehens", "抓住/理解"),
    ("press", "压/挤"),
    ("prim", "第一/首要"),
    ("prob", "检验/证明"),
    ("prov", "检验/证明"),
    ("punct", "刺/点"),
    ("put", "思考/计算"),
    ("quer", "询问/寻求"),
    ("quir", "询问/寻求"),
    ("quis", "询问/寻求"),
    ("rect", "直/正"),
    ("reg", "统治/规则"),
    ("rig", "直/统治"),
    ("rog", "要求/询问"),
    ("rot", "旋转/轮"),
    ("rupt", "断裂/破裂"),
    ("sal", "盐/跳"),
    ("san", "健康"),
    ("scend", "攀登"),
    ("sci", "知道"),
    ("scrib", "写"),
    ("script", "写"),
    ("sec", "切割"),
    ("sect", "切割"),
    ("sed", "坐/定居"),
    ("sens", "感觉"),
    ("sent", "感觉"),
    ("sequ", "跟随"),
    ("secut", "跟随"),
    ("sert", "加入/放置"),
    ("serv", "保留/服务"),
    ("sid", "坐/居"),
    ("sign", "标记"),
    ("simil", "相似"),
    ("simul", "相似/同时"),
    ("sist", "站立/坚持"),
    ("sol", "单独/太阳"),
    ("solv", "松开/解决"),
    ("solut", "松开/解决"),
    ("son", "声音"),
    ("spec", "看"),
    ("spect", "看"),
    ("spic", "看"),
    ("spir", "呼吸/精神"),
    ("spond", "承诺/回应"),
    ("spons", "承诺/回应"),
    ("sta", "站立"),
    ("stat", "站立/确立"),
    ("stit", "站立/设立"),
    ("stitu", "设立"),
    ("strain", "拉紧"),
    ("strict", "拉紧"),
    ("string", "拉紧"),
    ("stru", "建造"),
    ("struct", "建造"),
    ("sum", "拿/取"),
    ("sumpt", "拿/取"),
    ("surg", "升起/涌"),
    ("tact", "接触"),
    ("tang", "接触"),
    ("tain", "握持/保持"),
    ("ten", "握持/伸展"),
    ("tend", "伸展/趋向"),
    ("tens", "伸展/拉紧"),
    ("tent", "握持/伸展"),
    ("term", "界限/结束"),
    ("termin", "界限/结束"),
    ("terr", "土地/惊恐"),
    ("test", "证明/证人"),
    ("text", "编织"),
    ("therm", "热"),
    ("tim", "害怕"),
    ("tort", "扭曲"),
    ("tract", "拉/拖"),
    ("trib", "给予/分配"),
    ("tribut", "给予/分配"),
    ("turb", "搅动/扰乱"),
    ("vac", "空"),
    ("vad", "走"),
    ("val", "价值/强壮"),
    ("vail", "价值/强壮"),
    ("van", "空"),
    ("ven", "来"),
    ("vent", "来"),
    ("ver", "真实"),
    ("verb", "词/话"),
    ("vers", "转"),
    ("vert", "转"),
    ("via", "路"),
    ("vict", "征服/胜"),
    ("vinc", "征服/胜"),
    ("vid", "看/分开"),
    ("vis", "看"),
    ("vit", "生命"),
    ("viv", "活"),
    ("voc", "声音/呼唤"),
    ("vok", "声音/呼唤"),
    ("volv", "卷/转"),
    ("volut", "卷/转"),
    ("vor", "吃/吞"),
    ("cap", "抓/拿/头"),
    ("capt", "抓/拿"),
    ("cept", "抓/拿"),
    ("ceiv", "抓/拿"),
    ("cip", "抓/拿"),
    ("ced", "走/让"),
    ("ceed", "走/让"),
    ("cess", "走/让"),
    ("cern", "分辨/确信"),
    ("cert", "分辨/确信"),
    ("cid", "切/落"),
    ("cis", "切/杀"),
    ("circ", "圆/环"),
    ("cor", "心"),
    ("cord", "心"),
    ("corp", "身体"),
    ("cur", "跑/照料"),
    ("curr", "跑/流"),
    ("curs", "跑/流"),
    ("cours", "跑/流"),
    ("act", "行动/做"),
    ("ag", "做/驱动"),
    ("alt", "高/另一"),
    ("ann", "年"),
    ("aud", "听"),
    ("audi", "听"),
    ("aug", "增加"),
    ("brev", "短"),
]

# Suffixes for Mode 2 (covering full word tail cleanly)
VERIFIED_SUFFIXES_M2: list[tuple[str, str]] = [
    ("ication", "名词后缀"),
    ("ization", "名词后缀"),
    ("ability", "名词后缀"),
    ("ibility", "名词后缀"),
    ("ational", "形容词后缀"),
    ("itional", "形容词后缀"),
    ("ation", "名词后缀"),
    ("ition", "名词后缀"),
    ("ation", "名词后缀"),
    ("ative", "形容词后缀"),
    ("atory", "形容词后缀"),
    ("ement", "名词后缀"),
    ("iness", "名词后缀"),
    ("ment", "名词后缀"),
    ("ness", "名词后缀"),
    ("able", "可…的"),
    ("ible", "可…的"),
    ("ance", "名词后缀"),
    ("ence", "名词后缀"),
    ("ancy", "名词后缀"),
    ("ency", "名词后缀"),
    ("ical", "形容词后缀"),
    ("ious", "…的"),
    ("eous", "…的"),
    ("sion", "名词后缀"),
    ("tion", "名词后缀"),
    ("uate", "动词后缀"),
    ("iate", "动词后缀"),
    ("ion", "名词后缀"),
    ("ity", "名词后缀"),
    ("ize", "动词后缀"),
    ("ise", "动词后缀"),
    ("ify", "动词后缀"),
    ("ate", "动词/形容词后缀"),
    ("ive", "形容词后缀"),
    ("ous", "…的"),
    ("ant", "形容词/名词后缀"),
    ("ent", "形容词/名词后缀"),
    ("ary", "形容词/名词后缀"),
    ("ory", "形容词/名词后缀"),
    ("ure", "名词后缀"),
    ("age", "名词后缀"),
    ("ual", "形容词后缀"),
    ("al", "形容词/名词后缀"),
    ("ic", "形容词后缀"),
    ("ly", "副词后缀"),
    ("er", "…者/工具"),
    ("or", "…者/器"),
    ("ed", "形容词后缀"),
    ("y", "名词/形容词后缀"),
    ("e", ""),
    ("", ""),
]

# Pre-sort Mode 2 whitelists by length desc for greedy exact match
_M2_ROOT_MAP = {r: m for r, m in VERIFIED_ROOTS_M2}
_M2_ROOTS_SORTED = sorted(VERIFIED_ROOTS_M2, key=lambda x: -len(x[0]))
_M2_PREF_SORTED = sorted(VERIFIED_PREFIXES_M2, key=lambda x: -len(x[0]))
_M2_SUFF_SORTED = sorted(VERIFIED_SUFFIXES_M2, key=lambda x: -len(x[0]))

# Explicit Mode 2 traps: (prefix, root) or exact words that should NOT be auto-split
MODE2_WORD_BLOCKLIST: set[str] = OPAQUE_BLOCKLIST | {
    "acorn", "across", "adapt", "adept", "admit", "adopt", "adore", "adorn",
    "affair", "affix", "afire", "agate", "agree", "alert", "alibi", "alley",
    "allot", "alloy", "aloft", "alone", "aloof", "amass", "amber", "amble",
    "amend", "among", "amuse", "apart", "apron", "arena", "argue", "arise",
    "array", "arrow", "ascend", "ashen", "aside", "asset", "aster", "atlas",
    "atone", "attic", "avail", "avert", "avoid", "avow", "await", "award",
    "aware", "awful",
    "carpet", "cart", "carton", "cash", "casket", "castle", "casual", "cat",
    "ceded", "certain", "chart", "claim", "clamp", "clang", "clash", "clasp",
    "clean", "clear", "clerk", "close", "clout", "color", "comet", "comic",
    "coral", "core", "cork", "corn", "corps", "court", "craft", "cream",
    "creep", "crest", "crime", "crisp", "cross", "crown", "crude", "cruel",
    "crumb", "crush", "crust", "cubic", "curry", "curse", "curve", "dance",
    "decade", "decimal", "define", "delay", "deli", "dense", "depth", "desk",
    "diet", "digit", "dime", "dine", "dirt", "disc", "dish", "disk", "dive",
    "dome", "done", "door", "dose", "dote", "down", "drag", "drape", "draw",
    "dread", "dream", "dress", "drift", "drill", "drink", "drip", "drive",
    "drone", "drop", "drum", "duck", "duel", "dull", "dumb", "dump", "dune",
    "dung", "dusk", "dust", "duty",
    "earnest", "earth", "east", "easy", "echo", "edge", "edit", "eject",
    "elect", "elite", "emit", "enact", "ended", "enemy", "enter", "entry",
    "erase", "erect", "erode", "error", "erupt", "essay", "ethic", "evade",
    "event", "every", "evict", "evil", "evoke", "exact", "exalt", "excel",
    "exert", "exile", "exist", "extra",
    "face", "fact", "fade", "fail", "fair", "fake", "fall", "fame", "fare",
    "farm", "fast", "fate", "feat", "feed", "feel", "feet", "fell", "felt",
    "fend", "fern", "fest", "file", "fill", "film", "find", "fine", "fire",
    "firm", "fish", "fist", "flag", "flap", "flat", "flaw", "flea", "flee",
    "flex", "flip", "flit", "flock", "flood", "floor", "flop", "flow", "flue",
    "foam", "fold", "folk", "fond", "font", "food", "fool", "foot", "ford",
    "fore", "fork", "form", "fort", "foul", "four", "fowl", "fray", "free",
    "fret", "frog", "from", "fuel", "full", "fume", "fund", "funk", "fuse",
    "fuss",
    "gain", "gale", "game", "gang", "gape", "garb", "gate", "gaze", "gear",
    "gene", "germ", "gift", "gild", "gill", "gilt", "girl", "girt", "gist",
    "give", "glad", "glee", "glen", "glib", "glob", "glow", "glue", "glum",
    "glut", "gnat", "gnaw", "goad", "goal", "goat", "gold", "golf", "gone",
    "good", "gore", "gory", "gout", "gown", "grab", "grad", "gram", "gray",
    "grey", "grid", "grim", "grin", "grip", "grit", "grow", "grub", "gulf",
    "gull", "gulp", "guru", "gush", "gust",
    "imaged", "improve", "inborn", "incase", "inches", "induct", "infant", "inland",
    "inmate", "innate", "inroad", "inside", "intake", "intern", "inward",
    "console", "envisage",
    "motive", "mutant", "native", "notice", "novice", "option", "origin",
    "parent", "parody", "parted", "patent", "patrol", "patron", "pelvis",
    "pencil", "period", "person", "pillar", "pirate", "planet", "plasma",
    "plenty", "pocket", "poetry", "poison", "police", "policy", "polish",
    "polite", "portal", "poster", "potato", "potion", "potent", "powder",
    "prefix", "prince", "prison", "profit", "proper", "proton", "public",
    "pulley", "pulpit", "puppet", "purity", "purple", "pursue",
    "rabbit", "radial", "radish", "radius", "random", "ransom", "rating",
    "ration", "reader", "really", "reason", "recent", "recipe", "record",
    "rectify", "rectification", "reform", "refuge", "regard", "regime",
    "region", "regret", "reject", "relate", "relay", "relief", "relive",
    "remain", "remark", "remedy", "remote", "render", "renown", "repair",
    "repeat", "repent", "report", "repute", "rescue", "resent", "resort",
    "result", "retail", "retire", "return", "reveal", "revert", "review",
    "revive", "revolt", "reward", "rhythm", "riding", "ritual", "robust",
    "rocket", "rotary", "rotten", "router",
    "salute", "sample", "sandal", "sanity", "savage", "scared", "scarce",
    "scheme", "school", "scrape", "screen", "script", "season", "second",
    "secret", "sector", "secure", "select", "senate", "senior", "sensor",
    "serial", "series", "sermon", "server", "settle", "severe", "signal",
    "silent", "silver", "simple", "single", "social", "socket", "sodium",
    "solemn", "solute", "source", "soviet", "sparse", "sphere", "spirit",
    "stable", "static", "status", "steady", "stereo", "strain", "strand",
    "stream", "street", "stress", "strict", "strike", "string", "stripe",
    "stroke", "strong", "studio", "stupid", "subtle", "suburb", "sudden",
    "summit", "summon", "superb", "supply", "surety", "survey", "switch",
    "symbol", "syntax", "system",
    "tactic", "talent", "target", "tariff", "temper", "temple", "tenant",
    "tender", "tendon", "tennis", "tenure", "terror", "thesis", "ticket",
    "timber", "tissue", "tomato", "tongue", "topic", "torpid", "torque",
    "torture", "tragic", "trauma", "travel", "treaty", "tremor", "triple",
    "trivia", "trophy", "tropic", "truant", "tunnel", "turbid", "turmoil",
    "tyrant",
    "unable", "unfair", "unique", "united", "urgent", "useful", "utmost",
    "vacant", "vacuum", "valley", "valued", "vanish", "vanity", "vector",
    "velvet", "vendor", "verbal", "verify", "vertex", "vessel", "victim",
    "victor", "violet", "virgin", "virtue", "visage", "vision", "visual",
    "volume", "voyage", "vulgar",
}

# Forbidden (prefix, root) combinations in Mode 2 (common false etymology pairs)
MODE2_BAD_PAIRS: set[tuple[str, str]] = {
    ("co", "oper"), ("co", "ord"), ("de", "al"), ("de", "ar"), ("de", "c"),
    ("de", "fin"), ("de", "man"), ("de", "part"), ("de", "reg"), ("de", "sert"),
    ("di", "et"), ("di", "rect"), ("e", "at"), ("e", "ar"), ("e", "ven"),
    ("e", "ver"), ("e", "vil"), ("en", "act"), ("in", "cur"), ("in", "dia"),
    ("in", "man"), ("in", "put"), ("in", "ten"), ("in", "tern"), ("in", "vest"),
    ("mal", "t"), ("mis", "sion"), ("per", "son"), ("per", "pet"), ("pre", "tty"),
    ("pro", "fit"), ("pro", "man"), ("pro", "per"), ("pro", "ton"), ("re", "al"),
    ("re", "act"), ("re", "cap"), ("re", "cur"), ("re", "man"), ("re", "med"),
    ("re", "mit"), ("re", "nat"), ("re", "not"), ("re", "sal"), ("re", "set"),
    ("re", "sid"), ("re", "sol"), ("re", "son"), ("re", "sta"), ("re", "sum"),
    ("re", "tail"), ("re", "ten"), ("re", "term"), ("re", "tin"), ("re", "ver"),
    ("re", "via"), ("se", "cond"), ("se", "cret"), ("se", "cur"), ("se", "dan"),
    ("se", "ed"), ("se", "en"), ("se", "er"), ("se", "lf"), ("se", "ll"),
    ("se", "nd"), ("se", "nt"), ("se", "pt"), ("se", "rv"), ("se", "tt"),
    ("se", "ven"), ("se", "ver"), ("se", "w"), ("sub", "urb"), ("un", "der"),
    ("un", "ion"), ("un", "it"), ("ac", "tor"), ("ac", "t"), ("ad", "age"),
    ("ad", "apt"), ("ad", "min"), ("ag", "ent"), ("ag", "ile"), ("ag", "ony"),
    ("al", "arm"), ("al", "ien"), ("al", "ike"), ("al", "ive"), ("al", "low"),
    ("al", "one"), ("al", "ter"), ("al", "ways"), ("an", "ger"), ("ap", "ple"),
    ("ar", "ch"), ("ar", "ea"), ("ar", "my"), ("as", "k"), ("as", "pect"),
    ("at", "om"), ("at", "tic"), ("co", "in"), ("co", "ld"), ("co", "me"),
    ("co", "re"), ("co", "st"), ("co", "wn"), ("com", "mon"), ("con", "t"),
    ("dis", "c"), ("dis", "h"), ("dis", "k"), ("dis", "plac"), ("ef", "fect"), ("ex", "act"),
    ("ex", "am"), ("ex", "it"), ("il", "l"), ("im", "age"), ("of", "f"),
    ("of", "fer"), ("op", "en"), ("op", "era"), ("op", "ium"), ("op", "t"),
}

# Assimilation rule: if Mode 2 prefix ends in a specific letter, root must start cleanly
_ASSIM_REQ: dict[str, str] = {
    "ac": "c", "acc": "c", "af": "f", "ag": "g", "al": "l", "ap": "p",
    "ar": "r", "as": "s", "at": "t", "col": "l", "cor": "r", "dif": "f",
    "ef": "f", "il": "l", "ir": "r", "oc": "c", "of": "f", "op": "p",
    "suc": "c", "sup": "p", "sus": "s",
}

# OCR-corrupted rare/garbled glyphs observed in raw PDF extractions (skip segment or sanitize)
_OCR_BAD_CHARS = set("龐潲溅舅「」『』〔〕【】《》“”\"'å齟阡亻凤·•刁彳亍孓伍谊刂")
_OCR_BAD_SUBSTRS = (
    "小理", "厂副", "分离子", "配录", "近 U", "作 E", "柜 i", "湘当", "咼潮",
    "扌巴", "d3ens", "z1d3", "巧词", "巧记", "同根", "0 「", "bu 、", "类哋",
    "忪地", "凇散", "恶忌", "异汶", "吱视", "照舅", "含暗衣", "发替", "發替",
    "宀见", "定罪，服刑囚犯", "伍就职", "朊生产", "凌克话筒", "蹭加", "专地",
    "日首刁孓", "彳亍束刂", "束刂",
)


# Clean known-root Chinese glosses for crisp display
def _clean_gloss(text: str, max_len: int = 12) -> str:
    """Extract a concise, clean Chinese gloss from a dictionary meaning string."""
    if not text:
        return ""
    s = str(text)
    # Strip trailing dictionary notes / IPA blocks leaked by OCR
    s = re.split(r"(?:巧词|巧记|同根|记忆|助记|谐音|派生词?)\s*", s)[0]
    s = re.sub(r"(?:英|美)\s*[，,：:]?\s*/[^/]*/?", " ", s)
    s = re.sub(r"/[^/\n]{2,35}/", " ", s)
    # Remove bracketed content (including Chinese OCR brackets)
    s = re.sub(r"<[^>]*>|（[^）]*）|\([^)]*\)|\[[^\]]*\]|【[^】]*】|〔[^〕]*〕", " ", s)
    # Remove glued POS markers (including `分隔间n.`, `ad 直接地`, `vt.`)
    s = re.sub(r"(?:^|[\s，,；;。])(?:vt|vi|n|v|adj|adv|ad|prep|conj|pron|num|int|art|aux)\.\s*", " ", s, flags=re.I)
    s = re.sub(r"(?<=[\u4e00-\u9fff])(?:vt|vi|adj|adv|n|v)\.(?=$|[\s；;，,。])", "", s, flags=re.I)
    s = re.sub(r"^\s*(?:ad|vt|vi|adj|adv|n|v)\s+(?=[\u4e00-\u9fff])", "", s, flags=re.I)
    # Remove stray quotes/brackets/OCR dots
    s = s.replace("：", "；").replace(":", "；").replace("`", "；")
    s = re.sub(r"[·•]{2,}|[a-zA-Z0-9]+/[a-zA-Z0-9]+|['\"“”‘’「」『』\[\]]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" ；;，,。、.!?/\\·")
    # Split on semicolon/comma and keep first 1-2 clean Chinese segments
    parts = [p.strip(" ；;，,。、.!?/\\·") for p in re.split(r"[；;，,。]", s) if p.strip()]
    clean_parts: list[str] = []
    for p in parts:
        if not re.search(r"[\u4e00-\u9fff]", p):
            continue
        if len(p) > 14:
            continue
        if any(ch in _OCR_BAD_CHARS for ch in p):
            continue
        # Reject leaked ASCII/digits/mixed OCR noise
        if re.search(r"[0-9]|[a-zA-Z]{2,}|(?<=[\u4e00-\u9fff\s])[a-zA-Z](?=[\u4e00-\u9fff\s])|一\s*$", p):
            continue
        # Also reject single stray ASCII letter remaining anywhere in the segment
        if re.search(r"[a-zA-Z]", p):
            continue
        p = re.sub(r"\s+", "", p).strip("、")
        if any(sub in p for sub in _OCR_BAD_SUBSTRS):
            continue
        if not p or len(p) < 2 or p in {"英", "美"}:
            continue
        clean_parts.append(p)
        if len(clean_parts) >= 1 and len("，".join(clean_parts)) >= 3:
            break
        if len(clean_parts) >= 2:
            break
    out = "，".join(clean_parts)
    if len(out) > max_len:
        out = clean_parts[0][:max_len]
    return out


def _format_base_and_suffix(base: str, base_gloss: str, suff: str, suff_gloss: str, kind: str) -> str:
    """Format `base(gloss) + -suffix(gloss)` without double-counting stem letters."""
    if kind == "ify" and suff == "ification" and base.endswith("ify"):
        return f"{base}({base_gloss}，去y变ic) + -ation({suff_gloss})"
    if kind in {"ize", "ise"} and suff in {"ization", "isation"} and base.endswith(("ize", "ise")):
        return f"{base}({base_gloss}，去e) + -ation({suff_gloss})"
    if kind in {"able", "ible"} and suff in {"ability", "ibility"} and base.endswith(("able", "ible")):
        return f"{base}({base_gloss}，ble→bil) + -ity({suff_gloss})"
    if kind == "ic" and suff == "ically" and base.endswith("ic"):
        return f"{base}({base_gloss}) + -ally({suff_gloss})"
    if kind == "ic" and suff == "ical" and base.endswith("ic"):
        return f"{base}({base_gloss}) + -al({suff_gloss})"
    if kind == "ion" and suff == "ion" and base.endswith("e"):
        return f"{base}({base_gloss}，去e) + -ion({suff_gloss})"
    return f"{base}({base_gloss}) + -{suff}({suff_gloss})"


def _is_valid_known_base(base: str, known_words: dict[str, Any]) -> bool:
    """Check whether a candidate base word is a clean, trustworthy entry in known_words."""
    if not base or not base.isalpha() or not base.isascii():
        return False
    if len(base) < 3:
        return False
    if len(base) == 3 and base not in SAFE_3LETTER_BASES:
        return False
    entry = known_words.get(base)
    if not entry:
        return False
    if isinstance(entry, dict):
        meaning = str(entry.get("meaning") or "")
        gloss = _clean_gloss(meaning)
        if not gloss:
            return False
        # Reject OCR typo base words whose meaning is clearly truncated junk
        if re.search(r"于一个手|这样就会对|认刂|詳臼", meaning):
            return False
    return True


def _get_base_gloss(base: str, known_words: dict[str, Any]) -> str:
    if base in BASE_GLOSS_OVERRIDES:
        return BASE_GLOSS_OVERRIDES[base]
    entry = known_words.get(base)
    if isinstance(entry, dict):
        return _clean_gloss(entry.get("meaning") or "")
    if isinstance(entry, str):
        return _clean_gloss(entry)
    return ""


def _candidate_bases_for_suffix(stem: str, kind: str) -> list[str]:
    """Generate linguistically standard base candidates for a stripped stem."""
    cands: list[str] = []
    if not stem or len(stem) < 2:
        return cands

    if kind == "ify":
        # rectification -> rectif + ication -> rectify
        cands.append(stem + "ify")
        return cands

    if kind == "ize":
        cands.append(stem + "ize")
        return cands

    if kind == "ise":
        cands.append(stem + "ise")
        return cands

    if kind == "able":
        cands.append(stem + "able")
        return cands

    if kind == "ible":
        cands.append(stem + "ible")
        return cands

    if kind == "ic":
        cands.append(stem + "ic")
        return cands

    if kind == "cy":
        # redundancy -> redundan + cy -> redundant; urgency -> urgen + cy -> urgent; privacy -> priva + cy -> private
        if stem.endswith("an"):
            cands.append(stem + "t")
        if stem.endswith("en"):
            cands.append(stem + "t")
        if stem.endswith("a"):
            cands.append(stem + "te")
        cands.append(stem)
        return cands

    if kind == "ant_ence":
        # adherence -> adher + ence -> adhere; absence -> abs + ence -> absent; dominance -> domin + ance -> dominant
        # acceptance -> accept + ance -> accept
        cands.append(stem)
        cands.append(stem + "e")
        cands.append(stem + "t")
        cands.append(stem + "nt")
        if stem.endswith("i"):
            cands.append(stem[:-1] + "y")
        return cands

    if kind == "ion":
        # abbreviation -> abbreviat + ion -> abbreviate; degeneration -> degenerat + ion -> degenerate
        # act + ion -> act; abstraction -> abstract + ion -> abstract
        cands.append(stem)
        cands.append(stem + "e")
        if stem.endswith("at"):
            cands.append(stem + "e")
        return cands

    if kind == "tion":
        # adoption -> adopt + ion (handled above); description -> ? skip irregular
        cands.append(stem + "t")
        cands.append(stem + "te")
        return cands

    if kind == "sion":
        # decision -> ? skip irregular; confusion -> confuse
        cands.append(stem + "se")
        cands.append(stem + "d")
        cands.append(stem + "de")
        return cands

    if kind == "ly":
        cands.append(stem)
        cands.append(stem + "e")
        # simply -> simp + ly -> simple; probably -> probab + ly -> probable
        if stem.endswith(("bl", "pl", "gl", "tl", "dl", "fl", "cl")):
            cands.append(stem + "e")
        # happily -> happi + ly -> happy
        if stem.endswith("i"):
            cands.append(stem[:-1] + "y")
        # truly -> tru + ly -> true; wholly -> whol + ly -> whole
        if stem.endswith("l"):
            cands.append(stem + "le")
        # basically -> basic + al + ly (handled via -ically)
        return cands

    if kind == "er":
        cands.append(stem)
        cands.append(stem + "e")
        if stem.endswith("i"):
            cands.append(stem[:-1] + "y")
        # runner -> runn + er -> run (de-double consonant)
        if len(stem) >= 4 and stem[-1] == stem[-2] and stem[-1] not in "lsz":
            cands.append(stem[:-1])
        return cands

    if kind == "ed":
        cands.append(stem)
        cands.append(stem + "e")
        if stem.endswith("i"):
            cands.append(stem[:-1] + "y")
        if len(stem) >= 4 and stem[-1] == stem[-2] and stem[-1] not in "lsz":
            cands.append(stem[:-1])
        return cands

    if kind == "en":
        cands.append(stem)
        if len(stem) >= 4 and stem[-1] == stem[-2] and stem[-1] not in "lsz":
            cands.append(stem[:-1])
        return cands

    # Default 'std': direct, drop silent 'e', y->i, consonant de-doubling
    cands.append(stem)
    cands.append(stem + "e")
    if stem.endswith("i"):
        cands.append(stem[:-1] + "y")
    if len(stem) >= 4 and stem[-1] == stem[-2] and stem[-1] not in "lsz":
        cands.append(stem[:-1])
    # activate -> activ + ate -> active
    if stem.endswith("iv"):
        cands.append(stem + "e")
    # advisable -> advis + able -> advise (already covered by stem + 'e')
    # reconciliation -> reconcili + ation -> reconcile
    if stem.endswith("ili"):
        cands.append(stem[:-1] + "e")
    # abbreviation -> already covered by -ion
    return cands


def _check_prefix_allowed(prefix: str, full_word: str, base: str) -> bool:
    if full_word in PREFIX_FALSE_POSITIVES.get(prefix, set()):
        return False
    if base in PREFIX_FALSE_POSITIVES.get(prefix, set()) and prefix == "re":
        return False
    # `in-` / `im-` / `il-` / `ir-` sanity: avoid stripping `in-` from ordinary non-negative verbs/nouns
    if prefix == "im" and not base.startswith(("m", "p", "b")):
        return False
    if prefix == "il" and not base.startswith("l"):
        return False
    if prefix == "ir" and not base.startswith("r"):
        return False
    if prefix == "in" and base.startswith(("m", "p", "b", "l", "r")):
        # English negative `in-` assimilates before m/p/b/l/r (except loanwords like `inroad`)
        if full_word not in {"inroad", "inland", "inlet", "inmate", "inlay"}:
            return False
    if prefix == "re" and base.startswith("e") and len(base) <= 3:
        return False
    return True


def _prefix_gloss(prefix: str, default_gloss: str, full_word: str) -> str:
    if prefix in {"in", "im"}:
        if full_word in IN_SPATIAL_WORDS:
            return "处于/进入"
        return "否定"
    return default_gloss


def _try_mode1_suffix(
    w: str,
    target_gloss: str,
    known_words: dict[str, Any],
) -> dict[str, str] | None:
    """Mode 1A: exact base + suffix."""
    for suff, suff_gloss, kind in MODE1_SUFFIXES:
        if not w.endswith(suff):
            continue
        if w in SUFFIX_BLOCKLIST.get(suff, set()):
            continue
        stem = w[: -len(suff)]
        if len(stem) < 2:
            continue
        # Special guard for -al on words ending in -ual/-ical (prefer longer suffix)
        if suff == "al" and (w.endswith("ical") or w.endswith("ual")):
            continue
        # Special guard for -able/-ible -> don't leave tiny nonsense stem
        if suff in {"able", "ible"} and len(stem) < 3:
            continue
        # Special guard for -er/-or: skip if stem is too short unless clearly agentive (actor, baker, user, etc.)
        if suff in {"er", "or"} and len(stem) < 3:
            continue
        # Special guard for -ion: skip if handled better by -ation/-ition
        if suff == "ion" and len(stem) < 3:
            continue
        # Special guard for -ly: reject adjective-like short stems ending in -l? Handled by candidate
        # Special guard for -s: not in MODE1_SUFFIXES (handled separately only for -ics)

        for cand in _candidate_bases_for_suffix(stem, kind):
            if cand == w:
                continue
            if not _is_valid_known_base(cand, known_words):
                continue
            # Extra semantic/morphological guard for -ion/-tion/-sion/-er/-al
            if suff == "al" and cand in {"fin", "fat", "tot", "vit", "leg", "loc", "mor", "roy", "rur", "met", "pet", "med", "ped"}:
                continue
            if suff in {"er", "or"} and cand in {"show", "flow", "tow", "pow", "bat", "cat", "mat", "rat", "hat", "fat", "lat", "pat", "bet", "let", "set", "met", "bit", "fit", "sit", "dot", "hot", "lot", "pot", "rot", "but", "cut", "gut", "hut", "nut", "put", "art", "ear", "egg", "era", "eye", "war", "car", "bar", "far", "jar", "par", "tar", "air", "her", "low", "new", "now", "own", "raw", "red", "sad", "shy", "win", "all", "arm", "ass", "awe", "ban", "big", "bow", "bug", "cap", "cop", "dim", "dip", "dog", "due", "end", "fan", "fee", "few", "fin", "fix", "fly", "fog", "fun", "fur", "gap", "gas", "get", "gum", "gun", "gym", "hop", "hub", "hug", "ice", "ill", "ink", "ion", "jaw", "jet", "job", "joy", "key", "kid", "kin", "kit", "lab", "lag", "lap", "law", "lay", "leg", "lid", "lie", "lip", "lit", "log", "mad", "man", "map", "mix", "mob", "mod", "mud", "mug", "nap", "net", "nod", "oar", "odd", "off", "oil", "old", "opt", "orb", "ore", "out", "owe", "pad", "pan", "paw", "pay", "pen", "pet", "pie", "pin", "pit", "pop", "pry", "pub", "pun", "rag", "ram", "rap", "ray", "rid", "rig", "rim", "rip", "rob", "rod", "row", "rub", "rug", "run", "sap", "saw", "say", "sea", "see", "sew", "sin", "sip", "ski", "sky", "sly", "sob", "son", "sow", "spa", "spy", "sum", "sun", "tab", "tag", "tan", "tap", "tax", "tea", "ten", "tie", "tin", "tip", "toe", "top", "toy", "try", "tub", "tug", "two", "urn", "van", "vet", "vie", "vow", "wag", "wax", "way", "web", "wed", "wet", "wig", "wit", "woe", "woo", "yes", "yet", "zip", "zoo"}:
                # Only allow unambiguous agentive short words like `actor`
                if not (w in {"actor", "baker", "buyer", "doer", "dyer", "user", "rider", "maker", "saver", "mover", "lover", "giver", "loser", "owner", "layer", "payer", "taxer", "boxer", "joker", "fixer", "mixer", "rower", "sower", "timer", "voter", "waiter"}):
                    continue
            if suff == "ate" and cand in {"activ", "advoc", "dom", "elev", "form", "grad", "oper", "rot", "sed", "st"}:
                continue
            if suff == "ate" and cand not in {"active", "origin", "valid", "liquid", "solid", "humid", "alien", "carbon", "oxygen", "chlorin", "hyphen", "motive", "captive", "native", "value", "margin", "urgent", "design", "signal", "active"} and not w.endswith("ate"):
                continue
            if suff == "ate" and cand == "act":
                continue
            if suff == "age" and cand not in {"short", "drain", "break", "cover", "dos", "dose", "leak", "link", "marry", "mile", "pack", "pass", "patron", "percent", "person", "pill", "plum", "post", "shrink", "spoil", "stop", "store", "tunn", "use", "wast", "waste", "wreck", "bond", "coin", "coin", "dock", "haul", "line", "lord", "mile", "orphan", "peer", "pound", "volt", "yard"}:
                continue
            if suff == "ed" and not w.endswith("ed"):
                continue
            if suff == "ed" and len(w) <= 5 and cand not in SAFE_3LETTER_BASES:
                continue
            if suff == "en" and cand not in {"broad", "dark", "deep", "fast", "flat", "fresh", "glad", "gold", "hard", "haste", "height", "length", "less", "light", "loose", "mad", "moist", "neat", "quick", "red", "ripe", "rough", "sad", "sharp", "short", "sick", "slack", "smart", "soft", "stiff", "straight", "strength", "sweet", "thick", "threat", "tight", "tough", "waken", "weak", "white", "wide", "wood", "wool", "worse"}:
                continue
            if suff == "ary" and cand not in {"bound", "comment", "compliment", "custom", "diet", "element", "fragment", "legend", "moment", "parliament", "planet", "rudiment", "second", "vision", "volunt", "imagine", "document", "honor", "mission", "prime", "revolution", "salute", "second", "station"}:
                continue
            if suff == "ory" and cand not in {"advis", "advise", "compuls", "congratulat", "contradict", "dedic", "direct", "explanat", "introduct", "mandat", "migrat", "obligat", "observat", "preparat", "prohibit", "satisfact", "sens", "sense", "supervis"}:
                continue
            if suff == "ure" and cand not in {"clos", "close", "compos", "compose", "depart", "disclos", "disclose", "enclos", "enclose", "expos", "expose", "fail", "fix", "forfeit", "furnit", "leis", "mix", "moist", "pleas", "please", "press", "seiz", "seize", "sign", "signat"}:
                continue
            if suff == "ic" and cand in {"pub", "top", "pan", "log", "mag", "bas", "com", "cub", "cyn", "eth", "mus", "opt", "son", "ton", "tox"}:
                continue
            if suff == "er" and w in {"drawer", "shower", "tower", "flower", "power", "butter", "batter", "bitter", "better", "letter", "matter", "corner", "number", "member", "summer", "winter", "dinner", "finger", "hunger", "danger", "anger", "water", "paper", "river", "silver", "liver", "cover", "fever", "never", "ever", "over", "under", "after", "enter", "alter", "outer", "inner", "upper", "lower", "other", "order", "border", "murder", "wonder", "tender", "gender", "render", "master", "sister", "mister"}:
                continue
            if suff == "ment" and cand == "apart":
                continue
            if suff == "ion" and cand in {"act", "dict", "nat", "not", "mot", "pot", "opt", "rat"} and w not in {"action"}:
                continue
            if suff == "ation" and cand in {"rot", "rat", "not", "nat", "pot", "opt", "cat", "mat", "hat", "bat", "pat", "fat", "sat", "tar", "car", "bar", "jar", "war", "man", "can", "pan", "fan", "van", "ban", "tan"}:
                continue
            if suff == "cy" and cand == "fan":
                continue
            if suff == "ly" and w in {"barely", "likely", "lively", "lovely", "lonely", "timely", "homely", "namely", "merely", "rarely", "purely", "sorely", "surely", "widely", "wholly"}:
                pass  # these ARE valid derivations!
            if suff == "ly" and cand in {"on", "re", "al", "ho", "ug", "si", "da", "ea"}:
                continue
            if suff == "al" and w == "additional":
                pass
            if suff == "al" and w in {"mineral", "several", "general", "natural", "central", "federal", "funeral", "liberal", "literal", "logical", "magical", "musical", "optical", "typical"}:
                if w not in {"natural", "logical", "magical", "musical", "optical", "typical"}:
                    continue
            if suff == "able" and w == "preferable":
                pass
            if suff == "able" and cand == "not":
                continue  # prevent notable -> not + able!
            if suff == "able" and cand == "cap":
                continue  # prevent capable -> cap + able!
            if suff == "able" and cand == "en":
                continue
            if suff == "able" and cand == "un":
                continue
            if suff == "able" and cand == "st":
                continue
            if suff == "able" and cand == "port":
                continue  # portable -> port(携带) not port(港口)
            if suff == "able" and cand == "suit":
                pass
            if suff == "able" and cand == "eat":
                pass
            if suff == "able" and cand == "read":
                pass
            if suff == "able" and cand == "pay":
                pass
            if suff == "able" and cand == "tax":
                pass
            if suff == "able" and cand == "use":
                pass
            if suff == "able" and cand == "say":
                continue
            if suff == "able" and cand == "see":
                continue
            if suff == "able" and cand == "lie":
                continue
            if suff == "able" and cand == "via":
                continue

            base_gloss = _get_base_gloss(cand, known_words)
            if not base_gloss:
                continue
            tail = f" -> {target_gloss}。" if target_gloss else "。"
            body = _format_base_and_suffix(cand, base_gloss, suff, suff_gloss, kind)
            return {
                "analysis": f"{body}{tail}",
                "analysis_type": "派生",
            }
    return None


def _try_mode1_prefix(
    w: str,
    target_gloss: str,
    known_words: dict[str, Any],
) -> dict[str, str] | None:
    """Mode 1B: exact prefix + base."""
    for pref, pref_gloss in MODE1_PREFIXES:
        if not w.startswith(pref):
            continue
        base = w[len(pref):]
        if len(base) < 3:
            continue
        if not _check_prefix_allowed(pref, w, base):
            continue
        if not _is_valid_known_base(base, known_words):
            continue
        base_gloss = _get_base_gloss(base, known_words)
        if not base_gloss:
            continue
        p_gloss = _prefix_gloss(pref, pref_gloss, w)
        tail = f" -> {target_gloss}。" if target_gloss else "。"
        return {
            "analysis": f"{pref}-({p_gloss}) + {base}({base_gloss}){tail}",
            "analysis_type": "派生",
        }
    return None


def _try_mode1_circumfix(
    w: str,
    target_gloss: str,
    known_words: dict[str, Any],
) -> dict[str, str] | None:
    """Mode 1C: exact prefix + base + suffix (e.g. inaccessible, indebted, unpredictable)."""
    for pref, pref_gloss in MODE1_PREFIXES:
        if not w.startswith(pref):
            continue
        rest = w[len(pref):]
        if len(rest) < 5:
            continue
        if w in PREFIX_FALSE_POSITIVES.get(pref, set()):
            continue
        for suff, suff_gloss, kind in MODE1_SUFFIXES:
            if not rest.endswith(suff):
                continue
            if rest in SUFFIX_BLOCKLIST.get(suff, set()) or w in SUFFIX_BLOCKLIST.get(suff, set()):
                continue
            stem = rest[: -len(suff)]
            if len(stem) < 3:
                continue
            if suff == "al" and (rest.endswith("ical") or rest.endswith("ual")):
                continue
            if suff == "ed" and w not in IN_SPATIAL_WORDS and pref not in {"un", "mis", "over", "under", "dis", "re", "pre", "sub"}:
                continue
            if suff == "en" and stem not in {"broad", "dark", "deep", "fast", "flat", "fresh", "hard", "less", "light", "loose", "quick", "sharp", "short", "soft", "stiff", "sweet", "thick", "tight", "weak", "wide"}:
                continue
            if suff == "ate" and stem not in {"active", "origin", "valid", "liquid", "solid", "humid", "alien", "margin", "design", "signal"}:
                continue
            for cand in _candidate_bases_for_suffix(stem, kind):
                if cand == rest or cand == w:
                    continue
                if not _check_prefix_allowed(pref, w, cand):
                    continue
                if not _is_valid_known_base(cand, known_words):
                    continue
                if suff == "able" and cand in {"not", "cap", "en", "un", "st", "port", "via", "say", "see"}:
                    continue
                if suff == "er" and len(cand) < 4:
                    continue
                if suff == "al" and cand in {"fin", "fat", "tot", "vit", "leg", "loc", "mor", "roy", "rur", "met", "pet"}:
                    continue
                base_gloss = _get_base_gloss(cand, known_words)
                if not base_gloss:
                    continue
                p_gloss = _prefix_gloss(pref, pref_gloss, w)
                tail = f" -> {target_gloss}。" if target_gloss else "。"
                body = _format_base_and_suffix(cand, base_gloss, suff, suff_gloss, kind)
                return {
                    "analysis": f"{pref}-({p_gloss}) + {body}{tail}",
                    "analysis_type": "派生",
                }
    return None


def _try_mode2_root_affix(
    w: str,
    target_gloss: str,
    root_hint: str = "",
) -> dict[str, str] | None:
    """
    Mode 2: Strict classical prefix + verified root + suffix covering 100% of `w`
    with zero leftover characters.
    """
    if w in MODE2_WORD_BLOCKLIST or len(w) < 5:
        return None

    # Allow 0 or 1 verified prefix (prefer prefixed splits first)
    pref_options: list[tuple[str, str]] = list(_M2_PREF_SORTED)
    for pref, pref_gloss in pref_options:
        if not w.startswith(pref):
            continue
        after_pref = w[len(pref):]
        if len(after_pref) < 3:
            continue
        # Check assimilation compatibility
        req_start = _ASSIM_REQ.get(pref)
        if req_start and not after_pref.startswith(req_start):
            continue
        for root, root_gloss in _M2_ROOTS_SORTED:
            if not after_pref.startswith(root):
                continue
            if (pref, root) in MODE2_BAD_PAIRS:
                continue
            # Require root length >= 3 and avoid ambiguous 2-char leftovers
            if len(root) < 3:
                continue
            after_root = after_pref[len(root):]
            # Exact suffix match covering 100% of after_root
            for suff, suff_gloss in _M2_SUFF_SORTED:
                if after_root != suff:
                    continue
                # Must be meaningful classical combination (either non-empty suffix or root >= 4)
                if not suff and len(root) < 4:
                    continue
                # Guard against `in-` / `re-` / `de-` / `e-` false hits on short roots
                if pref == "e" and len(root) < 4:
                    continue
                if pref == "co" and not after_pref.startswith(("ag", "opt", "oper", "ord", "exist", "hab", "her", "incid", "val")):
                    continue
                if pref == "ad" and after_pref.startswith(("c", "f", "g", "l", "p", "r", "s", "t")):
                    continue
                # Contextual meaning for `in-` / `im-` / `il-` / `ir-`
                p_gloss = pref_gloss
                if pref in {"in", "im", "il", "ir"}:
                    if w in IN_SPATIAL_WORDS:
                        p_gloss = "向内/使/加强"
                    elif suff in {"able", "ible", "ive", "ent", "ant", "ate", "al", "ity", "ance", "ence"}:
                        p_gloss = "否定/向内"
                parts = [f"{pref}-({p_gloss})", f"{root}({root_gloss})"]
                if suff:
                    label = f"-{suff}({suff_gloss})" if suff_gloss else f"-{suff}"
                    parts.append(label)
                core = " + ".join(parts)
                tail = f" -> {target_gloss}。" if target_gloss else "。"
                return {
                    "analysis": f"{core}{tail}",
                    "analysis_type": "构词",
                }
    return None


def analyze_word(
    word: str,
    meaning: str,
    pos: str,
    known_words: dict[str, dict],
    root_hint: str = "",
) -> dict[str, str] | None:
    """
    Conservative morphological analyzer returning a verified derivation or None.

    Args:
      word: Target English headword.
      meaning: Target Chinese definition string.
      pos: Part-of-speech string (optional, used for guards).
      known_words: Mapping of lowercase base word -> entry dict (with 'meaning').
      root_hint: Optional canonical/raw root hint string.

    Returns:
      {"analysis": "...", "analysis_type": "派生" | "构词"} or None.
    """
    if not word:
        return None
    w = word.strip().lower()
    if len(w) < 4 or not w.isalpha() or not w.isascii():
        return None
    if w in OPAQUE_BLOCKLIST:
        return None

    target_gloss = _clean_gloss(meaning, max_len=14)

    # Guard: -ics academic discipline nouns (e.g. aesthetics -> aesthetic + -s)
    if w.endswith("ics") and len(w) >= 6:
        base_ic = w[:-1]
        if _is_valid_known_base(base_ic, known_words):
            bg = _get_base_gloss(base_ic, known_words)
            if bg:
                tail = f" -> {target_gloss}。" if target_gloss else "。"
                return {
                    "analysis": f"{base_ic}({bg}) + -s(学科名词后缀){tail}",
                    "analysis_type": "派生",
                }

    # Guard: compulsion / repulsion / expulsion / propulsion -> Mode 2 puls(推/驱使) not pulse(脉搏)
    if w in {"compulsion", "repulsion", "expulsion", "propulsion", "impulsion"}:
        res = _try_mode2_root_affix(w, target_gloss, root_hint=root_hint)
        if res:
            return res

    # Priority 1: Mode 1 suffix derivation (avoids `recorder -> re- + corder`, `rectification -> re- + ...`)
    res = _try_mode1_suffix(w, target_gloss, known_words)
    if res:
        return res

    # Priority 2: Mode 1 prefix + base (e.g. immature, overestimate, subdivide)
    res = _try_mode1_prefix(w, target_gloss, known_words)
    if res:
        return res

    # Priority 3: Mode 1 circumfix: prefix + base + suffix (e.g. inaccessible, indebted, unpredictable)
    res = _try_mode1_circumfix(w, target_gloss, known_words)
    if res:
        return res

    # Priority 4: Mode 2 verified classical prefix + root + suffix (zero leftover characters)
    res = _try_mode2_root_affix(w, target_gloss, root_hint=root_hint)
    if res:
        return res

    return None


# Extra productive prefixes supported specifically for verified WordNet derivation edges
_WN_EXTRA_PREFIXES: list[tuple[str, str]] = [
    ("counter", "反对/相对"),
    ("pseudo", "伪/假"),
    ("hyper", "过度/超"),
    ("hypo", "低于/不足"),
    ("micro", "微小"),
    ("macro", "宏观/大"),
    ("multi", "多"),
    ("retro", "向后/回溯"),
    ("extra", "超出/以外"),
    ("ultra", "超过/极端"),
    ("intra", "内部"),
    ("semi", "半"),
    ("post", "在…之后"),
    ("poly", "多"),
    ("mono", "单/一"),
    ("mega", "巨大"),
    ("mini", "微型/小"),
    ("neo", "新"),
    ("bio", "生命/生物"),
    ("en", "使…/置于"),
    ("em", "使…/置于"),
]

_WN_ALL_PREFIXES: list[tuple[str, str]] = sorted(
    MODE1_PREFIXES + _WN_EXTRA_PREFIXES, key=lambda x: -len(x[0])
)

_WN_EXTRA_SUFFIXES: list[tuple[str, str, str]] = [
    ("ee", "被…者", "std"),
    ("ery", "场所/行业/行为", "std"),
    ("y", "名词/形容词后缀", "y"),
]

_WN_ALL_SUFFIXES: list[tuple[str, str, str]] = [
    s for s in MODE1_SUFFIXES if s[0] != "ed"
] + _WN_EXTRA_SUFFIXES
# Keep longest-first ordering while ensuring -ion precedes -tion/-sion (avoids `aggravate + -tion`)
_WN_ALL_SUFFIXES.sort(key=lambda x: (-(4 if x[0] == "ion" else len(x[0])), 0 if x[0] == "ion" else 1))

_WN_COMPARATIVE_ADJ_WORDS: set[str] = {
    "happier", "bigger", "faster", "slower", "taller", "shorter", "stronger",
    "weaker", "older", "younger", "newer", "cheaper", "easier", "harder",
    "warmer", "colder", "heavier", "lighter", "brighter", "darker", "cleaner",
    "dirtier", "larger", "smaller", "longer", "wider", "higher", "lower",
    "closer", "deeper", "sharper", "softer", "richer", "poorer", "safer",
    "smarter", "nicer", "finer", "later", "earlier", "sooner", "simpler",
    "quieter", "louder", "thicker", "thinner", "wetter", "drier", "hotter",
    "fatter", "sadder", "madder", "busier", "prettier", "uglier", "luckier",
    "funnier", "angrier", "braver", "calmer", "clearer", "nearer", "sweeter",
    "purer", "rarer", "surer", "truer", "wiser", "abler", "nobler", "gentler",
    "bitterer", "cleverer", "narrower", "shallower", "greater", "lesser",
    "better", "worse", "farther", "further", "elder", "inner", "outer", "upper",
}


def _pos_has(pos_str: str, tag: str) -> bool:
    if not pos_str:
        return False
    p = pos_str.lower()
    if tag == "adj":
        return bool(re.search(r"\badj\b|\ba\.", p))
    if tag == "n":
        return bool(re.search(r"\bn\b|\bn\.", p))
    if tag == "v":
        return bool(re.search(r"\bv\b|\bvt\b|\bvi\b|\bv\.", p))
    return False


def _is_inflection_pair(w: str, b: str, pos: str, base_pos: str) -> bool:
    """Return True if (w, b) is an inflectional form (plural, 3sg, -ed, -ing, comparative/superlative)."""
    # -ing (progressive/gerund)
    if w.endswith("ing") and (
        w == b + "ing"
        or (b.endswith("e") and w == b[:-1] + "ing")
        or (len(b) >= 3 and w == b + b[-1] + "ing")
        or (b.endswith("ie") and w == b[:-2] + "ying")
    ):
        return True
    # -ed / -ied (past tense / past participle)
    if w.endswith("ed") and (
        w == b + "ed"
        or w == b + "d"
        or (b.endswith("y") and w == b[:-1] + "ied")
        or (len(b) >= 3 and w == b + b[-1] + "ed")
    ):
        return True
    # -s / -es / -ies (plural / 3sg present), excluding -ics academic nouns
    if w.endswith("s") and not (w.endswith("ics") and b == w[:-1]):
        if (
            w == b + "s"
            or w == b + "es"
            or (b.endswith("y") and w == b[:-1] + "ies")
            or (b.endswith("f") and w == b[:-1] + "ves")
            or (b.endswith("fe") and w == b[:-2] + "ves")
        ):
            return True
    # -est / -iest (superlative)
    if w.endswith("est") and (
        w == b + "est"
        or (b.endswith("e") and w == b[:-1] + "est")
        or (b.endswith("y") and w == b[:-1] + "iest")
        or (len(b) >= 3 and w == b + b[-1] + "est")
    ):
        return True
    # -er / -ier (comparative adjective, NOT agentive noun)
    if w.endswith("er") and (
        w == b + "er"
        or (b.endswith("e") and w == b[:-1] + "er")
        or (b.endswith("y") and w == b[:-1] + "ier")
        or (len(b) >= 3 and w == b + b[-1] + "er")
    ):
        if w in _WN_COMPARATIVE_ADJ_WORDS and not _pos_has(pos, "n"):
            return True
        if _pos_has(base_pos, "adj") and not _pos_has(base_pos, "v") and not _pos_has(pos, "n"):
            return True
    return False


def _wn_match_suffix(w: str, b: str, pos: str, base_pos: str) -> tuple[str, str, str] | None:
    """If `w` derives from `b` by a recognized suffix alternation, return (suff, suff_gloss, kind)."""
    for suff, suff_gloss, kind in _WN_ALL_SUFFIXES:
        if not w.endswith(suff):
            continue
        if w in SUFFIX_BLOCKLIST.get(suff, set()):
            continue
        stem = w[: -len(suff)]
        if len(stem) < 2:
            continue
        if suff == "al" and (w.endswith("ical") or w.endswith("ual")):
            continue
        if suff == "y" and b not in {stem, stem + "e"} and len(b) < 5:
            continue
        if suff == "y" and (w.endswith(("ly", "ry", "ty", "cy", "sy", "py")) and not (b == stem or b == stem + "e")):
            continue
        if suff == "y" and not (
            (b == stem and len(b) >= 4)
            or (b == stem + "e" and len(b) >= 5)
        ):
            continue
        # Guard fake base matches on -ation / -ion / -able / -er
        if suff == "ation" and b in {
            "rot", "rat", "not", "nat", "pot", "opt", "cat", "mat", "hat", "bat",
            "pat", "fat", "sat", "tar", "car", "bar", "jar", "war", "man", "can",
            "pan", "fan", "van", "ban", "tan",
        }:
            continue
        if suff == "ion" and b in {"act", "dict", "nat", "not", "mot", "pot", "opt", "rat"} and w != "action":
            continue
        if suff == "able" and b in {"not", "cap", "en", "un", "st", "say", "see", "lie", "via"}:
            continue
        if suff == "er" and _pos_has(base_pos, "adj") and not _pos_has(base_pos, "v") and not _pos_has(pos, "n"):
            continue
        if suff == "en" and b not in {
            "broad", "dark", "deep", "fast", "flat", "fresh", "glad", "gold",
            "hard", "haste", "height", "length", "less", "light", "loose", "mad",
            "moist", "neat", "quick", "red", "ripe", "rough", "sad", "sharp",
            "short", "sick", "slack", "smart", "soft", "stiff", "straight",
            "strength", "sweet", "thick", "threat", "tight", "tough", "weak",
            "white", "wide", "wood", "wool", "worse",
        }:
            continue
        cands = _candidate_bases_for_suffix(stem, kind)
        # Allow -t -> -tion / -ate -> -ator / -de -> -sion / -ze -> -zation etc.
        if b in cands:
            return (suff, suff_gloss, kind)
        # Extra clean case: base ending in -e + -ive/-or/-er/-ion/-ation
        if suff == "ion" and b.endswith("te") and w == b[:-1] + "ion":
            return (suff, suff_gloss, kind)
        if suff == "sion" and b.endswith("de") and w == b[:-2] + "sion":
            return (suff, suff_gloss, kind)
        if suff == "tion" and b.endswith("t") and w == b + "ion":
            return ("ion", suff_gloss, "ion")
        if suff == "ative" and b == stem:
            return (suff, suff_gloss, kind)
        if suff == "er" and w == b + "r" and b.endswith("e"):
            return (suff, suff_gloss, kind)
        if suff == "or" and w == b + "r" and b.endswith("e"):
            return (suff, suff_gloss, kind)
        if suff == "ee" and (w == b + "ee" or (b.endswith("e") and w == b[:-1] + "ee")):
            return (suff, suff_gloss, kind)
    return None


def _wn_format_result(text: str) -> dict[str, str] | None:
    if not text or BOILERPLATE_PHRASE in text:
        return None
    if any(ch in _OCR_BAD_CHARS for ch in text):
        return None
    return {"analysis": text, "analysis_type": "派生"}


def analyze_from_wordnet_base(
    word: str,
    meaning: str,
    pos: str,
    base_word: str,
    base_meaning: str,
    base_pos: str = "",
) -> dict[str, str] | None:
    """
    Build a high-confidence Mode 1 `派生` analysis driven by an Open English
    WordNet curated derivation edge `(word <- base_word)`.

    Strictly verifies a genuine shared stem + recognized affix/alternation
    relationship, rejects inflections (-s/-ed/-ing/-est/adj -er) and unrelated
    or suppletive pairs, prevents suffix double-counting, and sanitizes both
    meanings with `_clean_gloss()`.
    """
    if not word or not base_word:
        return None
    w = word.strip().lower()
    b = base_word.strip().lower()
    if w == b or len(w) < 4 or len(b) < 3:
        return None
    if not (w.isalpha() and w.isascii() and b.isalpha() and b.isascii()):
        return None
    if w in OPAQUE_BLOCKLIST:
        return None

    # Reject pure inflections (-s/-es/-ies/-ed/-ing/-est/comparative -er)
    if _is_inflection_pair(w, b, pos, base_pos):
        return None

    # Base gloss MUST be clean and non-empty (skip OCR-broken/empty base entries)
    base_gloss = BASE_GLOSS_OVERRIDES.get(b) or _clean_gloss(base_meaning)
    if not base_gloss:
        return None
    target_gloss = _clean_gloss(meaning, max_len=14)
    tail = f" -> {target_gloss}。" if target_gloss else "。"

    # Reject reversed direction (word shorter than base_word)
    if len(w) < len(b):
        return None

    # Case 0: -ics academic discipline nouns (e.g. aesthetics <- aesthetic)
    if w.endswith("ics") and b == w[:-1]:
        return _wn_format_result(f"{b}({base_gloss}) + -s(学科名词后缀){tail}")

    # Case 1: Same-length classical alternations
    if len(w) == len(b) + 1 and b.endswith("t") and w == b[:-1] + "ce":
        # absence <- absent, adolescence <- adolescent, obedience <- obedient
        return _wn_format_result(f"{b}({base_gloss}，t→ce) + -ce(名词后缀){tail}")
    if len(w) == len(b):
        if b.endswith("ce") and w == b[:-2] + "se":
            return _wn_format_result(f"{b}({base_gloss}，ce→se动词化){tail}")
        if b.endswith("sis") and w == b[:-3] + "ze":
            return _wn_format_result(f"{b}({base_gloss}，sis→ze动词化){tail}")
        if b.endswith("sis") and w == b[:-3] + "se":
            return _wn_format_result(f"{b}({base_gloss}，sis→se动词化){tail}")
        return None

    # Case 1b: Common classical spelling alternations on WordNet edges
    if b.endswith("ear") and w == b[:-3] + "arent":
        # apparent <- appear
        return _wn_format_result(f"{b}({base_gloss}，ear→ar) + -ent(形容词后缀){tail}")
    if b.endswith("ty") and w == b[:-2] + "ous":
        # atrocious <- atrocity
        return _wn_format_result(f"{b}({base_gloss}，去ty) + -ous(形容词后缀){tail}")
    if b.endswith("er") and w == b + "istic":
        # characteristic <- character
        return _wn_format_result(f"{b}({base_gloss}) + -istic(形容词后缀){tail}")
    if w == b + "eer":
        # auctioneer <- auction
        return _wn_format_result(f"{b}({base_gloss}) + -eer(从业者名词后缀){tail}")
    if b.endswith("ical") and w == b[:-4] + "istry":
        # chemistry <- chemical
        return _wn_format_result(f"{b}({base_gloss}，去ical) + -istry(学科名词后缀){tail}")
    if b.endswith("ist") and w == b[:-3] + "istry":
        # chemistry <- chemist
        return _wn_format_result(f"{b}({base_gloss}，去ist) + -istry(学科名词后缀){tail}")
    if b.endswith("ic") and w == b[:-2] + "istry":
        return _wn_format_result(f"{b}({base_gloss}，去ic) + -istry(学科名词后缀){tail}")
    if b.endswith("y") and len(b) > 4 and w == b[:-1] + "ic":
        return _wn_format_result(f"{b}({base_gloss}，去y) + -ic(形容词后缀){tail}")
    if b.endswith("al") and w == b[:-2] + "ally":
        return _wn_format_result(f"{b}({base_gloss}) + -ly(副词后缀){tail}")
    if w == b + "ter" and len(b) == 3:
        # batter <- bat
        return _wn_format_result(f"{b}({base_gloss}，双写{b[-1]}) + -er(动作/器具){tail}")

    # Case 2: Exact base + suffix (with spelling alternations & no double-counting)
    if b.endswith("de") and w == b[:-2] + "sion":
        return _wn_format_result(f"{b}({base_gloss}，去de) + -sion(名词后缀){tail}")
    sm = _wn_match_suffix(w, b, pos, base_pos)
    if sm:
        suff, suff_gloss, kind = sm
        body = _format_base_and_suffix(b, base_gloss, suff, suff_gloss, kind)
        return _wn_format_result(f"{body}{tail}")

    # Case 3: Exact prefix + base
    for pref, pref_gloss in _WN_ALL_PREFIXES:
        if not w.startswith(pref):
            continue
        if w[len(pref):] != b:
            continue
        if not _check_prefix_allowed(pref, w, b):
            continue
        if pref in {"en", "em"}:
            if pref == "em" and not b.startswith(("b", "p", "m")):
                continue
            if pref == "en" and b.startswith(("b", "p", "m")):
                continue
            if w in {"enable", "enact", "endure", "engage", "engine", "enjoy", "enough", "ensure", "entire", "entitle", "entity"} and w not in {"enable", "enact", "entitle"}:
                continue
        p_gloss = _prefix_gloss(pref, pref_gloss, w)
        return _wn_format_result(f"{pref}-({p_gloss}) + {b}({base_gloss}){tail}")

    # Case 4: Exact prefix + base + suffix
    for pref, pref_gloss in _WN_ALL_PREFIXES:
        if not w.startswith(pref):
            continue
        rest = w[len(pref):]
        if len(rest) <= len(b):
            continue
        if w in PREFIX_FALSE_POSITIVES.get(pref, set()):
            continue
        if not _check_prefix_allowed(pref, w, b):
            continue
        if pref in {"en", "em"}:
            if pref == "em" and not b.startswith(("b", "p", "m")):
                continue
            if pref == "en" and b.startswith(("b", "p", "m")):
                continue
        sm = _wn_match_suffix(rest, b, pos, base_pos)
        if sm:
            suff, suff_gloss, kind = sm
            p_gloss = _prefix_gloss(pref, pref_gloss, w)
            body = _format_base_and_suffix(b, base_gloss, suff, suff_gloss, kind)
            return _wn_format_result(f"{pref}-({p_gloss}) + {body}{tail}")

    return None


# ==============================================================================
# 3b. Assigned-root, inflection, and explicit hyphen-compound origin analyzers
# ==============================================================================
_ASSIGNED_ROOT_KV_RE = re.compile(r"([a-zA-Z0-9/\s,\-]+?)\s+([\u4e00-\u9fa5].+)$")
_EXCHANGE_CODE_LABELS: dict[str, str] = {
    "p": "过去式",
    "d": "过去分词",
    "i": "现在分词/动名词",
    "s": "复数形式",
    "3": "第三人称单数",
    "r": "比较级",
    "t": "最高级",
}


def analyze_from_assigned_root(
    word: str,
    meaning: str,
    pos: str,
    group: str,
    root: str,
) -> dict[str, str] | None:
    """
    Generate a concise, rigorous analysis for a word that ALREADY carries a
    verified canonical `group` and `root` (756 low-hanging pending words).
    Never fabricates fake stems and skips scene topics / ungrouped entries.
    """
    if not word or not root:
        return None
    g = (group or "").strip()
    r = (root or "").strip()
    if not g or "未归族" in g or "场景专题" in g:
        return None
    if any(ch in _OCR_BAD_CHARS for ch in r):
        return None
    target_gloss = _clean_gloss(meaning, max_len=14)
    tail = f" -> {target_gloss}。" if target_gloss else "。"

    # Already a structured '+' morphological breakdown, e.g. 'acu(针) + punct(刺)' or 'af- + fili 子女/附属'
    if "+" in r:
        if re.search(r"[（(][\u4e00-\u9fa5]", r):
            text = f"{r}{tail}"
            a_type = "构词"
        else:
            # e.g. 'af- + fili 子女/附属' -> keep concise and clear
            text = f"构词 {r}{tail}"
            a_type = "构词"
    # Prefix-only group 81-84, e.g. 're- 返回/一再'
    elif re.match(r"^【8[1-4]\.", g) or re.match(r"^[a-z]{1,6}-\s", r):
        m_p = _ASSIGNED_ROOT_KV_RE.match(r)
        if m_p:
            pfx, p_gloss = m_p.group(1).strip(), m_p.group(2).strip()
            text = f"含前缀 {pfx}（{p_gloss}），结合词干演变而来{tail}"
        else:
            text = f"归属前缀族 {r}{tail}"
        a_type = "构词"
    # Standard root family, e.g. 'flu / flux / fluid 流/流动/溢出'
    else:
        m_r = _ASSIGNED_ROOT_KV_RE.match(r)
        if m_r:
            r_form, r_gloss = m_r.group(1).strip(), m_r.group(2).strip()
            text = f"词根 {r_form}（{r_gloss}）{tail}"
        else:
            text = f"词根 {r}{tail}"
        a_type = "构词"

    if BOILERPLATE_PHRASE in text or any(ch in _OCR_BAD_CHARS for ch in text):
        return None
    if len(text) < 10:
        return None
    return {"analysis": text, "analysis_type": a_type}


def analyze_inflection(
    word: str,
    meaning: str,
    base_word: str,
    base_meaning: str,
    exchange: str = "",
) -> dict[str, str] | None:
    """Explain an inflectional form (plural, past tense, participle) via its lemma."""
    w = (word or "").strip().lower()
    b = (base_word or "").strip().lower()
    if not w or not b or w == b or not b.isalpha():
        return None
    base_gloss = BASE_GLOSS_OVERRIDES.get(b) or _clean_gloss(base_meaning, max_len=12)
    if not base_gloss:
        return None
    target_gloss = _clean_gloss(meaning, max_len=14)
    label = "屈折变形"
    if exchange:
        if re.search(r"(?:^|/)p:" + re.escape(w) + r"(?:/|$)", exchange):
            label = "过去式"
        elif re.search(r"(?:^|/)d:" + re.escape(w) + r"(?:/|$)", exchange):
            label = "过去分词"
        elif re.search(r"(?:^|/)i:" + re.escape(w) + r"(?:/|$)", exchange):
            label = "现在分词/形容词化"
        elif re.search(r"(?:^|/)s:" + re.escape(w) + r"(?:/|$)", exchange):
            label = "复数形式"
    if w.endswith("ing") and label == "屈折变形":
        label = "现在分词/动名词"
    elif w.endswith("ed") and label == "屈折变形":
        label = "过去分词/形容词化"
    elif w.endswith("s") and not w.endswith("ss") and label == "屈折变形":
        label = "复数形式"
    tail = f" -> {target_gloss}。" if target_gloss else "。"
    text = f"由原形 {b}（{base_gloss}）{label}演变而来{tail}"
    if BOILERPLATE_PHRASE in text or any(ch in _OCR_BAD_CHARS for ch in text):
        return None
    return {"analysis": text, "analysis_type": "派生"}


def analyze_hyphen_compound(
    word: str,
    meaning: str,
    parts_gloss: dict[str, str],
) -> dict[str, str] | None:
    """Only decompose EXPLICIT hyphenated compounds (never unhyphenated guesses like ashore)."""
    hw = (word or "").strip().lower()
    if "-" not in hw:
        return None
    parts = [p for p in hw.split("-") if p]
    if len(parts) < 2:
        return None
    rendered = []
    for p in parts:
        g = _clean_gloss(parts_gloss.get(p, ""), max_len=10)
        rendered.append(f"{p}({g})" if g else p)
    target_gloss = _clean_gloss(meaning, max_len=14)
    tail = f" -> {target_gloss}。" if target_gloss else "。"
    text = f"合成词：{' + '.join(rendered)}{tail}"
    if BOILERPLATE_PHRASE in text or any(ch in _OCR_BAD_CHARS for ch in text):
        return None
    return {"analysis": text, "analysis_type": "复合"}


# ==============================================================================
# 4. Self-test suite (32+ tricky cases + 18+ WordNet-base cases)
# ==============================================================================
def _run_self_test() -> int:
    # Build minimal reliable known_words fixture (plus real words_data.js if present)
    sample_known: dict[str, dict[str, str]] = {
        "access": {"meaning": "接近；进入"},
        "reconcile": {"meaning": "调解，和解"},
        "redundant": {"meaning": "多余的，冗余的"},
        "prefer": {"meaning": "更喜欢，偏爱"},
        "advise": {"meaning": "建议，劝告"},
        "record": {"meaning": "记录，录制"},
        "rectify": {"meaning": "纠正，校正"},
        "degenerate": {"meaning": "退化，堕落"},
        "debt": {"meaning": "债务，欠款"},
        "mature": {"meaning": "成熟的"},
        "estimate": {"meaning": "估计，评估"},
        "divide": {"meaning": "划分，分割"},
        "active": {"meaning": "活跃的，积极的"},
        "abbreviate": {"meaning": "缩写，缩短"},
        "affix": {"meaning": "粘上；词缀"},
        "adhere": {"meaning": "遵守，坚持"},
        "predict": {"meaning": "预测，预言"},
        "accept": {"meaning": "接受"},
        "abstract": {"meaning": "抽象的"},
        "absurd": {"meaning": "荒谬的"},
        "act": {"meaning": "行动，表演"},
        "actual": {"meaning": "实际的"},
        "addition": {"meaning": "增加，附加"},
        "affiliate": {"meaning": "使隶属"},
        "affirm": {"meaning": "断言，证实"},
        "agitate": {"meaning": "煽动，搅动"},
        "close": {"meaning": "关闭"},
        "aesthetic": {"meaning": "审美的，美学的"},
        "float": {"meaning": "漂浮"},
        "show": {"meaning": "展示"},
        "flow": {"meaning": "流动"},
        "mark": {"meaning": "标记"},
        "kind": {"meaning": "仁慈的"},
        "able": {"meaning": "能够"},
        "part": {"meaning": "部分"},
        "fine": {"meaning": "好的"},
        "sure": {"meaning": "确定"},
        "note": {"meaning": "注意"},
        "sign": {"meaning": "符号"},
        "form": {"meaning": "形式"},
        "use": {"meaning": "使用"},
        "try": {"meaning": "尝试"},
        "day": {"meaning": "天"},
        "busy": {"meaning": "忙碌的"},
        "happy": {"meaning": "快乐的"},
        "simple": {"meaning": "简单的"},
        "true": {"meaning": "真实的"},
        "disclose": {"meaning": "揭露，公开"},
        "generate": {"meaning": "产生，生成"},
        "generation": {"meaning": "一代，产生"},
        "cord": {"meaning": "绳索"},
        "amplify": {"meaning": "放大，增强"},
        "chronic": {"meaning": "慢性的"},
    }

    # Test cases: (word, meaning, pos, should_match, forbidden_substrings, required_substrings)
    cases: list[tuple[str, str, str, bool, list[str], list[str]]] = [
        ("inaccessible", "难以接近的；无法达到的", "adj.", True, [], ["in-(否定)", "access(", "-ible"]),
        ("reconciliation", "调解，和解", "n.", True, ["re-("], ["reconcile("]),
        ("redundancy", "冗余，多余", "n.", True, ["re-("], ["redundant(", "-cy"]),
        ("preferable", "更可取的", "adj.", True, [], ["prefer(", "-able"]),
        ("advisable", "明智的，可取的", "adj.", True, [], ["advise(", "-able"]),
        ("recorder", "录音机，记录者", "n.", True, ["re-("], ["record(", "-er"]),
        ("rectification", "纠正，整顿", "n.", True, ["re-(", "-ification"], ["rectify(", "去y变ic", "-ation"]),
        ("amplification", "扩大，增强", "n.", True, ["-ification"], ["amplify(", "去y变ic", "-ation"]),
        ("chronically", "慢性地", "adv.", True, ["-ically"], ["chronic(", "-ally"]),
        ("degeneration", "退化，堕落", "n.", True, ["de-(向下"], ["degenerate("]),
        ("indebted", "负债的；感激的", "adj.", True, ["否定"], ["in-(处于/进入)", "debt("]),
        ("immature", "不成熟的", "adj.", True, [], ["im-(否定)", "mature("]),
        ("overestimate", "高估", "vt.", True, [], ["over-(过度", "estimate("]),
        ("subdivide", "细分，再分", "vt.", True, [], ["sub-", "divide("]),
        ("unpredictable", "不可预测的", "adj.", True, [], ["un-(否定", "predict(", "-able"]),
        ("activate", "激活，使活化", "vt.", True, [], ["active(", "-ate"]),
        ("abbreviation", "缩写，缩略词", "n.", True, [], ["abbreviate(", "-ion"]),
        ("affixation", "附加法", "n.", True, [], ["affix(", "-ation"]),
        ("adherence", "遵守，坚持", "n.", True, [], ["adhere(", "-ence"]),
        ("disclosure", "揭露，公开", "n.", True, [], ["disclose("]),
        ("aesthetics", "美学", "n.", True, [], ["aesthetic(", "-s"]),
        ("accelerate", "加速，促进", "vt.", True, [], ["ac-", "celer(", "-ate"]),
        # MUST return None (zero fake splits!)
        ("abide", "遵守；容忍", "vi.", False, [], []),
        ("cricket", "板球；蟋蟀", "n.", False, [], []),
        ("cat", "猫", "n.", False, [], []),
        ("gossip", "流言蜚语", "n.", False, [], []),
        ("decimal", "十进制的；小数的", "adj.", False, [], []),
        ("deadlock", "僵局", "n.", False, [], []),
        ("indigenous", "本土的，土著的", "adj.", False, [], []),
        ("shower", "淋浴；阵雨", "n.", False, [], []),
        ("flower", "花朵", "n.", False, [], []),
        ("agony", "剧痛，创痛", "n.", False, [], []),
    ]

    failures = 0
    print(f"CET4_BOILERPLATE_FIXES count: {len(CET4_BOILERPLATE_FIXES)}")
    assert len(CET4_BOILERPLATE_FIXES) == 47, f"Expected 47 boilerplate fixes, got {len(CET4_BOILERPLATE_FIXES)}"
    for w, meta in CET4_BOILERPLATE_FIXES.items():
        assert BOILERPLATE_PHRASE not in meta["analysis"], f"Boilerplate leaked in {w}"
        assert meta["analysis_type"] in {"词源", "拟声", "引申", "构词"}, f"Bad type for {w}: {meta['analysis_type']}"
        assert len(meta["analysis"]) >= 15, f"Too short fix for {w}"

    print("\n--- Self-test results ---")
    for w, m, pos, should_match, forbidden, required in cases:
        res = analyze_word(w, m, pos, sample_known)
        ok = True
        reason = ""
        if should_match and res is None:
            ok = False
            reason = "expected match, got None"
        elif not should_match and res is not None:
            ok = False
            reason = f"expected None, got {res}"
        elif should_match and res is not None:
            text = res["analysis"]
            for f in forbidden:
                if f in text:
                    ok = False
                    reason = f"forbidden '{f}' in '{text}'"
            for r in required:
                if r not in text:
                    ok = False
                    reason = f"missing '{r}' in '{text}'"
        status = "PASS" if ok else "FAIL"
        if not ok:
            failures += 1
        print(f"  [{status}] {w:16} -> {res['analysis_type'] + ': ' + res['analysis'] if res else 'None'} {('(' + reason + ')') if reason else ''}")

    # WordNet-base derivation tests (positive + negative/rejection)
    wn_cases: list[tuple[str, str, str, str, str, str, bool, list[str], list[str]]] = [
        # (word, meaning, pos, base_word, base_meaning, base_pos, should_match, forbidden, required)
        ("aggravation", "加剧，恶化", "n.", "aggravate", "加剧，恶化", "vt.", True, ["-tion"], ["aggravate(", "-ion"]),
        ("affiliation", "隶属关系；加盟", "n.", "affiliate", "使隶属", "vt.", True, ["-tion"], ["affiliate(", "-ion"]),
        ("amplification", "扩大，增强", "n.", "amplify", "放大，增强", "vt.", True, ["-ification"], ["amplify(", "去y变ic", "-ation"]),
        ("organization", "组织，团体", "n.", "organize", "组织，筹划", "vt.", True, ["-ization"], ["organize(", "去e", "-ation"]),
        ("capability", "能力，才能", "n.", "capable", "有能力的", "adj.", True, ["-ability"], ["capable(", "ble→bil", "-ity"]),
        ("chronically", "慢性地", "adv.", "chronic", "慢性的", "adj.", True, ["-ically"], ["chronic(", "-ally"]),
        ("allusion", "暗指，影射", "n.", "allude", "暗指，影射", "vi.", True, [], ["allude(", "-sion"]),
        ("adolescence", "青春期", "n.", "adolescent", "青春期的", "adj.", True, [], ["adolescent(", "t→ce", "-ce"]),
        ("obedience", "服从，顺从", "n.", "obedient", "顺从的", "adj.", True, [], ["obedient(", "t→ce", "-ce"]),
        ("abolition", "废除，废止", "n.", "abolish", "废除", "vt.", False, [], []),  # irregular -ish -> -ition
        ("inaccessible", "难以接近的", "adj.", "access", "接近，进入", "v.", True, [], ["in-(否定)", "access(", "-ible"]),
        ("unreliable", "不可靠的", "adj.", "rely", "依赖，依靠", "vi.", True, [], ["un-", "rely(", "-able"]),
        ("overestimate", "高估", "vt.", "estimate", "估计，评估", "vt.", True, [], ["over-(过度", "estimate("]),
        ("recorder", "录音机", "n.", "record", "记录，录制", "vt.", True, ["re-("], ["record(", "-er"]),
        ("enrichment", "丰富，充实", "n.", "enrich", "使丰富", "vt.", True, [], ["enrich(", "-ment"]),
        ("nonetheless", "尽管如此", "adv.", "none", "没有", "pron.", False, [], []),
        # Negative tests: inflections (-s/-ed/-ing/-est/adj -er), reversed direction, unrelated/suppletive, empty/garbage base
        ("cats", "猫（复数）", "n.", "cat", "猫", "n.", False, [], []),
        ("studies", "学习（三单）", "v.", "study", "学习", "v.", False, [], []),
        ("walked", "走（过去式）", "v.", "walk", "走", "v.", False, [], []),
        ("running", "跑（现在分词）", "v.", "run", "跑", "v.", False, [], []),
        ("happier", "更快乐的", "adj.", "happy", "快乐的", "adj.", False, [], []),
        ("happiest", "最快乐的", "adj.", "happy", "快乐的", "adj.", False, [], []),
        ("better", "更好的", "adj.", "good", "好的", "adj.", False, [], []),
        ("went", "去（过去式）", "v.", "go", "去", "v.", False, [], []),
        ("aquatic", "水生的", "adj.", "water", "水", "n.", False, [], []),
        ("aggravate", "加剧", "vt.", "aggravation", "加剧", "n.", False, [], []),  # reversed direction
        ("fakeword", "假词", "n.", "affiliate", "「 ] 巧词", "vt.", False, [], []),  # garbled base meaning
        ("rotation", "旋转，转动", "n.", "rot", "腐烂，腐败", "v.", False, [], []),  # fake rot base
    ]

    print("\n--- WordNet-base self-test results ---")
    for w, m, pos, bw, bm, bpos, should_match, forbidden, required in wn_cases:
        res = analyze_from_wordnet_base(w, m, pos, bw, bm, bpos)
        ok = True
        reason = ""
        if should_match and res is None:
            ok = False
            reason = "expected match, got None"
        elif not should_match and res is not None:
            ok = False
            reason = f"expected None, got {res}"
        elif should_match and res is not None:
            text = res["analysis"]
            if res.get("analysis_type") != "派生":
                ok = False
                reason = f"bad analysis_type: {res.get('analysis_type')}"
            for f in forbidden:
                if f in text:
                    ok = False
                    reason = f"forbidden '{f}' in '{text}'"
            for r in required:
                if r not in text:
                    ok = False
                    reason = f"missing '{r}' in '{text}'"
        status = "PASS" if ok else "FAIL"
        if not ok:
            failures += 1
        print(f"  [{status}] {w:15} <- {bw:12} -> {res['analysis_type'] + ': ' + res['analysis'] if res else 'None'} {('(' + reason + ')') if reason else ''}")

    total = len(cases) + len(wn_cases)
    print(f"\nSummary: {total - failures}/{total} passed, {failures} failed.")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(_run_self_test())
