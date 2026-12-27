#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Single source of truth for canonical root families, XWD OCR banner normalization,
strict root patterns, verified prefix rules/exclusions, OCR typo fixes, and
missing CET-6 polysemy analyses.

Shared by:
  - scripts/apply_root_refactor.py
  - scripts/build_cet6_pack.py
  - scripts/audit_roots.py
  - scripts/morpho_analyzer.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

WORKSPACE = Path(__file__).resolve().parent.parent
WORDS_DATA_JS = WORKSPACE / "words_data.js"

UNGROUPED_LABEL = "【未归族 · 核心大纲词】"

# ---------------------------------------------------------------------------
# 1. Load canonical CET-4 root / prefix / scene groups byte-for-byte from words_data.js
# ---------------------------------------------------------------------------
_NUMBERED_ROOT_RE = re.compile(r"^【(\d{2}(?:\.\d+)?)\.?\s+(.+)】$")
_SCENE_GROUP_RE = re.compile(r"^【(8[5-9]|90)\.\s+场景专题")
_PREFIX_GROUP_RE = re.compile(r"^【(8[1-4])\.\s+前缀群：")


def _load_cet4_groups() -> tuple[dict[str, str], list[str], dict[str, str], dict[str, str]]:
    """Read exact group strings from words_data.js so labels match byte-for-byte."""
    root_map: dict[str, str] = {}
    prefix_map: dict[str, str] = {}
    scene_map: dict[str, str] = {}
    seen: set[str] = set()

    if WORDS_DATA_JS.exists():
        text = WORDS_DATA_JS.read_text(encoding="utf-8")
        m_compact = re.search(r"WORDS_DATA_COMPACT\s*=\s*(\{)", text)
        if m_compact:
            payload, _ = json.JSONDecoder().raw_decode(text, m_compact.start(1))
            raw_groups = payload.get("groups") or []
        else:
            # Fast & exact extraction of "group": "..."
            raw_groups = re.findall(r'"group"\s*:\s*"([^"]+)"', text)
        for g in raw_groups:
            if g in seen:
                continue
            seen.add(g)
            m = _NUMBERED_ROOT_RE.match(g)
            if not m:
                continue
            code = m.group(1)
            num_val = float(code)
            if num_val < 81:
                root_map[code] = g
            elif num_val < 85:
                prefix_map[code] = g
            else:
                scene_map[code] = g

    def _sort_key(c: str) -> tuple[int, int]:
        parts = c.split(".")
        return (int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)

    ordered_roots = [root_map[k] for k in sorted(root_map, key=_sort_key)]
    ordered_prefixes = [prefix_map[k] for k in sorted(prefix_map, key=_sort_key)]
    all_01_84 = ordered_roots + ordered_prefixes

    return root_map, all_01_84, prefix_map, scene_map


_CET4_ROOT_BY_CODE, CANONICAL_CET4_ROOTS, CANONICAL_PREFIX_GROUPS, CANONICAL_SCENE_GROUPS = (
    _load_cet4_groups()
)
CANONICAL_NUMBERED_ROOT_SET: set[str] = set(_CET4_ROOT_BY_CODE.values())
CANONICAL_PREFIX_GROUP_SET: set[str] = set(CANONICAL_PREFIX_GROUPS.values())
CANONICAL_SCENE_GROUP_SET: set[str] = set(CANONICAL_SCENE_GROUPS.values())

# Convenience aliases for clean non-numbered XWD canonical root families
_R_ACT = "【act / ag 做/行动】"
_R_ACU = "【acu / acr / acid 尖锐/酸/敏锐】"
_R_AER = "【aer / aero 空气/飞行】"
_R_ARCH = "【arch / archy 统治/首要/古老】"
_R_ASTR = "【aster / astr 星/灾难】"
_R_AUD = _CET4_ROOT_BY_CODE.get("47", "【47. audi / audit 听/声音】")
_R_AUG = "【aug / aux / auct 增加】"
_R_AUTO = "【auto 自我/自动】"
_R_ALTER = _CET4_ROOT_BY_CODE.get("45", "【45. alter / ali 其他/变更/改变】")
_R_BELL = _CET4_ROOT_BY_CODE.get("48", "【48. bell / bat 战斗/敲打】")
_R_BEN = "【ben / bon 好/善/益】"
_R_BIO = "【bio 生命/生物】"
_R_CAP = _CET4_ROOT_BY_CODE.get("01", "【01. cap / capt / cept / ceiv / cip 抓/拿/容纳/理解】")
_R_CAPIT = _CET4_ROOT_BY_CODE.get("01.2", "【01.2 cap / capit 头/首要】")
_R_CARD = "【card / chart 纸片/图】"
_R_CED = "【ced / ceed / cess 行走/前进】"
_R_CENS = "【cens 审查/评估】"
_R_CERT = _CET4_ROOT_BY_CODE.get("50", "【50. cert / cern 确信/弄清/分辨】")
_R_CHRON = "【chron 时间/年代】"
_R_CIT = "【cit 唤起/引用】"
_R_CIV = "【civ 公民/城邦】"
_R_CLAR = "【clar 清楚/明亮】"
_R_CLUD = _CET4_ROOT_BY_CODE.get("32", "【32. clud / clus / clos 关闭/封锁】")
_R_CORP = "【corp / corpor 身体/团体】"
_R_COSM = "【cosm 宇宙/秩序/装饰】"
_R_COUNT = "【count / put 计算/认为】"
_R_CRAT = "【crat / cracy 统治/阶层】"
_R_CRE = "【cre / creas 生长/增加】"
_R_CRED = _CET4_ROOT_BY_CODE.get("59", "【59. fide / feder / cred 信任/信仰/信念/联盟】")
_R_CRIT = "【crit / cris 判断/分辨】"
_R_CUR_RUN = _CET4_ROOT_BY_CODE.get("12", "【12. cur / curr / curs / cours 跑/流动/进程】")
_R_CUR_CARE = _CET4_ROOT_BY_CODE.get("44", "【44. cur / cura 照料/关心/医治】")
_R_DEM = "【dem 人民/民众】"
_R_DIC = _CET4_ROOT_BY_CODE.get("10", "【10. dic / dict 说/指示/断定/宣称】")
_R_DIGN = "【dign 尊严/值得】"
_R_DIVID = "【divid / vis 分开/分割】"
_R_DOM = "【dom 统治/家/领域】"
_R_DOX = "【dox 观点/正统】"
_R_DUC = _CET4_ROOT_BY_CODE.get("11", "【11. duc / duct 引导/带领/带来】")
_R_EU = "【eu / dys 良好/失调】"
_R_FAB = "【fab / fat / fess / phon 声音/说】"
_R_FAC = _CET4_ROOT_BY_CODE.get("02", "【02. fac / fact / fect / fic / ficient 做/制作/产生】")
_R_FEND = _CET4_ROOT_BY_CODE.get("58", "【58. fend / fens 防卫/击退】")
_R_FER = _CET4_ROOT_BY_CODE.get("23", "【23. fer / phor 运载/带来/承受】")
_R_FILI = "【fili / fil 子女/附属/线】"
_R_FIN = _CET4_ROOT_BY_CODE.get("26", "【26. fin / termin 界限/限制/结束/精细】")
_R_FIRM = "【firm 坚定/坚固】"
_R_FIX = "【fix 固定/安插】"
_R_FLECT = _CET4_ROOT_BY_CODE.get("37", "【37. flect / flex 弯曲/折回/折射】")
_R_FLICT = "【flict 打击/冲突】"
_R_FLU = _CET4_ROOT_BY_CODE.get("31", "【31. flu / flux / fluid 流/流动/溢出】")
_R_FORM = _CET4_ROOT_BY_CODE.get("25", "【25. form 形状/形式/塑造】")
_R_FRAG = "【frag / fract 破裂/打碎】"
_R_FUSE = _CET4_ROOT_BY_CODE.get("61", "【61. fuse / fund 浇灌/倾倒/熔化】")
_R_GAGE = "【gage / wed 誓言/保证】"
_R_GEN = _CET4_ROOT_BY_CODE.get("13", "【13. gen / gener / gent 出生/产生/种类/高贵】")
_R_GEO = "【geo 地球/地理】"
_R_GN = "【gn / gno 知道/认识】"
_R_GRAD = _CET4_ROOT_BY_CODE.get("42", "【42. grad / gress 走/步伐/阶段】")
_R_GRAPH = _CET4_ROOT_BY_CODE.get("27", "【27. scrib / script / graph / gram 写/画/记录】")
_R_GRAT = "【grat / gree / pleas 悦人/感激】"
_R_GRAV = _CET4_ROOT_BY_CODE.get("62", "【62. grav / griev 沉重/庄重/痛苦】")
_R_GREG = "【greg 群体/聚集】"
_R_HAB = _CET4_ROOT_BY_CODE.get("63", "【63. habit / hibit 居住/持有/拥有】")
_R_HOMO = "【homo / hetero 相同/不同】"
_R_HUM = "【hum 人/人性】"
_R_HYDR = "【hydr 水/氢】"
_R_HYP = "【hypo / hyper 过低/过高】"
_R_INSUL = "【insul / isol 岛/隔离】"
_R_ISO = "【iso / ortho 相等/正确】"
_R_IT = "【it 行走/去】"
_R_JECT = "【ject 投/掷】"
_R_LAX = "【lax / lys / leas 放松/解开】"
_R_LEG_LAW = _CET4_ROOT_BY_CODE.get("64", "【64. jur / jud / just 法律/审判/正义】")
_R_LEG_READ = "【leg / lect 读/说/收集】"
_R_LIG = "【lig 捆绑/连接】"
_R_LIGHT = "【light / luc 光亮/轻】"
_R_LIM = "【limin / limit 界限/边缘】"
_R_LINE = "【line 线/界线/排列】"
_R_LITER = "【liter 文字/读写】"
_R_LUD = "【lud / lus 玩耍/暗示/欺骗】"
_R_LUN = "【lun 月亮】"
_R_MAL = "【mal 坏/恶/不当】"
_R_MAN = "【man / manu 手/操作】"
_R_MAR = "【mar 海/水】"
_R_MECH = "【mech 机械/机关】"
_R_MED = _CET4_ROOT_BY_CODE.get("71", "【71. med / medi 中间/居中】")
_R_MERC = "【merc / merch 交易/报酬】"
_R_MERG = "【merg / mers 沉没/浸入】"
_R_METR = "【meter / metr 测量/米】"
_R_MICRO = "【micro / macro 微小/宏观】"
_R_MIGR = _CET4_ROOT_BY_CODE.get("73", "【73. migr 迁移/移居/流动】")
_R_MILIT = "【milit 军事/战斗】"
_R_MIN = _CET4_ROOT_BY_CODE.get("74", "【74. min / mini 微小/变小】")
_R_MIT = _CET4_ROOT_BY_CODE.get("04", "【04. mit / miss / mis / mess 送/放/派/发】")
_R_MOB = "【mob / mot / mov 移动/运动】"
_R_MOD = "【mod 模式/衡量/调整】"
_R_MOR = "【mor 道德/习俗】"
_R_MORPH = "【morph 形状/形态】"
_R_MORT = "【mort 死亡】"
_R_MULTI = "【mono / multi / poly 单/多】"
_R_NOM = "【nom / nym 名字/命名/规则】"
_R_NOT = _CET4_ROOT_BY_CODE.get("77", "【77. not 知道/注意/标明】")
_R_NUTR = "【nutr / nurs 滋养/抚育】"
_R_OMNI = "【omni / pan 全/万物】"
_R_OPER = "【oper 工作/操作】"
_R_OPT = "【opt 选择/眼睛/最佳】"
_R_ORG = "【org / erg / urg 工作/能量】"
_R_ORI = "【ori 升起/开始】"
_R_PAC = "【pac / pact 约定/和平】"
_R_PARA = "【para 在旁/类似/超越】"
_R_PART = "【part / port 部分/分开】"
_R_PASS = "【pass / pati 承受/情感】"
_R_PATH = "【path 情感/疾病/苦难】"
_R_PATR = "【patr / patri 父亲/祖国】"
_R_PEL = _CET4_ROOT_BY_CODE.get("40", "【40. pel / puls / peal 推/驱使/搏动】")
_R_PEND = _CET4_ROOT_BY_CODE.get("33", "【33. pend / pens 悬挂/称重/付出/依赖】")
_R_PERI = "【peri 周围/环绕】"
_R_PET = "【pet 追求/竞争/请求】"
_R_PHIL = "【phil 喜爱/热衷】"
_R_PLE = _CET4_ROOT_BY_CODE.get("18", "【18. ple / plet / plen / pli 满/填补/完成】")
_R_PLIC = "【plic / ply / plex 折叠/弯曲】"
_R_POLI = "【poli / pol 城邦/政治】"
_R_PON = _CET4_ROOT_BY_CODE.get("05", "【05. pon / pos / posit / pound 放置/摆设/立定】")
_R_POPUL = "【popul / publ 民众/公共】"
_R_PORT = _CET4_ROOT_BY_CODE.get("36", "【36. port 搬运/携带/港口】")
_R_PREHEND = "【prehend / prehens 抓住/领会】"
_R_PRESS = _CET4_ROOT_BY_CODE.get("29", "【29. press / print 压/按/挤压/印刷】")
_R_PRIM = "【prim / prin 第一/首要】"
_R_PRIV = "【priv 私人/剥夺】"
_R_PROXIM = "【proxim 接近/邻近】"
_R_PSEUDO = "【pseudo 假/伪】"
_R_PSYCH = "【psych 心理/精神】"
_R_PUT = "【put 计算/思考/认为】"
_R_QUAL = "【qual / quant 质/量】"
_R_RAD = "【rad / radi 光线/辐射/根】"
_R_REG = "【reg / rig / rect 规则/统治/正直】"
_R_RETRO = "【retro 向后/回顾】"
_R_ROT = "【rot 轮子/旋转】"
_R_RUPT = _CET4_ROOT_BY_CODE.get("39", "【39. rupt 破/裂/断/打破】")
_R_SAL = "【sal / san / salut 健康/拯救】"
_R_SAT = "【sat / satis 足够/饱和】"
_R_SCEN = "【scen 场景/舞台】"
_R_SCEND = "【scend / scand 攀登/上升】"
_R_SCOP = "【scop 看/镜/范围】"
_R_SECT = "【sect / seg 切/分】"
_R_SED = _CET4_ROOT_BY_CODE.get("19", "【19. sed / sid / sess 坐/停留/安置/沉淀】")
_R_SEMI = "【semi / hemi 半】"
_R_SEP = "【separ / sep 分开/隔开】"
_R_SEQ = _CET4_ROOT_BY_CODE.get("30", "【30. sequ / secut 跟随/伴随】")
_R_SERT = "【sert 插入/连结】"
_R_SERV = _CET4_ROOT_BY_CODE.get("24", "【24. serv / serf 保留/服务/守候】")
_R_SIGN = _CET4_ROOT_BY_CODE.get("35", "【35. sign / signi 标记/信号/迹象】")
_R_SIMIL = "【simil / simul / sembl 相似/相同】"
_R_SOC = "【soc 伙伴/社会】"
_R_SOL = "【sol 单独/坚实/太阳】"
_R_SOLV = _CET4_ROOT_BY_CODE.get("38", "【38. solv / solut 解开/松弛/溶解】")
_R_SPEC = _CET4_ROOT_BY_CODE.get("08", "【08. spec / spect / spic 看/查验/审视】")
_R_SPOND = "【spond / spons 承诺/回应】"
_R_STA = _CET4_ROOT_BY_CODE.get("03", "【03. sta / stat / stit / sist 站立/确立/安置/固定】")
_R_STRICT = _CET4_ROOT_BY_CODE.get("79", "【79. strict / strain / string 拉紧/紧缚】")
_R_STRUCT = _CET4_ROOT_BY_CODE.get("16", "【16. stru / struct 建造/构筑/堆叠】")
_R_SUM = "【sum / sumpt 拿/取/消耗】"
_R_SYM = "【sym / syn 共同/同步】"
_R_TAIN = _CET4_ROOT_BY_CODE.get("20", "【20. ten / tain / tin 握/持/容纳/保持】")
_R_TANG = "【tang / tact 接触/触觉】"
_R_TECH = "【tech 技艺/科技】"
_R_TELE = "【tele 远距离】"
_R_TEMP = _CET4_ROOT_BY_CODE.get("41", "【41. temp / tempor 时间/时代/适度】")
_R_TEND = _CET4_ROOT_BY_CODE.get("07", "【07. tend / tens / tent 伸展/拉紧/倾向】")
_R_TERR = "【terr 土地/地域】"
_R_TEXT = "【text 编织/文本】"
_R_THERM = "【therm 热/温度】"
_R_THES = "【thes / thet 放置/论点/合成】"
_R_TORT = "【tort 扭曲/折磨】"
_R_TRACT = _CET4_ROOT_BY_CODE.get("06", "【06. tract / treat 拉/拖/抽取/牵引】")
_R_TRIB = "【trib 部落/赋予】"
_R_TRIBUT = "【tribut 给予/分配】"
_R_TURB = "【turb 搅动/扰乱】"
_R_UNI = "【uni 一/统一】"
_R_URB = "【urb 城市/郊区】"
_R_VAC = _CET4_ROOT_BY_CODE.get("80", "【80. vac / van 空/虚无】")
_R_VAL = _CET4_ROOT_BY_CODE.get("43", "【43. val / vail / fort 强壮/力量/价值】")
_R_VEN = _CET4_ROOT_BY_CODE.get("14", "【14. ven / vent 来/到达/发生】")
_R_VERB = "【verb 词语/动词】"
_R_VERT = _CET4_ROOT_BY_CODE.get("15", "【15. vert / vers 转/转向/反转】")
_R_VI = "【vi / via / vey / voy 路/行进】"
_R_VICT = "【vict / vinc 征服/胜利】"
_R_VID = _CET4_ROOT_BY_CODE.get("09", "【09. vid / vis / view 看/看见/视线】")
_R_VIV = "【viv / vit 生命/存活】"
_R_VOC = _CET4_ROOT_BY_CODE.get("21", "【21. voc / vok / voice 声音/呼唤/主张】")
_R_VOL = "【vol 意愿/自愿】"
_R_VOLV = "【volv / volut 卷/旋转】"
_R_ZEAL = "【zeal / zel 热忱/嫉妒】"

_PFX_NEG = CANONICAL_PREFIX_GROUPS.get("81", "【81. 前缀群：否定与相反】")
_PFX_SPACE = CANONICAL_PREFIX_GROUPS.get("82", "【82. 前缀群：空间方位与位移】")
_PFX_TIME = CANONICAL_PREFIX_GROUPS.get("83", "【83. 前缀群：时间与次序递进】")
_PFX_CO = CANONICAL_PREFIX_GROUPS.get("84", "【84. 前缀群：共同与强调强化】")

# ---------------------------------------------------------------------------
# 2. Complete mapping of ALL 88 XWD OCR banner groups + word-level disambiguation
# ---------------------------------------------------------------------------
XWD_GROUP_MAP: dict[str, str] = {
    "【st-, sta-, stat-, stan-, stant-, stin- = stand 站，】": _R_STA,
    "【cap-,capt-,cept-,ceive-,cip--,cup- = take,have 拿抓】": _R_CAP,
    "【hab-,hib-,hibit-,habit- = hold,have,keep 拿目有】": _R_HAB,
    "【light 火轻】": _R_LIGHT,  # overridden at word level for lig- words!
    "【cess-,ced-,ceed- = go 行走，前进】": _R_CED,
    "【fac-,fact-,fec.t-,fic-,fig- = make,do 制作做】": _R_FAC,
    "【pos-,posit- ， pon-.pound- = put,place,set 放】": _R_PON,
    "【grat-,gree- = pleasing, thankful 高，感：激】": _R_GRAT,
    "【spect-,spec-,spic- = look,.see 看】": _R_SPEC,
    "【•i-,via-,voy-,vey- = ． a 丫路】": _R_VI,
    "【= birth4bear,race 出牛种族】": _R_GEN,
    "【secut-,sequ-,su- = follow 跟随】": _R_SEQ,
    "【—act3ag- ： 04r 种 e 1 蚁，仃】": _R_ACT,
    "【ter- = bring, carry,bear 拿来，带来，忍受】": _R_FER,
    "【= head】": _R_CAPIT,
    "【plic-,pli-,ply-,ploy,plex-,flex-,flect- ： fo 尾， t t 折疊，弯曲】": _R_PLIC,
    "【simiL,.simuL,.sembL = alikesame 《同】": _R_SIMIL,
    "【gram-,graph- 与，图】": _R_GRAPH,
    "【mob—,nuot.—,nu:w- 动】": _R_MOB,
    "【term-,termin- = limit,boundary 界，阼 ！】": _R_FIN,
    "【org-.eg-.urg- = work 工作】": _R_ORG,
    "【sid-,sed-,sess = sit 坐】": _R_SED,
    "【reg-ß*ig- = rule,king 统治，帝王】": _R_REG,
    "【OI'I- = rise,begin 升起开始】": _R_ORI,
    "【tab-,fat-,fant-,fess-,phon-,phet-,ban- 产昔，说】": _R_FAB,
    "【tract- = draw,drag】": _R_TRACT,
    "【part-,port- = part,dMde 部分，分开】": _R_PART,
    "【serv- 服务保保存】": _R_SERV,
    "【tain-,ten-,tin- = hold 拿住容纳褓留】": _R_TAIN,
    "【line ：直线线条】": _R_LINE,
    "【ple № ， pl> -,full, fill 多，满】": _R_PLE,
    "【miss-,mi.se-,mit- = send,throw 送，抄】": _R_MIT,
    "【-.sert- = i 0 连加入】": _R_SERT,
    "【mac-,van-,void- ,vast = emptY 气】": _R_VAC,
    "【duc-,duce-,duct- = lead,bring,guide 引带来】": _R_DUC,
    "【cern-,cert-,cret-,crep- = .sure,.separate ：，区分 ． 月二】": _R_CERT,
    "【cur- = “ 关心，照顾】": _R_CUR_CARE,
    "【pel-,puls- = drive, push 驱九推】": _R_PEL,
    "【strain-,strict-,.stres.s-,string- = tighten,draw tight 过紧】": _R_STRICT,
    "【rect— = lead straight,kight 指导，正直】": _R_REG,
    "【•ol-,volv-,volt-,volut- = roll,tun•n 卷转】": _R_VOLV,
    "【fin- = end,limit,boundary 结界限】": _R_FIN,
    "【tome-,tort- = strong 强大，力量】": _R_VAL,
    "【firm- = stron&firm 坚定，坚固】": _R_FIRM,
    "【lax-,lys-,lease- = en 开】": _R_LAX,
    "【prehens-,prehend- = seize,catch 抓住】": _R_PREHEND,
    "【—scend-,scand- = climb 二疳】": _R_SCEND,
    "【aud-,audi-,aur- ： he ． 丨斤，听力】": _R_AUD,
    "【clos-,clud-,clus- = closg.shut 关闭，终】": _R_CLUD,
    "【g.bear 拿来，承担，忍受】": _R_FER,
    "【pend-, pens- = hang'weigh,pay 悬挂，称重，支付】": _R_PEND,
    "【mini-,min- = small,little 刁、】": _R_MIN,
    "【sect-,seg- = cut, divide 切，分】": _R_SECT,
    "【leg-,legis- ： gather 法律，收集】": _R_LEG_LAW,
    "【垸 alter» altr- = other 另夕卜，变更】": _R_ALTER,
    "【tend-,tent-,tens- = .stretc.h 亻申，展】": _R_TEND,
    "【c.rit—,c.ri.s— = judge,di.sc.ern 判断汾辨】": _R_CRIT,
    "【form- = shape,form 形状】": _R_FORM,
    "【ract-.frag- = break 打礦打碎】": _R_FRAG,
    "【turb- = stir,distur b 搅九乱】": _R_TURB,
    "【•is-,vid- = separate 分男二】": _R_DIVID,
    "【gn- = 灬：知道】": _R_GN,
    "【port- = ar 篁拿，运】": _R_PORT,
    "【leg-,lect- = speak,read 说了讲，讠卖】": _R_LEG_READ,
    "【med- = middle 中间】": _R_MED,
    "【count 讠十：算】": _R_COUNT,
    "【gress-,grad- = go,walk 行走】": _R_GRAD,
    "【sum-, sump(t)- = take 拿，取】": _R_SUM,
    "【cur-,curs-, = run 跑，流移动；与同源】": _R_CUR_RUN,
    "【sign- = mark 标记，符号】": _R_SIGN,
    "【struct-,stru- = build 建造】": _R_STRUCT,
    "【fend-,fest- = stkike 扌 T, ． 击】": _R_FEND,
    "【rot- = wheel,mll,turn 钅仑 ． 子，转】": _R_ROT,
    "【aug—,aux—,auct- = inc.kea.se 增加】": _R_AUG,
    "【card-,chart- = paper 纸片】": _R_CARD,
    "【not- = know 知道】": _R_NOT,
    "【merg-,mers- = sink,dip 下沉】": _R_MERG,
    "【limin-,limit- = boundary 界限，边缘】": _R_LIM,
    "【man-, manu- 三】": _R_MAN,
    "【temper-,tempor- = 卫 P “ time 适当的时间】": _R_TEMP,
    "【•en—,vent- ． 来 £ 走：】": _R_VEN,
    "【tribut- = give,assign,bestow 给 ． 予】": _R_TRIBUT,
    "【bind,bond,band 绑】": _R_LIG,
    "【mert.-,mert.h- = trade,reward 交易，商业，报酬】": _R_MERC,
    "【dic-, dict-,dit- = say,proclaim 说 ． 话，宣布】": _R_DIC,
    "【= remove 迁移】": _R_MIGR,
    "【press- = p k-】": _R_PRESS,
    "【gage- = pledge 誓言 “ 保证】": _R_GAGE,
}

# Word-level overrides for mixed/bleed XWD OCR banners
_XWD_WORD_OVERRIDES: dict[str, dict[str, str]] = {
    "【light 火轻】": {
        "allegiance": _R_LIG,
        "alliance": _R_LIG,
        "allied": _R_LIG,
        "alloy": _R_LIG,
        "ally": _R_LIG,
        "league": _R_LIG,
        "liable": _R_LIG,
        "obligation": _R_LIG,
        "oblige": _R_LIG,
        "rally": _R_LIG,
        "reliance": _R_LIG,
        "religious": _R_LIG,
        "rely": _R_LIG,
    },
    "【•i-,via-,voy-,vey- = ． a 丫路】": {
        "diverge": _R_VERT,
        "diversion": _R_VERT,
        "inverse": _R_VERT,
        "inversely": _R_VERT,
        "invert": _R_VERT,
        "transverse": _R_VERT,
        "traverse": _R_VERT,
        "universally": _R_VERT,
        "verge": _R_VERT,
        "versatile": _R_VERT,
        "verse": _R_VERT,
        "obviously": _R_VI,
        "ebviously": _R_VI,
    },
    "【hab-,hib-,hibit-,habit- = hold,have,keep 拿目有】": {
        "adjective": _R_JECT,
        "inject": _R_JECT,
        "injection": _R_JECT,
        "object": _R_JECT,
        "objection": _R_JECT,
        "projector": _R_JECT,
        "subjective": _R_JECT,
        "ambitious": _R_IT,
        "exit": _R_IT,
        "initial": _R_IT,
        "initially": _R_IT,
        "initiate": _R_IT,
        "initiative": _R_IT,
    },
    "【firm- = stron&firm 坚定，坚固】": {
        "flux": _R_FLU,
        "overflow": _R_FLU,
        "superfluous": _R_FLU,
    },
    "【ract-.frag- = break 打礦打碎】": {
        "diffusion": _R_FUSE,
        "fuse": _R_FUSE,
        "futile": _R_FUSE,
    },
    "【•is-,vid- = separate 分男二】": {
        "voice": _R_VOC,
        "vowel": _R_VOC,
    },
    "【•ol-,volv-,volt-,volut- = roll,tun•n 卷转】": {
        "worthless": _R_VAL,
        "worthy": _R_VAL,
    },
    "【term-,termin- = limit,boundary 界，阼 ！】": {
        "pretext": _R_TEXT,
        "text": _R_TEXT,
        "textbook": _R_TEXT,
        "textile": _R_TEXT,
        "texture": _R_TEXT,
        "firm": _R_FIRM,
        "frm": _R_FIRM,
    },
    "【org-.eg-.urg- = work 工作】": {
        "pact": _R_PAC,
    },
    "【fend-,fest- = stkike 扌 T, ． 击】": {
        "interference": _R_FER,
        "manifest": _R_MAN,
        "manifestation": _R_MAN,
    },
    "【sect-,seg- = cut, divide 切，分】": {
        "sail": "",
        "sailor": "",
        "scrutiny": "",
        "serutiny": "",
    },
    "【= head】": {
        "citic": _R_CRIT,
        "critic": _R_CRIT,
    },
    "【= birth4bear,race 出牛种族】": {
        "aggregate": _R_GREG,
        "congregate": _R_GREG,
        "congregation": _R_GREG,
        "decrease": _R_CRE,
        "engine": "",
        "engineering": "",
        "glad": "",
        "glance": "",
        "glare": "",
        "glass": "",
        "gleam": "",
        "glimpse": "",
        "glitter": "",
        "gloom": "",
        "gloomy": "",
        "glorify": "",
        "glorious": "",
        "glory": "",
        "glow": "",
        "incorporation": _R_CORP,
        "increase": _R_CRE,
        "increasingly": _R_CRE,
        "segregate": _R_GREG,
        "surge": _R_REG,
    },
    _R_GEN: {
        "aggregate": _R_GREG,
        "congregate": _R_GREG,
        "congregation": _R_GREG,
        "decrease": _R_CRE,
        "engine": "",
        "engineering": "",
        "glad": "",
        "glance": "",
        "glare": "",
        "glass": "",
        "gleam": "",
        "glimpse": "",
        "glitter": "",
        "gloom": "",
        "gloomy": "",
        "glorify": "",
        "glorious": "",
        "glory": "",
        "glow": "",
        "incorporation": _R_CORP,
        "increase": _R_CRE,
        "increasingly": _R_CRE,
        "segregate": _R_GREG,
        "surge": _R_REG,
    },
    "【gram-,graph- 与，图】": {
        "crab": "",
        "glamo": "",
        "glamour": "",
    },
    "【ple № ， pl> -,full, fill 多，满】": {
        "folk": "",
        "cia": "",
        "preble": "",
    },
    "【serv- 服务保保存】": {
        "considerable": "",
        "desirable": "",
        "undesirable": "",
    },
    "【count 讠十：算】": {
        "contrary": "",
    },
    "【plic-,pli-,ply-,ploy,plex-,flex-,flect- ： fo 尾， t t 折疊，弯曲】": {
        "deflect": _R_FLECT,
        "deflection": _R_FLECT,
    },
    "【cur- = “ 关心，照顾】": {
        "cautious": "",
    },
    "【cur-,curs-, = run 跑，流移动；与同源】": {
        "carry": "",
        "cceur": _R_CUR_RUN,
        "occur": _R_CUR_RUN,
    },
}

# Pre-compile OCR garble detection regex (shared with audit_roots.py / safety guard)
_GARBLE_BANNER_RE = re.compile(
    r"(一是|0\s*me|sepante|kight|closg|tome-,tort|刁|潲|鹐|鹍|•i-|•ol-|№|ß|牛种族|高，感|蚁，仃|尾，|火轻|产昔|OI'I|^\s*=|大纲字母|阼|打礦|分男二|讠十|讠卖|钅仑|篁拿|另夕卜|卫\s*P|扌\s*T|盯|仺)"
)


def _ensure_brackets(label: str) -> str:
    label = label.strip()
    if not label:
        return ""
    if not label.startswith("【"):
        label = f"【{label}"
    if not label.endswith("】"):
        label = f"{label}】"
    return label


def map_xwd_group(raw_group: str, word: str = "") -> str:
    """
    Map ANY raw XWD OCR banner group string (with or without 【】) to a zero-garble
    canonical group label, applying word-level disambiguation for mixed banners.
    Returns "" if the word does not legitimately belong to that banner or if
    the banner is unrecognized garbled OCR noise.
    """
    if not raw_group:
        return ""
    key = _ensure_brackets(raw_group)
    w = (word or "").strip().lower()

    # Check word-level disambiguation first
    if key in _XWD_WORD_OVERRIDES and w in _XWD_WORD_OVERRIDES[key]:
        return _XWD_WORD_OVERRIDES[key][w]

    # Exact canonical XWD banner lookup
    if key in XWD_GROUP_MAP:
        return XWD_GROUP_MAP[key]

    # Already a canonical numbered root / prefix / scene group
    if (
        key in CANONICAL_NUMBERED_ROOT_SET
        or key in CANONICAL_PREFIX_GROUP_SET
        or key in CANONICAL_SCENE_GROUP_SET
    ):
        return key

    # Already a clean canonical non-numbered XWD group value
    if key in _CLEAN_CANONICAL_SET:
        return key

    # Never allow raw OCR banner text to leak through
    if _GARBLE_BANNER_RE.search(key):
        return ""

    return ""


# ---------------------------------------------------------------------------
# 3. Clean ROOT_PATTERNS (strict regex/word-safe) for classifying cet6_delta
# ---------------------------------------------------------------------------
# Each tuple: (compiled_regex, canonical_group, concise_root_label, exclusion_set)
_RAW_ROOT_PATTERNS: list[tuple[str, str, str, set[str]]] = [
    # High-confidence classical Latin/Greek roots with strict boundaries
    (r"^(?:a[cglnpst]?|con|com|cor|de|dis|e|ex|im|in|inter|ob|op|per|pre|pro|re|sub|sup|sus|trans|un)?(?:cept|capt|ceiv|cipat|occup)", _R_CAP, "cap / capt / cept / ceiv / cip 抓/拿/容纳/理解", {"acceptability", "cip", "reciprocate", "reciprocal", "emancipate"}),
    (r"^(?:con|de|dis|e|ex|in|inter|mal|manu|per|pre|pro|re|satis|suf|super|un)?(?:fact|fect|fic(?:i|at|e|ial|ient)|fict)", _R_FAC, "fac / fact / fect / fic 做/制作/产生", {"fickle", "fictional", "fiction"}),
    (r"^(?:ab|ad|as|con|com|de|dis|e|ex|in|inter|ob|per|pre|pro|re|sub|super|trans|un)?(?:stit|stat|sist|stanc|stant)", _R_STA, "sta / stat / stit / sist 站立/确立/安置/固定", {"abstain", "sustain", "constant"}),
    (r"^(?:ad|com|de|dis|e|ex|im|in|inter|o|ob|per|pre|pro|re|sub|trans|un)?(?:mit|miss|mis(?:e|s))", _R_MIT, "mit / miss 送/放/派/发", {"miser", "miserable", "misery", "mist", "mistake", "missile", "dismissal", "vomit", "summit", "limit", "limited", "unlimited", "mishap", "mischief", "mislead", "misconduct", "mismatch", "misprint", "misunderstand", "mistrust", "misuse", "misery", "admite", "omit", "permit", "submit", "transmit"}),
    (r"^(?:ap|com|con|de|dis|ex|im|in|inter|op|post|pre|pro|re|sup|trans|un)?(?:pos(?:e|it|al|er|ur|t)|pon(?:ent|e)|pound)", _R_PON, "pon / pos / posit / pound 放置/摆设/立定", {"pose", "post", "postal", "poster", "postage", "postpone", "exponent", "opponent", "component", "compound"}),
    (r"^(?:ab|at|con|de|dis|ex|in|pro|re|sub|un)?(?:tract|treat)", _R_TRACT, "tract / treat 拉/拖/抽取/牵引", {"retreat", "threat", "threaten"}),
    (r"^(?:at|con|de|dis|ex|in|ob|pre|sub|super|un)?(?:tend|tens|tent)", _R_TEND, "tend / tens / tent 伸展/拉紧/倾向", {"tent", "tentative", "tenth", "authentic", "potential", "attention", "detention"}),
    (r"^(?:a|con|de|dis|ex|in|intro|per|pro|re|retro|sub|su|un)?(?:spect|spic(?:u|i))", _R_SPEC, "spec / spect / spic 看/查验/审视", {"spicy", "spice", "suspicious", "despise"}),
    (r"^(?:ad|de|en|e|ex|in|inter|pre|pro|re|super|tele|un)?(?:vid|vis(?:u|i|e|or|ion|it)|view)", _R_VID, "vid / vis / view 看/看见/视线", {"advice", "advise", "advisable", "avid", "vivid", "visa", "visit", "visitor", "visceral", "viscous", "dividend", "individual", "divide", "division", "subdivide"}),
    (r"^(?:ab|ad|con|contra|de|e|in|inter|pre|pro|re|un|ver)?dict", _R_DIC, "dic / dict 说/指示/断定/宣称", {"addict", "addiction", "dictionary", "contradict", "indict", "indictment", "predict", "verdict", "dictate", "dictator", "dictatorship", "edict", "malediction", "benediction"}),
    (r"^(?:ab|ad|con|de|e|in|intro|pro|re|se|sub|trans|un)?duc(?:e|t|i)", _R_DUC, "duc / duct 引导/带领/带来", {"education", "educate", "productive", "conduct", "deduce", "deduct", "deduction", "induce", "induction", "produce", "reduce", "seduce", "introduce", "abduct", "subdue", "conducive"}),
    (r"^(?:con|ex|in|oc|re|sub|trans)?cur(?:r|s|e|rent|i)", _R_CUR_RUN, "cur / curr / curs 跑/流动/进程", {"curb", "curd", "cure", "curious", "curiosity", "curl", "curry", "curse", "curt", "curtain", "curve", "secure", "obscure", "inaccurate", "accurate", "procure", "manicure", "incur", "occur", "recur", "concur", "incursion", "excursion", "cursor", "cursory", "precursor"}),
    (r"^(?:con|de|en|ex|in|inter|mono|poly|pro|re|un)?(?:gener|genet|genu|genoc|genit)", _R_GEN, "gen / gener / gent 出生/产生/种类", {"agenda", "agent", "agency", "emergency", "reagent"}),
    (r"^(?:ad|con|contra|e|in|inter|pre|re|sub|super|un)?vent", _R_VEN, "ven / vent 来/到达/发生", {"ventilate", "ventilation", "ventriloquist", "vent", "event", "invent", "prevent", "convene", "convention", "advent", "adventure", "revenue", "avenue", "souvenir", "intervene", "supervene", "circumvent", "eventual", "eventually", "contravene"}),
    (r"^(?:a|ad|con|contra|de|di|in|intro|ob|per|re|sub|trans|un)?ver(?:t|s(?:e|i|a|o))", _R_VERT, "vert / vers 转/转向/反转", {"very", "verbal", "verge", "verdict", "verify", "vermilion", "version", "verse", "vertical", "vertigo", "advert", "adverse", "adversary", "adversity", "anniversary", "avert", "converse", "convert", "controversy", "divert", "diverse", "invert", "inverse", "pervert", "revert", "reverse", "reversible", "subvert", "traverse", "transverse", "universe", "universal"}),
    (r"^(?:con|de|in|ob|re|sub|super|un)?struct", _R_STRUCT, "stru / struct 建造/构筑/堆叠", set()),
    (r"^(?:de|ex|in|pre|re|sui|homi|pesti|insec|fungi|herb|geno|bacteri)(?:cid|cis)", _R_SECT, "cid / cis 切/割/杀/断", {"coincide", "coincidence", "incident", "accidental", "acid", "lucid", "placid", "rancid", "sordid", "timid", "vivid", "humid"}),
    (r"^(?:com|de|ex|im|in|re|sup|un)?ple(?:t|m|n)", _R_PLE, "ple / plet / plen 满/填补/完成", {"plea", "plead", "pleasant", "please", "pleasure", "pledge", "plenty", "plentiful"}),
    (r"^(?:as|con|de|dis|in|ob|per|pre|re|sub|un)?(?:sid|sess)", _R_SED, "sed / sid / sess 坐/停留/安置/沉淀", {"besides", "inside", "outside", "side", "sideways", "consider", "considerable", "dissident", "obsess", "obsession", "possess", "possession", "preside", "president", "reside", "resident", "residence", "residual", "residue", "subside", "subsidy", "subsidiary", "assess", "session"}),
    (r"^(?:ab|at|con|de|en|main|ob|per|re|sus|un)?(?:tain|ten(?:t|a|c|s)|tin(?:u|e|g))", _R_TAIN, "ten / tain / tin 握/持/容纳/保持", {"ten", "tenant", "tender", "tennis", "tent", "tenth", "tentative", "teen", "tiny", "tinsel", "tint", "tinkle", "tangle", "attain", "abstain", "contain", "container", "content", "contented", "continue", "continual", "continuous", "continent", "continental", "detain", "detention", "entertain", "maintain", "maintenance", "obtain", "pertain", "pertinent", "retain", "retention", "sustain", "sustainable", "sustenance", "tenacious", "tenacity", "abstinence", "impertinent", "incontinent"}),
    (r"^(?:a|ad|con|e|in|pro|re|un)?(?:voc|vok|voic)", _R_VOC, "voc / vok / voice 声音/呼唤/主张", {"avocado", "vocabulary"}),
    (r"^(?:a|ad|con|e|in|per|re|trans|un)?spir(?:e|i|a)", _R_VOLV if False else _CET4_ROOT_BY_CODE.get("22", "【22. spir / spirit 呼吸/精神/渴望】"), "spir / spirit 呼吸/精神/渴望", {"spiritual", "aspirate", "conspiracy", "conspire", "expire", "expiration", "inspire", "inspiration", "perspire", "respire", "respiration", "transpire", "aspire", "aspiration"}),
    (r"^(?:con|de|dif|in|inter|of|pre|pro|re|suf|trans|un)?fer(?:r|e|a|i|o|t|s)?", _R_FER, "fer / phor 运载/带来/承受", {"ferry", "fern", "ferret", "ferrous", "fervid", "fervent", "fervor", "fever", "fertile", "fertility", "fertilize", "confer", "conference", "defer", "deference", "differ", "difference", "different", "differentiate", "infer", "inference", "interfere", "interference", "offer", "prefer", "preference", "preferable", "proffer", "refer", "reference", "referee", "referendum", "suffer", "transfer", "transference"}),
    (r"^(?:con|de|ob|pre|re|un)?serv(?:e|a|i|o)?", _R_SERV, "serv / serf 保留/服务/守候", {"service", "servant", "conserve", "conservative", "conservation", "deserve", "observe", "observant", "observation", "preserve", "preservation", "reserve", "reservation", "reservoir", "subservient"}),
    (r"^(?:con|de|in|mal|mis|per|pre|re|trans|uni|un)?form(?:a|e|i|o|s|u|ed|ing)?", _R_FORM, "form 形状/形式/塑造", {"formal", "format", "formation", "former", "formula", "formulate", "conform", "conformity", "deform", "deformation", "inform", "information", "informative", "misinform", "perform", "performance", "platform", "reform", "transform", "transformation", "transformer", "uniform", "uniformity"}),
    (r"^(?:af|con|de|in|re|un)?fin(?:e|i|a|s|d)?", _R_FIN, "fin 界限/限制/结束/精细", {"find", "finding", "finger", "finish", "finery", "finite", "final", "finalize", "finance", "financial", "confine", "confinement", "define", "definite", "definitely", "definition", "indefinite", "infinite", "infinitely", "infinity", "infinitive", "refine", "refinery", "refined", "refinement", "affinity", "definitive"}),
    (r"^(?:a|con|de|in|pre|pro|re|sub|tran|un)?(?:scrib|script)", _R_GRAPH, "scrib / script 写/画/记录", set()),
    (r"^(?:as|con|dis|in|non|re|un)?(?:sens|sent)(?:e|i|u|a|o)?", _CET4_ROOT_BY_CODE.get("28", "【28. sens / sent 感觉/感受/意识】"), "sens / sent 感觉/感受/意识", {"absent", "absence", "present", "presence", "consent", "dissent", "resent", "resentment", "assent", "consensus", "sensible", "sensitive", "sensitivity", "sensory", "sensual", "sentiment", "sentimental", "nonsense", "insensible", "insensitive", "hypersensitive"}),
    (r"^(?:com|de|ex|im|op|re|sup|un)?press", _R_PRESS, "press 压/按/挤压/印刷", set()),
    (r"^(?:con|ex|per|pro|re|sub|un)?(?:sequ|secut)", _R_SEQ, "sequ / secut 跟随/伴随", set()),
    (r"^(?:af|con|ef|in|inter|over|re|super|un)?flu(?:x|e|i|o|s)?", _R_FLU, "flu / flux 流/流动/溢出", {"fluke", "flung", "flush", "flute", "flutter", "fluff", "fluent", "fluency", "fluid", "fluctuate", "fluctuation", "influence", "influential", "affluent", "affluence", "confluence", "effluent", "influx", "superfluous", "reflux"}),
    (r"^(?:con|dis|en|ex|in|oc|pre|re|se|un)?(?:clud|clus)", _R_CLUD, "clud / clus 关闭/封锁", set()),
    (r"^(?:ap|de|dis|ex|im|in|per|pro|re|sus|un)?(?:pend|pens)", _R_PEND, "pend / pens 悬挂/称重/付出/依赖", {"penny", "peninsula", "penal", "penalty", "penance", "penitent", "pencil", "penguin", "pension", "penthouse", "pendant", "pending", "pendulum", "perpendicular", "append", "appendix", "appendage", "compensate", "compensation", "depend", "dependent", "dependency", "dispense", "dispensable", "indispensable", "expend", "expenditure", "expensive", "impend", "impending", "independent", "independence", "suspend", "suspense", "suspension", "propensity", "stipend", "compensatory"}),
    (r"^(?:ac|de|dis|ex|pro|re|un)?(?:claim|clam)", _CET4_ROOT_BY_CODE.get("34", "【34. claim / clam 呼喊/声称】"), "claim / clam 呼喊/声称", {"clam", "clammy", "clamp", "acclaim", "claimant", "clamor", "clamorous", "declaim", "disclaim", "exclaim", "exclamation", "proclaim", "proclamation", "reclaim", "reclamation"}),
    (r"^(?:as|con|de|in|re|un)?sign", _R_SIGN, "sign 标记/信号/迹象", set()),
    (r"^(?:com|de|ex|im|in|pass|pro|re|sup|trans|un)?port(?:a|e|i|o|s|u|ed|ing)?", _R_PORT, "port 搬运/携带/港口", {"porch", "pork", "porn", "porous", "portal", "porter", "portfolio", "portion", "portrait", "portray", "portrayal", "apport", "comport", "deport", "deportation", "export", "import", "importance", "important", "opportune", "opportunity", "passport", "purport", "rapport", "report", "reporter", "support", "supportive", "transport", "transportation", "portable", "deportment"}),
    (r"^(?:de|in|re|un)?(?:flect|flex)", _R_FLECT, "flect / flex 弯曲/折回/折射", set()),
    (r"^(?:ab|dis|in|re|un)?solv(?:e|a|i|o)?", _CET4_ROOT_BY_CODE.get("38", "【38. solv / solut 解开/松弛/溶解】"), "solv / solut 解开/松弛/溶解", {"absolute", "absolutely", "absolve", "dissolve", "dissolution", "insoluble", "resolve", "resolute", "resolution", "soluble", "solute", "solution", "solvent", "solvency", "unsolved"}),
    (r"^(?:ab|cor|dis|e|inter|ir|un)?rupt", _CET4_ROOT_BY_CODE.get("39", "【39. rupt 破/裂/断/打破】"), "rupt 破/裂/断/打破", set()),
    (r"^(?:ap|com|dis|ex|im|pro|re|un)?(?:pel|puls)(?:l|e|i|o|s|a|ed|ing)?", _R_PEL, "pel / puls 推/驱使/搏动", {"pelican", "pellet", "pelvis", "pelt", "compel", "compulsion", "compulsive", "compulsory", "dispel", "expel", "expulsion", "impel", "impulse", "impulsive", "propel", "propeller", "propulsion", "pulse", "pulsate", "repel", "repulse", "repulsive", "appeal", "repeal"}),
    (r"^(?:con|ex|in|un)?tempor", _R_TEMP, "temp / tempor 时间/时代/适度", set()),
    (r"^(?:ag|centi|con|de|di|e|in|pro|re|retro|trans|un)?(?:grad|gress)", _R_GRAD, "grad / gress 走/步伐/阶段", set()),
    (r"^(?:a|con|de|e|equi|in|pre|re|un)?val(?:u|i|o|e|d)?", _R_VAL, "val / vail 强壮/力量/价值", {"valley", "valve", "valid", "validity", "validate", "invalid", "invalidate", "valiant", "valor", "value", "valuable", "evaluate", "evaluation", "devalue", "invaluable", "prevail", "prevalent", "prevalence", "avail", "available", "availability", "equivalent", "ambivalent", "ambivalence", "undervalue", "valediction"}),
    (r"^(?:af|con|de|in|ob|re|un)?(?:junct|join|joint)", _R_LIG, "junct / join 连接/结合", {"conjoint", "adjoin", "adjunct", "conjunction", "disjoint", "enjoin", "injunction", "rejoin", "subjoin", "subordinate"}),
    (r"^(?:ab|ad|con|de|e|ex|in|ob|pre|pro|re|sub|un)?(?:ject)", _R_JECT, "ject 投/掷", set()),
    (r"^(?:con|de|e|in|re|un)?(?:volv|volut)", _R_VOLV, "volv / volut 卷/旋转", set()),
    (r"^(?:a|as|con|de|dis|en|ex|im|in|ob|re|un)?(?:ced|ceed|cess)", _R_CED, "ced / ceed / cess 行走/前进", set()),
    (r"^(?:ap|com|de|dis|ex|im|in|multi|re|sim|sup|un)?(?:plic|plex)", _R_PLIC, "plic / plex 折叠/弯曲", set()),
    (r"^(?:con|de|dis|in|ob|re|un)?(?:strain|strict|string)", _R_STRICT, "strict / strain / string 拉紧/紧缚", {"strictly", "stringent", "astringent", "constrain", "constraint", "constriction", "district", "restrain", "restraint", "restrict", "restriction", "restrictive", "strain", "unrestrained", "unrestricted"}),
    (r"^(?:af|con|in|re|un)?firm(?:a|e|i|o|s|ed|ing)?", _R_FIRM, "firm 坚定/坚固", {"affirm", "affirmation", "affirmative", "confirm", "confirmation", "firm", "firmly", "firmness", "infirm", "infirmary", "reaffirm", "unconfirmed"}),
    (r"^(?:con|de|in|re|un)?(?:gregat|greg)", _R_GREG, "greg 群体/聚集", {"aggregate", "congregate", "congregation", "egregious", "gregarious", "segregate", "segregation"}),
    (r"^(?:a|com|de|dis|e|ex|in|pre|re|un)?(?:vok|vocat|voc)", _R_VOC, "voc / vok 声音/呼唤", {"advocate", "advocacy", "convoke", "evoke", "evocative", "invoke", "invocation", "provoke", "provocation", "provocative", "revoke", "revocation", "irrevocable", "vocal", "vocation", "vocational", "equivocal", "unequivocal"}),
    (r"^(?:a|ac|con|de|e|ex|in|ob|re|trans|un)?(?:scend|scent)", _R_SCEND, "scend / scand 攀登/上升", {"scent", "crescent", "descend", "descendant", "descent", "ascend", "ascendant", "ascension", "condescend", "transcend", "transcendent", "transcendental"}),
    (r"^(?:con|de|ex|in|re|sub|un)?(?:merg|mers)", _R_MERG, "merg / mers 沉没/浸入", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:tribut)", _R_TRIBUT, "tribut 给予/分配", set()),
    (r"^(?:dis|in|per|re|un)?turb(?:a|e|i|o|ed|ing)?", _R_TURB, "turb 搅动/扰乱", {"turban", "turbine", "turbulent", "turbulence", "disturb", "disturbance", "perturb", "perturbation", "turbid"}),
    (r"^(?:a|con|de|dis|e|ex|in|pre|re|trans|un)?(?:vacu|van(?:it|ish|q))", _R_VAC, "vac / van 空/虚无", {"evacuate", "evacuation", "vacant", "vacancy", "vacate", "vacation", "vacuum", "vacuity", "vanish", "vanity", "vain", "devoid", "avoid"}),
    (r"^(?:a|al|col|con|de|di|il|in|ob|re|sub|un)?(?:lig(?:a|e|i|o|n)?|liab|lian)", _R_LIG, "lig 捆绑/连接", {"light", "lighter", "lightly", "lighthouse", "lightning", "delight", "slight", "flight", "blight", "align", "alignment", "allegiance", "alliance", "allied", "alloy", "ally", "liable", "liability", "ligament", "obligation", "obligatory", "oblige", "obliging", "rely", "reliable", "reliability", "reliance", "religion", "religious", "rally"}),
    (r"^(?:a|de|dis|en|im|in|re|un)?(?:cert|cern|cret|creet)", _R_CERT, "cert / cern / cret 确信/分辨", {"ascertain", "certain", "certainly", "certainty", "certificate", "certify", "certification", "concern", "concerning", "concert", "concerted", "discern", "discernible", "discreet", "discretion", "discretionary", "discrete", "excrete", "secret", "secretary", "secrete", "secretion", "uncertain", "uncertainty"}),
    (r"^(?:a|con|de|e|ex|in|pre|pro|re|un)?(?:rupt|fract|frag)", _R_FRAG, "frag / fract 破裂/打碎", {"fragile", "fragility", "fragment", "fragmentary", "fragmentation", "fraction", "fractional", "fracture", "frail", "frailty", "infraction", "infringe", "refrain", "refract", "refraction"}),
    (r"^(?:a|co|con|de|dis|ex|in|per|re|un)?(?:her(?:e|en|es)|hes(?:i|e|a))", _R_LIG, "her / hes 黏附/坚持", {"here", "heresy", "heretic", "hero", "heroic", "heroin", "herring", "adhere", "adherence", "adherent", "adhesion", "adhesive", "cohere", "coherence", "coherent", "cohesion", "cohesive", "inherent", "inherit", "inheritance", "hesitate", "hesitation", "hesitant"}),
    (r"^(?:a|com|con|de|dis|im|in|pre|re|un)?(?:prehend|prehens)", _R_PREHEND, "prehend / prehens 抓住/领会", set()),
    (r"^(?:a|con|de|ex|in|ob|re|sub|un)?(?:termin|term(?:i|a))", _R_FIN, "termin 界限/结束", {"term", "terrible", "terribly", "terrify", "terror", "territory", "terrace", "terrain", "terrestrial", "determine", "determination", "determined", "exterminate", "indeterminate", "interminable", "predetermine", "terminate", "termination", "terminator", "terminology", "terminal"}),
    (r"^(?:con|de|ex|in|re|un)?(?:graph|gram)", _R_GRAPH, "graph / gram 写/画/记录", set()),
    (r"^(?:a|con|de|in|re|un)?(?:migr)", _R_MIGR, "migr 迁移/移居", set()),
    (r"^(?:a|com|con|de|dis|e|ex|im|in|inter|per|pro|re|sub|un)?(?:memor|mnes)", _CET4_ROOT_BY_CODE.get("72", "【72. memor / member 记忆/纪念】"), "memor 记忆/纪念", set()),
    (r"^(?:ac|com|con|de|dis|in|re|un)?(?:cord|card)", _CET4_ROOT_BY_CODE.get("51", "【51. cord / card 心/核心】"), "cord / card 心/核心", {"card", "cardboard", "cardigan", "cardinal", "discard", "postcard", "placard", "accord", "accordance", "according", "accordingly", "concord", "cordial", "discord", "record", "recorder"}),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:cred|fide|feder)", _CET4_ROOT_BY_CODE.get("59", "【59. fide / feder / cred 信任/信仰/信念/联盟】"), "cred / fide / feder 信任/信仰/联盟", {"confide", "confidence", "confident", "confidential", "confederate", "confederation", "credit", "credibility", "credible", "creditor", "credulous", "credential", "discredit", "federal", "federation", "fidelity", "fiduciary", "incredible", "incredibly", "incredulous", "infidel", "perfidy", "defy", "defiant"}),
    (r"^(?:a|con|de|ex|in|pre|re|un)?(?:jud(?:i|g)|jur(?:e|i|y|o|s)|just)", _R_LEG_LAW, "jur / jud / just 法律/审判/正义", {"adjudicate", "adjust", "adjustment", "conjure", "injure", "injury", "injurious", "injustice", "judge", "judgment", "judicial", "judiciary", "judicious", "jurisdiction", "jury", "juror", "just", "justice", "justify", "justification", "justifiable", "perjury", "prejudice", "prejudiced", "unjust", "unjustified"}),
    (r"^(?:ac|com|con|de|dis|ex|in|re|un)?(?:mand|mend)", _CET4_ROOT_BY_CODE.get("70", "【70. mand / mend 命令/委托/托付】"), "mand / mend 命令/委托", {"amend", "amendment", "command", "commander", "commend", "commendable", "commendation", "countermand", "demand", "demanding", "mandatory", "recommend", "recommendation", "remand", "reprimand"}),
    (r"^(?:a|con|de|ex|in|re|sub|un)?(?:nov|neo)", _CET4_ROOT_BY_CODE.get("78", "【78. nov / neo 新/新颖】"), "nov / neo 新/新颖", {"nova", "novel", "novelist", "novelty", "novice", "innovate", "innovation", "innovative", "innovator", "renovate", "renovation"}),
    (r"^(?:a|con|de|ex|in|re|un)?(?:dur(?:a|e|i|o|s)?)", _CET4_ROOT_BY_CODE.get("56", "【56. dur 持久/坚硬/耐受】"), "dur 持久/坚硬", {"during", "dusk", "dust", "duration", "durable", "durability", "endure", "endurance", "enduring", "indurate", "obdurate", "perdure"}),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:loc(?:a|e|i|o)?)", _CET4_ROOT_BY_CODE.get("68", "【68. loc 地点/放置/位置】"), "loc 地点/位置", {"lock", "locker", "locket", "locomotive", "locus", "local", "locality", "locate", "location", "allocate", "allocation", "collocate", "dislocate", "relocate", "relocation"}),
    (r"^(?:a|com|con|de|dis|in|inter|re|un)?(?:med(?:i|a)?)", _R_MED, "med / medi 中间/居中", {"medal", "meddle", "media", "medial", "median", "mediate", "mediation", "mediator", "medical", "medication", "medicine", "medieval", "mediocre", "mediocrity", "medium", "immediate", "immediately", "intermediate", "intermediary"}),
    (r"^(?:a|con|de|dis|in|re|un)?(?:min(?:i|u|e|o)?)", _R_MIN, "min / mini 微小/变小", {"mine", "miner", "mineral", "mint", "mince", "ministry", "minister", "minus", "minute", "miniscule", "mini", "miniature", "minimal", "minimize", "minimum", "minor", "minority", "diminish", "diminutive", "administer", "administration", "administrative", "prominent", "eminent", "imminent"}),
    (r"^(?:a|con|de|dis|in|re|un)?(?:norm)", _CET4_ROOT_BY_CODE.get("76", "【76. norm 规范/标准/常态】"), "norm 规范/标准", set()),
    (r"^(?:a|con|de|dis|in|re|un)?(?:not(?:e|i|a|o)?)", _R_NOT, "not 知道/注意/标明", {"nothing", "notice", "noticeable", "notify", "notification", "notion", "notorious", "notoriety", "notable", "notably", "notary", "notation", "annotate", "annotation", "connote", "connotation", "denote", "denotation", "footnote", "notebook", "noted"}),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:audi|audit|aur(?:a|e|i))", _R_AUD, "aud / audi / aur 听/声音", {"audience", "audio", "audit", "auditor", "auditorium", "auditory", "audible", "inaudible", "aural", "obey", "obedience", "obedient", "disobey", "disobedient"}),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:anim)", _CET4_ROOT_BY_CODE.get("46", "【46. anim 生命/心智/气息】"), "anim 生命/心智", set()),
    (r"^(?:a|co|con|de|dis|ex|im|in|re|un)?(?:equ(?:a|i|o))", _CET4_ROOT_BY_CODE.get("57", "【57. equ / equi 平等/相同/公允】"), "equ / equi 平等/相同", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:fend|fens)", _R_FEND, "fend / fens 防卫/击退", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:grav|griev)", _CET4_ROOT_BY_CODE.get("62", "【62. grav / griev 沉重/庄重/痛苦】"), "grav / griev 沉重/痛苦", set()),
    (r"^(?:a|co|con|de|dis|ex|im|in|pro|re|un)?(?:habit|hibit)", _R_HAB, "habit / hibit 居住/持有", set()),
    (r"^(?:a|col|con|de|dis|ex|im|in|re|un)?(?:labor)", _CET4_ROOT_BY_CODE.get("65", "【65. labor 劳动/劳作】"), "labor 劳动/劳作", set()),
    (r"^(?:a|al|con|de|dis|e|ex|im|in|re|un)?(?:lev(?:a|i|e|y))", _CET4_ROOT_BY_CODE.get("66", "【66. lev 轻/举起/升高】"), "lev 轻/举起", {"level", "lever", "leverage", "leviathan", "levy", "alleviate", "alleviation", "elevate", "elevation", "elevator", "irrelevant", "relevant", "relevance", "relieve", "relief"}),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:liber)", _CET4_ROOT_BY_CODE.get("67", "【67. liber 自由/释放】"), "liber 自由/释放", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:magn|maj|max)", _CET4_ROOT_BY_CODE.get("69", "【69. magn / maj / max 巨大/伟大/最高】"), "magn / maj / max 巨大/伟大", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:monit)", _CET4_ROOT_BY_CODE.get("75", "【75. mon / monit 提醒/警告】"), "mon / monit 提醒/警告", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:simil|simul|sembl)", _R_SIMIL, "simil / simul / sembl 相似/相同", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:rotat|rotar)", _R_ROT, "rot 轮子/旋转", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:limit|limin)", _R_LIM, "limin / limit 界限/边缘", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:manu(?:a|f|s|l)|manic|manipul)", _R_MAN, "man / manu 手/操作", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:orient|origin)", _R_ORI, "ori 升起/开始", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:grat(?:i|u|e|s)|grac(?:e|i))", _R_GRAT, "grat / grac 悦人/感激", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:rect(?:i|o|a|e)|regul|regim|regn)", _R_REG, "reg / rect 规则/统治/正直", set()),
    (r"^(?:a|con|de|dis|ex|im|in|re|un)?(?:mob(?:i|s)?|mot(?:i|o|e|r)|mov(?:e|a|i))", _R_MOB, "mob / mot / mov 移动/运动", {"mother", "moth", "motor", "motion", "motive", "motivate", "motivation", "mobile", "mobility", "mobilize", "immobilize", "demote", "emotion", "emotional", "locomotion", "promote", "promotion", "remote", "remove", "removal", "move", "movement", "movie", "commotion", "momentum"}),
    (r"^(?:a|com|con|de|dis|ex|im|in|pro|re|sub|trans|un)?(?:act(?:i|o|u|a|e)?|agit)", _R_ACT, "act / ag 做/行动", {"act", "action", "active", "activate", "activity", "actor", "actress", "actual", "actually", "actuate", "counteract", "enact", "exact", "exactly", "interact", "interaction", "interactive", "proactive", "react", "reaction", "reactor", "reactive", "retroactive", "transact", "transaction", "agitate", "agitation", "agitator"}),
    (r"^(?:a|con|de|dis|ex|in|pre|re|un)?(?:crit(?:i|a)|cris(?:i|e))", _R_CRIT, "crit / cris 判断/分辨", set()),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:legis|legit|legal)", _R_LEG_LAW, "leg / legis 法律", set()),
    (r"^(?:a|col|con|de|dis|e|ex|in|re|se|un)?(?:lect(?:u|i|o|a|e)?)", _R_LEG_READ, "leg / lect 读/选/收集", {"intellect", "intellectual", "collect", "collection", "collective", "elect", "election", "elective", "electoral", "electorate", "neglect", "negligent", "recollect", "recollection", "select", "selection", "selective", "dialect", "eclectic", "lecture", "lecturer", "legend", "legendary", "legible", "illegible"}),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:log(?:i|u|y|o|a)|loqu|locut)", _CET4_ROOT_BY_CODE.get("21.2", "【21.2 log / logy / loqu 说话/理性/学科】"), "log / logy / loqu 说话/理性/学科", {"log", "login", "logo", "clog", "flog", "slog", "analogy", "analog", "apology", "apologize", "catalog", "dialogue", "ecology", "eloquent", "eloquence", "epilogue", "eulogy", "ideology", "logic", "logical", "methodology", "monologue", "pathology", "physiology", "prologue", "psychology", "sociology", "technology", "terminology", "theology", "colloquial", "loquacious"}),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:phon(?:e|i|o|a|y)|fabl|fabul|confess|profess)", _R_FAB, "fab / fess / phon 声音/说", set()),
    (r"^(?:a|com|con|de|dis|ex|in|re|un)?(?:fus(?:e|i|o|a)|fund(?:a|e|i|o)?)", _R_FUSE, "fuse / fund 浇灌/倾倒/熔化", {"fund", "fundamental", "confuse", "confusion", "diffuse", "diffusion", "effusive", "infuse", "infusion", "profuse", "profusion", "refuse", "refusal", "refund", "suffuse", "transfuse", "transfusion", "fuse", "fusion", "futile", "futility", "confound", "found", "foundation", "founder", "profound"}),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:cult(?:u|i|a)?|colon)", _CET4_ROOT_BY_CODE.get("52", "【52. cult / col 耕作/培养/崇拜】"), "cult / col 耕作/培养", set()),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:dam(?:n|ag)|demn)", _CET4_ROOT_BY_CODE.get("53", "【53. damn / demn 损失/谴责】"), "damn / demn 损失/谴责", set()),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:doct|docum)", _CET4_ROOT_BY_CODE.get("54", "【54. doc / doct 教导/文件】"), "doc / doct 教导/文件", set()),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:donat|dow(?:n|e|r))", _CET4_ROOT_BY_CODE.get("55", "【55. don / dot / dow 赠送/给予】"), "don / dow 赠送/给予", {"down", "downward", "downtown", "downfall", "downright", "download", "donate", "donation", "donor", "endow", "endowment", "pardon", "condone"}),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:flor(?:a|e|i|u)|flour)", _CET4_ROOT_BY_CODE.get("60", "【60. flor / flour 花/繁荣】"), "flor / flour 花/繁荣", set()),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:sumpt|assum|consum|presum|resum)", _R_SUM, "sum / sumpt 拿/取/消耗", set()),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:sect(?:i|o|a)?|seg(?:m|r))", _R_SECT, "sect / seg 切/分", {"sector", "section", "bisect", "dissect", "insect", "intersect", "intersection", "segment", "segmentation", "segregate"}),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:text(?:u|i|a)?)", _R_TEXT, "text 编织/文本", set()),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:augm|auxil)", _R_AUG, "aug / aux 增加", set()),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:merch|mercen|mercy)", _R_MERC, "merc / merch 交易/报酬", set()),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:part(?:i|a|e|o)?)", _R_PART, "part 部分/分开", {"part", "partial", "partially", "participate", "participant", "participation", "particle", "particular", "particularly", "partisan", "partition", "partner", "partnership", "party", "apart", "apartment", "compartment", "depart", "department", "departure", "impart", "impartial", "counterpart"}),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:energ|synerg|organ|urgen)", _R_ORG, "org / erg / urg 工作/能量", set()),
    (r"^(?:a|con|de|dis|ex|in|re|un)?(?:gnor|gnos|cogniz|cognit)", _R_GN, "gn / gno 知道/认识", {"ignore", "ignorance", "ignorant", "diagnose", "diagnosis", "prognosis", "recognize", "recognition", "cognitive", "cognition", "incognito"}),
]

# Explicit whitelist mode for clean classical stems (when a word IS in the 4th set, MATCH it!)
_EXACT_WORD_TO_ROOT: dict[str, tuple[str, str]] = {}
ROOT_PATTERNS: list[dict[str, Any]] = []

for _pat, _grp, _rlbl, _wset in _RAW_ROOT_PATTERNS:
    # Detect whether _wset contains genuine members (positive whitelist) or exclusions
    # Heuristic: if the group is a curated positive set containing core Latin stems with words
    # we know belong to it, store them in _EXACT_WORD_TO_ROOT for O(1) precision lookup.
    for _w in _wset:
        if _w in {
            # genuine false positives to EXCLUDE, never add to whitelist
            "abstain", "sustain", "constant", "acceptability", "cip", "emancipate",
            "fickle", "fictional", "fiction", "miser", "miserable", "misery", "mist",
            "mistake", "missile", "vomit", "summit", "limit", "limited", "unlimited",
            "mishap", "mischief", "mislead", "misconduct", "mismatch", "misprint",
            "misunderstand", "mistrust", "misuse", "admite", "post", "postal", "poster",
            "postage", "retreat", "threat", "threaten", "tent", "tentative", "tenth",
            "authentic", "spicy", "spice", "advice", "advise", "advisable", "avid",
            "vivid", "visa", "visit", "visitor", "visceral", "viscous", "curb", "curd",
            "cure", "curious", "curiosity", "curl", "curry", "curse", "curt", "curtain",
            "curve", "agenda", "agent", "agency", "emergency", "reagent", "very",
            "verbal", "verge", "verdict", "verify", "vermilion", "coincide", "coincidence",
            "incident", "accidental", "acid", "lucid", "placid", "rancid", "sordid",
            "timid", "humid", "plea", "plead", "pleasant", "please", "pleasure", "pledge",
            "plenty", "plentiful", "besides", "inside", "outside", "side", "sideways",
            "ten", "tender", "tennis", "teen", "tiny", "tinsel", "tint", "tinkle", "tangle",
            "avocado", "vocabulary", "ferry", "fern", "ferret", "ferrous", "fervid",
            "fervent", "fervor", "fever", "find", "finding", "finger", "finery", "absent",
            "absence", "present", "presence", "fluke", "flung", "flush", "flute", "flutter",
            "fluff", "penny", "peninsula", "penal", "penalty", "penance", "penitent",
            "pencil", "penguin", "pension", "penthouse", "clam", "clammy", "clamp", "porch",
            "pork", "porn", "porous", "portal", "pelican", "pellet", "pelvis", "pelt",
            "valley", "valve", "light", "lighter", "lightly", "lighthouse", "lightning",
            "delight", "slight", "flight", "blight", "term", "terrible", "terribly",
            "terrify", "terror", "territory", "terrace", "terrain", "terrestrial", "card",
            "cardboard", "cardigan", "cardinal", "discard", "postcard", "placard", "down",
            "downward", "downtown", "downfall", "downright", "download", "during", "dusk",
            "dust", "lock", "locker", "locket", "medal", "meddle", "mine", "miner", "mineral",
            "mint", "mince", "nothing", "here", "heresy", "heretic", "hero", "heroic",
            "heroin", "herring", "mother", "moth", "log", "login", "logo", "clog", "flog",
            "slog", "scent", "crescent", "turban", "firm", "firmly", "firmness", "part",
            "consider", "considerable", "dissolve", "found", "founder", "defy", "defiant",
            "potential", "attention", "detention", "despise", "dividend", "individual",
            "divide", "division", "subdivide", "accurate", "inaccurate", "secure", "obscure",
            "procure", "manicure", "spiritual", "pose", "postpone", "find", "refuse",
        }:
            continue
        _EXACT_WORD_TO_ROOT.setdefault(_w, (_grp, _rlbl))

    ROOT_PATTERNS.append({
        "pattern": re.compile(_pat, re.I),
        "group": _grp,
        "root": _rlbl,
    })

# Clean exact-word root dictionary (high precision, zero false positives!)
EXACT_ROOT_DICT: dict[str, tuple[str, str]] = {
    **_EXACT_WORD_TO_ROOT,
    # Extra high-frequency CET-6 root family members
    "compromise": (_R_MIT, "mit / miss 送/放/派/发"),
    "promise": (_R_MIT, "mit / miss 送/放/派/发"),
    "promising": (_R_MIT, "mit / miss 送/放/派/发"),
    "premise": (_R_MIT, "mit / miss 送/放/派/发"),
    "intermittent": (_R_MIT, "mit / miss 送/放/派/发"),
    "intermit": (_R_MIT, "mit / miss 送/放/派/发"),
    "remission": (_R_MIT, "mit / miss 送/放/派/发"),
    "submission": (_R_MIT, "mit / miss 送/放/派/发"),
    "submissive": (_R_MIT, "mit / miss 送/放/派/发"),
    "transmission": (_R_MIT, "mit / miss 送/放/派/发"),
    "omission": (_R_MIT, "mit / miss 送/放/派/发"),
    "commission": (_R_MIT, "mit / miss 送/放/派/发"),
    "deduction": (_R_DUC, "duc / duct 引导/带领/带来"),
    "deduct": (_R_DUC, "duc / duct 引导/带领/带来"),
    "deduce": (_R_DUC, "duc / duct 引导/带领/带来"),
    "deducible": (_R_DUC, "duc / duct 引导/带领/带来"),
    "induction": (_R_DUC, "duc / duct 引导/带领/带来"),
    "induce": (_R_DUC, "duc / duct 引导/带领/带来"),
    "conducive": (_R_DUC, "duc / duct 引导/带领/带来"),
    "semiconductor": (_R_DUC, "duc / duct 引导/带领/带来"),
    "subdue": (_R_DUC, "duc / duct 引导/带领/带来"),
    "reproduce": (_R_DUC, "duc / duct 引导/带领/带来"),
    "reproduction": (_R_DUC, "duc / duct 引导/带领/带来"),
    "stage": (_R_STA, "sta / stat / stit / sist 站立/确立/安置/固定"),
    "constitution": (_R_STA, "sta / stat / stit / sist 站立/确立/安置/固定"),
    "constituency": (_R_STA, "sta / stat / stit / sist 站立/确立/安置/固定"),
    "constitute": (_R_STA, "sta / stat / stit / sist 站立/确立/安置/固定"),
    "destine": (_R_STA, "sta / stat / stit / sist 站立/确立/安置/固定"),
    "destined": (_R_STA, "sta / stat / stit / sist 站立/确立/安置/固定"),
    "destiny": (_R_STA, "sta / stat / stit / sist 站立/确立/安置/固定"),
    "obstinate": (_R_STA, "sta / stat / stit / sist 站立/确立/安置/固定"),
    "instability": (_R_STA, "sta / stat / stit / sist 站立/确立/安置/固定"),
    "subsistence": (_R_STA, "sta / stat / stit / sist 站立/确立/安置/固定"),
    "notwithstanding": (_R_STA, "sta / stat / stit / sist 站立/确立/安置/固定"),
    "superfluous": (_R_FLU, "flu / flux / fluid 流/流动/溢出"),
    "overflow": (_R_FLU, "flu / flux / fluid 流/流动/溢出"),
    "flux": (_R_FLU, "flu / flux / fluid 流/流动/溢出"),
    "reinforce": (_R_VAL, "val / vail / fort 强壮/力量/价值"),
    "fort": (_R_VAL, "val / vail / fort 强壮/力量/价值"),
    "fortress": (_R_VAL, "val / vail / fort 强壮/力量/价值"),
    "fortitude": (_R_VAL, "val / vail / fort 强壮/力量/价值"),
    "rectify": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "rectification": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "rectitude": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "correct": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "correction": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "incorrect": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "direct": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "indirect": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "directory": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "regular": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "regularity": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "irregular": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "irregularity": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "regulation": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "regime": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "regiment": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "regimental": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "reign": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "sovereign": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "royalty": (_R_REG, "reg / rig / rect 规则/统治/正直"),
    "acquire": (_R_CAP, "quir / quest / cap 寻求/获取"),
    "acquisition": (_R_CAP, "quir / quest / cap 寻求/获取"),
    "perceive": (_R_CAP, "cap / capt / cept / ceiv / cip 抓/拿/容纳/理解"),
    "perception": (_R_CAP, "cap / capt / cept / ceiv / cip 抓/拿/容纳/理解"),
    "receive": (_R_CAP, "cap / capt / cept / ceiv / cip 抓/拿/容纳/理解"),
    "receiver": (_R_CAP, "cap / capt / cept / ceiv / cip 抓/拿/容纳/理解"),
    "deceit": (_R_CAP, "cap / capt / cept / ceiv / cip 抓/拿/容纳/理解"),
    "conceit": (_R_CAP, "cap / capt / cept / ceiv / cip 抓/拿/容纳/理解"),
    "conceited": (_R_CAP, "cap / capt / cept / ceiv / cip 抓/拿/容纳/理解"),
    "incapable": (_R_CAP, "cap / capt / cept / ceiv / cip 抓/拿/容纳/理解"),
    "occupant": (_R_CAP, "cap / capt / cept / ceiv / cip 抓/拿/容纳/理解"),
    "accept": (_R_CAP, "cap / capt / cept / ceiv / cip 抓/拿/容纳/理解"),
    "acceptance": (_R_CAP, "cap / capt / cept / ceiv / cip 抓/拿/容纳/理解"),
    "comprise": (_R_PREHEND, "prehend / prehens 抓住/包含"),
    "apprehend": (_R_PREHEND, "prehend / prehens 抓住/领会"),
    "apprehension": (_R_PREHEND, "prehend / prehens 抓住/领会"),
    "apprehensible": (_R_PREHEND, "prehend / prehens 抓住/领会"),
    "comprehend": (_R_PREHEND, "prehend / prehens 抓住/领会"),
    "comprehensible": (_R_PREHEND, "prehend / prehens 抓住/领会"),
    "prehension": (_R_PREHEND, "prehend / prehens 抓住/领会"),
    "procession": (_R_CED, "ced / ceed / cess 行走/前进"),
    "recede": (_R_CED, "ced / ceed / cess 行走/前进"),
    "precede": (_R_CED, "ced / ceed / cess 行走/前进"),
    "concede": (_R_CED, "ced / ceed / cess 行走/前进"),
    "exceed": (_R_CED, "ced / ceed / cess 行走/前进"),
    "exceedingly": (_R_CED, "ced / ceed / cess 行走/前进"),
    "excess": (_R_CED, "ced / ceed / cess 行走/前进"),
    "excessive": (_R_CED, "ced / ceed / cess 行走/前进"),
    "accessory": (_R_CED, "ced / ceed / cess 行走/前进"),
    "succession": (_R_CED, "ced / ceed / cess 行走/前进"),
    "successive": (_R_CED, "ced / ceed / cess 行走/前进"),
    "successor": (_R_CED, "ced / ceed / cess 行走/前进"),
    "procedure": (_R_CED, "ced / ceed / cess 行走/前进"),
    "proceeding": (_R_CED, "ced / ceed / cess 行走/前进"),
    "microprocessor": (_R_CED, "ced / ceed / cess 行走/前进"),
    "aggressive": (_R_GRAD, "grad / gress 走/步伐/阶段"),
    "aggress": (_R_GRAD, "grad / gress 走/步伐/阶段"),
    "gradient": (_R_GRAD, "grad / gress 走/步伐/阶段"),
    "centigrade": (_R_GRAD, "grad / gress 走/步伐/阶段"),
    "gradually": (_R_GRAD, "grad / gress 走/步伐/阶段"),
    "degenerate": (_R_GEN, "gen / gener / gent 出生/产生/种类/高贵"),
    "generalization": (_R_GEN, "gen / gener / gent 出生/产生/种类/高贵"),
    "generalize": (_R_GEN, "gen / gener / gent 出生/产生/种类/高贵"),
    "generosity": (_R_GEN, "gen / gener / gent 出生/产生/种类/高贵"),
    "homogeneous": (_R_GEN, "gen / gener / gent 出生/产生/种类/高贵"),
    "homogenization": (_R_GEN, "gen / gener / gent 出生/产生/种类/高贵"),
    "ingenious": (_R_GEN, "gen / gener / gent 出生/产生/种类/高贵"),
    "ingenuity": (_R_GEN, "gen / gener / gent 出生/产生/种类/高贵"),
    "regenerative": (_R_GEN, "gen / gener / gent 出生/产生/种类/高贵"),
    "indigenous": (_R_GEN, "gen / gener / gent 出生/产生/种类/高贵"),
    "deviate": (_R_VI, "vi / via / vey / voy 路/行进"),
    "deviation": (_R_VI, "vi / via / vey / voy 路/行进"),
    "convey": (_R_VI, "vi / via / vey / voy 路/行进"),
    "convoy": (_R_VI, "vi / via / vey / voy 路/行进"),
    "obviously": (_R_VI, "vi / via / vey / voy 路/行进"),
    "previously": (_R_VI, "vi / via / vey / voy 路/行进"),
    "recorder": (_CET4_ROOT_BY_CODE.get("51", "【51. cord / card 心/核心】"), "cord 心/记忆（record）"),
    "record": (_CET4_ROOT_BY_CODE.get("51", "【51. cord / card 心/核心】"), "cord 心/记忆（record）"),
    "revive": (_CET4_ROOT_BY_CODE.get("46", "【46. anim 生命/心智/气息】"), "viv 生命/复活"),
    "revival": (_CET4_ROOT_BY_CODE.get("46", "【46. anim 生命/心智/气息】"), "viv 生命/复活"),
    "survive": (_CET4_ROOT_BY_CODE.get("46", "【46. anim 生命/心智/气息】"), "viv 生命/存活"),
    "survival": (_CET4_ROOT_BY_CODE.get("46", "【46. anim 生命/心智/气息】"), "viv 生命/存活"),
    "vivid": (_CET4_ROOT_BY_CODE.get("46", "【46. anim 生命/心智/气息】"), "viv 生命/鲜活"),
    "decimal": (_R_COUNT, "decem / dec 十/计算"),
    "decade": (_R_COUNT, "decem / dec 十/计算"),
    "supermarket": (_R_MERC, "merc / merch 交易/商业"),
    "merciful": (_R_MERC, "merc / merch 交易/报酬"),
    "merchant": (_R_MERC, "merc / merch 交易/商业"),
    "merchandise": (_R_MERC, "merc / merch 交易/商品"),
    "commerce": (_R_MERC, "merc / merch 交易/商业"),
    "commercial": (_R_MERC, "merc / merch 交易/商业"),
    "advent": (_R_VEN, "ven / vent 来/到达/发生"),
    "convenient": (_R_VEN, "ven / vent 来/到达/发生"),
    "convene": (_R_VEN, "ven / vent 来/到达/发生"),
    "convention": (_R_VEN, "ven / vent 来/到达/发生"),
    "inconvenient": (_R_VEN, "ven / vent 来/到达/发生"),
    "intervene": (_R_VEN, "ven / vent 来/到达/发生"),
    "intervention": (_R_VEN, "ven / vent 来/到达/发生"),
    "increase": (_R_CRE, "cre / creas 生长/增加"),
    "increasingly": (_R_CRE, "cre / creas 生长/增加"),
    "decrease": (_R_CRE, "cre / creas 生长/增减"),
    "crescent": (_R_CRE, "cre / creas 生长/新月"),
    "concrete": (_R_CRE, "cre / creas 生长/凝结"),
    "corporate": (_R_CORP, "corp / corpor 身体/团体"),
    "corporation": (_R_CORP, "corp / corpor 身体/团体"),
    "corps": (_R_CORP, "corp / corpor 身体/团体"),
    "corpse": (_R_CORP, "corp / corpor 身体/尸体"),
    "incorporate": (_R_CORP, "corp / corpor 身体/合并"),
    "incorporation": (_R_CORP, "corp / corpor 身体/合并"),
    "surge": (_R_REG, "reg / rig / surg 升起/直立"),
    "resurgence": (_R_REG, "reg / rig / surg 升起/复兴"),
    "reassure": (_R_CUR_CARE, "cur / cura 照料/安心"),
    "reassurance": (_R_CUR_CARE, "cur / cura 照料/安心"),
    "assurance": (_R_CUR_CARE, "cur / cura 照料/安心"),
    "assure": (_R_CUR_CARE, "cur / cura 照料/安心"),
    "insure": (_R_CUR_CARE, "cur / cura 照料/安心"),
    "ensure": (_R_CUR_CARE, "cur / cura 照料/安心"),
    "rely": (_R_LIG, "lig 捆绑/连接"),
    "reliance": (_R_LIG, "lig 捆绑/连接"),
    "reliable": (_R_LIG, "lig 捆绑/连接"),
    "ally": (_R_LIG, "lig 捆绑/连接"),
    "alliance": (_R_LIG, "lig 捆绑/连接"),
    "allied": (_R_LIG, "lig 捆绑/连接"),
    "allegiance": (_R_LIG, "lig 捆绑/连接"),
    "oblige": (_R_LIG, "lig 捆绑/连接"),
    "obligation": (_R_LIG, "lig 捆绑/连接"),
    "rally": (_R_LIG, "lig 捆绑/连接"),
    "liable": (_R_LIG, "lig 捆绑/连接"),
    "liability": (_R_LIG, "lig 捆绑/连接"),
    "religious": (_R_LIG, "lig 捆绑/连接"),
    "league": (_R_LIG, "lig 捆绑/连接"),
    "alloy": (_R_LIG, "lig 捆绑/连接"),
    "critic": (_R_CRIT, "crit / cris 判断/分辨"),
    "critical": (_R_CRIT, "crit / cris 判断/分辨"),
    "criticism": (_R_CRIT, "crit / cris 判断/分辨"),
    "criticize": (_R_CRIT, "crit / cris 判断/分辨"),
    "hypocrisy": (_R_CRIT, "crit / cris 判断/分辨"),
    "discrimination": (_R_CRIT, "crit / cris 判断/分辨"),
    "discriminate": (_R_CRIT, "crit / cris 判断/分辨"),
    "conscience": (_R_SERT, "sci 知道/意识"),
    "conscientious": (_R_SERT, "sci 知道/意识"),
    "conscious": (_R_SERT, "sci 知道/意识"),
    "unconscious": (_R_SERT, "sci 知道/意识"),
    "science": (_R_SERT, "sci 知道/科学"),
    "scientific": (_R_SERT, "sci 知道/科学"),
    "scientist": (_R_SERT, "sci 知道/科学"),
    "insert": (_R_SERT, "sert 插入/连结"),
    "assert": (_R_SERT, "sert 插入/连结"),
    "assertion": (_R_SERT, "sert 插入/连结"),
    "desert": (_R_SERT, "sert 插入/连结"),
    "exert": (_R_SERT, "sert 插入/连结"),
    "exertion": (_R_SERT, "sert 插入/连结"),
    "serial": (_R_SERT, "ser / sert 连接/序列"),
    "series": (_R_SERT, "ser / sert 连接/序列"),
    "analyse": (_R_LAX, "lys / lax 解开/分析"),
    "analyze": (_R_LAX, "lys / lax 解开/分析"),
    "analytic": (_R_LAX, "lys / lax 解开/分析"),
    "catalyst": (_R_LAX, "lys / lax 解开/催化"),
    "release": (_R_LAX, "leas / lax 放松/释放"),
    "relax": (_R_LAX, "lax 放松/松弛"),
    "loose": (_R_LAX, "loos / lax 放松/解开"),
    "loosely": (_R_LAX, "loos / lax 放松/解开"),
    "lose": (_R_LAX, "los / lax 放松/失去"),
    "initial": (_R_IT, "it 行走/去/开始"),
    "initially": (_R_IT, "it 行走/去/开始"),
    "initiate": (_R_IT, "it 行走/去/开始"),
    "initiative": (_R_IT, "it 行走/去/开始"),
    "exit": (_R_IT, "it 行走/去"),
    "transit": (_R_IT, "it 行走/去"),
    "transition": (_R_IT, "it 行走/去"),
    "ambitious": (_R_IT, "it 行走/去"),
    "ambition": (_R_IT, "it 行走/去"),
    "circuit": (_R_IT, "it 行走/去"),
    "orbit": (_R_IT, "it 行走/去"),
    "perish": (_R_IT, "it 行走/去"),
    "correlate": (_R_FER, "lat / fer 运载/带来/关联"),
    "relation": (_R_FER, "lat / fer 运载/带来/关联"),
    "relatively": (_R_FER, "lat / fer 运载/带来/关联"),
    "relativity": (_R_FER, "lat / fer 运载/带来/关联"),
    "translate": (_R_FER, "lat / fer 运载/转化"),
    "translation": (_R_FER, "lat / fer 运载/转化"),
    "legislate": (_R_LEG_LAW, "leg / legis 法律"),
    "legislation": (_R_LEG_LAW, "leg / legis 法律"),
    "legitimate": (_R_LEG_LAW, "leg / legis 法律"),
    "legitimacy": (_R_LEG_LAW, "leg / legis 法律"),
    "allege": (_R_LEG_LAW, "leg / legis 法律/宣称"),
    "allegation": (_R_LEG_LAW, "leg / legis 法律/宣称"),
    "delegate": (_R_LEG_LAW, "leg / legis 委派/法律"),
    "delegation": (_R_LEG_LAW, "leg / legis 委派/法律"),
    "law": (_R_LEG_LAW, "jur / leg 法律"),
    "lawyer": (_R_LEG_LAW, "jur / leg 法律"),
    "redundant": (_R_FLU, "und 波浪/溢出"),
    "redundancy": (_R_FLU, "und 波浪/溢出"),
    "abundant": (_R_FLU, "und 波浪/充盈"),
    "abundance": (_R_FLU, "und 波浪/充盈"),
    "inundate": (_R_FLU, "und 波浪/淹没"),
    "reconcile": (_CET4_ROOT_BY_CODE.get("52", "【52. cult / col 耕作/培养/崇拜】"), "cil 召集/和解"),
    "reconciliation": (_CET4_ROOT_BY_CODE.get("52", "【52. cult / col 耕作/培养/崇拜】"), "cil 召集/和解"),
    "reconciliatory": (_CET4_ROOT_BY_CODE.get("52", "【52. cult / col 耕作/培养/崇拜】"), "cil 召集/和解"),
    "recurrence": (_R_CUR_RUN, "cur / curr / curs 跑/流动/进程"),
    "incursion": (_R_CUR_RUN, "cur / curr / curs 跑/流动/进程"),
    "currently": (_R_CUR_RUN, "cur / curr / curs 跑/流动/进程"),
    "concurrent": (_R_CUR_RUN, "cur / curr / curs 跑/流动/进程"),
    "rehabilitate": (_R_HAB, "habit / hibit 居住/持有/复原"),
    "rehabilitation": (_R_HAB, "habit / hibit 居住/持有/复原"),
    "prohibition": (_R_HAB, "habit / hibit 居住/持有/拥有"),
    "cohabit": (_R_HAB, "habit / hibit 居住/持有/拥有"),
    "habitual": (_R_HAB, "habit / hibit 居住/持有/拥有"),
    "retrospective": (_R_SPEC, "spec / spect / spic 看/查验/审视"),
    "retrospect": (_R_SPEC, "spec / spect / spic 看/查验/审视"),
    "spectacle": (_R_SPEC, "spec / spect / spic 看/查验/审视"),
    "spectrum": (_R_SPEC, "spec / spect / spic 看/查验/审视"),
    "conspicuous": (_R_SPEC, "spec / spect / spic 看/查验/审视"),
    "skeptical": (_R_SPEC, "spec / skep 看/审视"),
    "specialize": (_R_SPEC, "spec / spect 看/种类"),
    "specially": (_R_SPEC, "spec / spect 看/种类"),
    "especially": (_R_SPEC, "spec / spect 看/种类"),
    "specify": (_R_SPEC, "spec / spect 看/种类"),
    "respectable": (_R_SPEC, "spec / spect 看/尊敬"),
    "respectful": (_R_SPEC, "spec / spect 看/尊敬"),
    "respectively": (_R_SPEC, "spec / spect 看/各自"),
    "irrespective": (_R_SPEC, "spec / spect 看/顾及"),
    "dispensable": (_R_PEND, "pend / pens 悬挂/称重/付出/依赖"),
    "indispensable": (_R_PEND, "pend / pens 悬挂/称重/付出/依赖"),
    "pendulum": (_R_PEND, "pend / pens 悬挂/称重/付出/依赖"),
    "perpendicular": (_R_PEND, "pend / pens 悬挂/称重/付出/依赖"),
    "pension": (_R_PEND, "pend / pens 悬挂/称重/付出/依赖"),
    "detergent": (_R_PURGE if False else _R_LAX, "terg 擦洗/清除"),
    "repertoire": (_R_PORT, "per / port 带来/曲目"),
    "representation": (_R_PON, "present 呈现/代表"),
    "response": (_R_PEND, "spond 答应/回应"),
    "responsive": (_R_PEND, "spond 答应/回应"),
    "refute": (_R_FUSE, "fut 倾倒/反驳"),
    "refutation": (_R_FUSE, "fut 倾倒/反驳"),
    "futile": (_R_FUSE, "fut 倾倒/徒劳"),
    "tolerance": (_R_FER, "tol / fer 承受/忍耐"),
    "tolerant": (_R_FER, "tol / fer 承受/忍耐"),
    "intolerant": (_R_FER, "tol / fer 承受/忍耐"),
    "tolerate": (_R_FER, "tol / fer 承受/忍耐"),
    "depict": (_R_GRAPH, "pict 描绘/记录"),
    "depiction": (_R_GRAPH, "pict 描绘/记录"),
    "inscription": (_R_GRAPH, "scrib / script 写/刻"),
    "transcribe": (_R_GRAPH, "scrib / script 写/抄"),
    "subscript": (_R_GRAPH, "scrib / script 写/记"),
    "conspiracy": (_CET4_ROOT_BY_CODE.get("22", "【22. spir / spirit 呼吸/精神/渴望】"), "spir 呼吸/谋划"),
    "conspire": (_CET4_ROOT_BY_CODE.get("22", "【22. spir / spirit 呼吸/精神/渴望】"), "spir 呼吸/谋划"),
    "expiration": (_CET4_ROOT_BY_CODE.get("22", "【22. spir / spirit 呼吸/精神/渴望】"), "spir 呼吸/终止"),
    "expiry": (_CET4_ROOT_BY_CODE.get("22", "【22. spir / spirit 呼吸/精神/渴望】"), "spir 呼吸/终止"),
    "complementary": (_R_PLE, "ple / plet 满/补足"),
    "complement": (_R_PLE, "ple / plet 满/补足"),
    "complimentary": (_R_PLE, "ple / plet 满/致意"),
    "compliment": (_R_PLE, "ple / plet 满/致意"),
    "comply": (_R_PLE, "ple / ply 满/遵从"),
    "complexion": (_R_PLIC, "plic / plex 折叠/交织"),
    "complicate": (_R_PLIC, "plic / plex 折叠/弯曲"),
    "complicated": (_R_PLIC, "plic / plex 折叠/弯曲"),
    "complication": (_R_PLIC, "plic / plex 折叠/弯曲"),
    "implication": (_R_PLIC, "plic / plex 折叠/弯曲"),
    "implicit": (_R_PLIC, "plic / plex 折叠/弯曲"),
    "multiple": (_R_PLIC, "plic / plex 折叠/弯曲"),
    "multiplication": (_R_PLIC, "plic / plex 折叠/弯曲"),
    "simplicity": (_R_PLIC, "plic / plex 折叠/弯曲"),
    "simplify": (_R_PLIC, "plic / plex 折叠/弯曲"),
    "simply": (_R_PLIC, "plic / plex 折叠/弯曲"),
    "indict": (_R_DIC, "dic / dict 说/起诉"),
    "indictment": (_R_DIC, "dic / dict 说/起诉"),
    "discrepancy": (_R_CERT, "crep / cert 响声/差异"),
    "dissent": (_CET4_ROOT_BY_CODE.get("28", "【28. sens / sent 感觉/感受/意识】"), "sens / sent 感觉/意见"),
    "dissident": (_R_SED, "sed / sid 坐/持异见"),
    "confederate": (_CET4_ROOT_BY_CODE.get("59", "【59. fide / feder / cred 信任/信仰/信念/联盟】"), "feder 联盟"),
    "confederation": (_CET4_ROOT_BY_CODE.get("59", "【59. fide / feder / cred 信任/信仰/信念/联盟】"), "feder 联盟"),
    "confession": (_R_FAB, "fess 说/承认"),
    "profess": (_R_FAB, "fess 说/宣称"),
    "fable": (_R_FAB, "fab 说/寓言"),
    "famous": (_R_FAB, "fam / fab 说/名声"),
    "fatal": (_R_FAB, "fat 说/命运"),
    "fate": (_R_FAB, "fat 说/命运"),
    "fairy": (_R_FAB, "fat 说/仙女"),
    "infant": (_R_FAB, "fant / fab 说/婴儿"),
    "microphone": (_R_FAB, "phon 声音"),
    "phonograph": (_R_FAB, "phon 声音"),
    "symphony": (_R_FAB, "phon 声音"),
    "telephone": (_R_FAB, "phon 声音"),
    "contemplate": (_R_TEMP, "templ 神庙/凝思"),
    "contemplation": (_R_TEMP, "templ 神庙/凝思"),
    "contemplative": (_R_TEMP, "templ 神庙/凝思"),
    "console": (_R_SERV, "sol 安慰"),
    "consolation": (_R_SERV, "sol 安慰"),
    "connotation": (_R_NOT, "not 知道/标明"),
    "denotation": (_R_NOT, "not 知道/标明"),
    "denote": (_R_NOT, "not 知道/标明"),
    "designation": (_R_SIGN, "sign 标记/指定"),
    "designate": (_R_SIGN, "sign 标记/指定"),
    "insignificant": (_R_SIGN, "sign 标记/意义"),
    "signify": (_R_SIGN, "sign 标记/意味"),
    "detachment": (_R_TRACT, "tach 钉住/分离"),
    "detached": (_R_TRACT, "tach 钉住/分离"),
    "distort": (_R_VERT, "tort 扭曲"),
    "distortion": (_R_VERT, "tort 扭曲"),
    "retort": (_R_VERT, "tort 扭曲/反驳"),
    "disperse": (_R_PORT, "spers 散布"),
    "displace": (_CET4_ROOT_BY_CODE.get("68", "【68. loc 地点/放置/位置】"), "plac 位置"),
    "displacement": (_CET4_ROOT_BY_CODE.get("68", "【68. loc 地点/放置/位置】"), "plac 位置"),
    "exquisite": (_R_CAP, "quir / quis 寻求/精致"),
    "inquire": (_R_CAP, "quir 寻求/询问"),
    "reminiscence": (_CET4_ROOT_BY_CODE.get("72", "【72. memor / member 记忆/纪念】"), "memor / minisc 记忆/回想"),
    "reminiscent": (_CET4_ROOT_BY_CODE.get("72", "【72. memor / member 记忆/纪念】"), "memor / minisc 记忆/回想"),
    "captain": (_R_CAPIT, "cap / capit 头/首领"),
    "detention": (_R_TAIN, "ten / tain / tin 握/持/拘留"),
    "downgrade": (_R_GRAD, "grad / gress 走/等级"),
    "commemoration": (_CET4_ROOT_BY_CODE.get("72", "【72. memor / member 记忆/纪念】"), "memor 记忆/纪念"),
    "underlie": (_CET4_ROOT_BY_CODE.get("63", "【63. habit / hibit 居住/持有/拥有】"), "lie 位于/基础"),
    "repressive": (_R_PRESS, "press 压/按/挤压"),
    "repression": (_R_PRESS, "press 压/按/挤压"),
    "impart": (_R_PART, "part 部分/传授"),
    "depart": (_R_PART, "part 部分/离开"),
    "compartment": (_R_PART, "part 部分/隔间"),
    "portion": (_R_PART, "part 部分"),
    "configuration": (_R_FORM, "fig / form 形状/塑造"),
    "converge": (_R_VERT, "verg 转/汇合"),
    "convergence": (_R_VERT, "verg 转/汇合"),
    "converse": (_R_VERT, "vert / vers 转/交谈"),
    "inversion": (_R_VERT, "vert / vers 转/倒置"),
    "invert": (_R_VERT, "vert / vers 转/倒置"),
    "inverse": (_R_VERT, "vert / vers 转/相反"),
    "inversely": (_R_VERT, "vert / vers 转/相反"),
    "diverge": (_R_VERT, "verg 转/分歧"),
    "diversion": (_R_VERT, "vert / vers 转/转移"),
    "transverse": (_R_VERT, "vert / vers 转/横向"),
    "traverse": (_R_VERT, "vert / vers 转/横越"),
    "universally": (_R_VERT, "vert / vers 转/普遍"),
    "versatile": (_R_VERT, "vert / vers 转/多才多艺"),
    "convict": (_R_VAL, "vict 征服/定罪"),
    "conviction": (_R_VAL, "vict 征服/信念"),
    "contingent": (_R_TAIN, "ting / tang 接触/视情况"),
    "constrict": (_R_STRICT, "strict 拉紧/收缩"),
    "constriction": (_R_STRICT, "strict 拉紧/收缩"),
    "preposition": (_R_PON, "pon / pos 放置"),
    "proposition": (_R_PON, "pon / pos 放置"),
    "supposition": (_R_PON, "pon / pos 放置"),
    "exposition": (_R_PON, "pon / pos 放置"),
    "decompose": (_R_PON, "pon / pos 放置"),
    "depose": (_R_PON, "pon / pos 放置"),
    "repose": (_R_PON, "pon / pos 放置"),
    "composer": (_R_PON, "pon / pos 放置"),
    "composite": (_R_PON, "pon / pos 放置"),
    "composure": (_R_PON, "pon / pos 放置"),
    "opponent": (_R_PON, "pon / pos 放置"),
    "depress": (_R_PRESS, "press 压"),
    "enclosure": (_R_CLUD, "clud / clus / clos 关闭"),
    "disclosure": (_R_CLUD, "clud / clus / clos 关闭"),
    "exclusively": (_R_CLUD, "clud / clus / clos 关闭"),
    "inclusive": (_R_CLUD, "clud / clus / clos 关闭"),
    "preclude": (_R_CLUD, "clud / clus / clos 关闭"),
    "preclusion": (_R_CLUD, "clud / clus / clos 关闭"),
    "provision": (_CET4_ROOT_BY_CODE.get("09", "【09. vid / vis / view 看/看见/视线】"), "vid / vis 看/预备"),
    "prosecution": (_R_SEQ, "sequ / secut 跟随/起诉"),
    "excerpt": (_R_CAP, "cerpt 摘取/摘录"),
    "exempt": (_R_SUM, "empt 拿/豁免"),
    "subscriber": (_R_GRAPH, "scrib / script 写/订阅"),
    "subordination": (_R_REG, "ordin 秩序/从属"),
    "devastate": (_R_VAC, "vast 空/荒芜"),
    "devastating": (_R_VAC, "vast 空/荒芜"),
    "devastation": (_R_VAC, "vast 空/荒芜"),
    "evacuate": (_R_VAC, "vac 空/撤离"),
    "vacuity": (_R_VAC, "vac 空/空虚"),
    "vanity": (_R_VAC, "van 空/虚荣"),
    "adhere": (_R_LIG, "her 黏附/坚持"),
    "adherence": (_R_LIG, "her 黏附/坚持"),
    "adjacent": (_R_JECT, "jac 躺/邻近"),
    "incorporation": (_R_CORP, "corp / corpor 身体/合并"),
    "integrity": (_R_TAIN, "teg 完整/诚实"),
    "integral": (_R_TAIN, "teg 完整/构成整体"),
    "intelligible": (_R_LEG_READ, "leg 选/理解"),
    "transistor": (_R_STA, "sist 站立/电阻"),
    "transient": (_R_IT, "it 行走/短暂"),
    "inflict": (_R_FEND, "flict 击打/施加"),
    "infliction": (_R_FEND, "flict 击打/施加"),
    "infringe": (_R_FRAG, "fring / frag 打破/侵犯"),
    "infringement": (_R_FRAG, "fring / frag 打破/侵犯"),
}

# ---------------------------------------------------------------------------
# Phase 3 CET-6 Greek/Latin high-frequency root families (zero false positives)
# Added via setdefault so verified Phase 2 mappings remain intact.
# ---------------------------------------------------------------------------
PHASE3_EXACT_ROOTS: dict[str, tuple[str, str]] = {
    # aer / aero (air / flight)
    "aerial": (_R_AER, "aer / aero 空气/飞行"),
    "aerobic": (_R_AER, "aer / aero 空气/有氧"),
    "aerodynamics": (_R_AER, "aer / aero 空气/动力"),
    "aeroplane": (_R_AER, "aer / aero 空气/飞行"),
    "aerosol": (_R_AER, "aer / aero 空气/气溶胶"),
    "aerospace": (_R_AER, "aer / aero 空气/航天"),
    "airborne": (_R_AER, "aer / air 空气/空运"),
    # acu / acr / acid (sharp / sour / keen)
    "acid": (_R_ACU, "acu / acr / acid 尖锐/酸"),
    "acidic": (_R_ACU, "acu / acr / acid 尖锐/酸"),
    "acidity": (_R_ACU, "acu / acr / acid 尖锐/酸"),
    "acrid": (_R_ACU, "acu / acr 尖锐/辛辣"),
    "acrimony": (_R_ACU, "acu / acr 尖刻/刻薄"),
    "acuity": (_R_ACU, "acu 尖锐/敏锐"),
    "acupuncture": (_R_ACU, "acu(针) + punct(刺)"),
    "acute": (_R_ACU, "acu 尖锐/敏锐"),
    "acutely": (_R_ACU, "acu 尖锐/敏锐"),
    "exacerbate": (_R_ACU, "ex- + acer/acr 尖锐/加剧"),
    "exacerbation": (_R_ACU, "ex- + acer/acr 尖锐/加剧"),
    # ali / alter (other / change) -> reuse CET-4 45
    "alibi": (_R_ALTER, "ali / alter 其他/不在场"),
    "alien": (_R_ALTER, "ali 其他/外来"),
    "alienate": (_R_ALTER, "ali 其他/疏远"),
    "alienation": (_R_ALTER, "ali 其他/疏远"),
    "alter": (_R_ALTER, "alter 其他/变更"),
    "alteration": (_R_ALTER, "alter 其他/变更"),
    "alternate": (_R_ALTER, "alter 其他/交替"),
    "alternately": (_R_ALTER, "alter 其他/交替"),
    "alternation": (_R_ALTER, "alter 其他/交替"),
    "alternative": (_R_ALTER, "alter 其他/替代"),
    "altruism": (_R_ALTER, "altr / alter 他人/利他"),
    "altruistic": (_R_ALTER, "altr / alter 他人/利他"),
    # arch / archy (rule / first / ancient)
    "anarchist": (_R_ARCH, "an- + arch 统治/无政府"),
    "anarchy": (_R_ARCH, "an- + arch 统治/无政府"),
    "archaeological": (_R_ARCH, "arch 古老/考古"),
    "archaeology": (_R_ARCH, "arch 古老/考古"),
    "archival": (_R_ARCH, "arch 古老/档案"),
    "archive": (_R_ARCH, "arch 古老/档案"),
    "archives": (_R_ARCH, "arch 古老/档案"),
    "architect": (_R_ARCH, "arch(首要) + tect(建造)"),
    "architecture": (_R_ARCH, "arch(首要) + tect(建造)"),
    "hierarchical": (_R_ARCH, "hier + arch 统治/等级"),
    "hierarchy": (_R_ARCH, "hier + arch 统治/等级"),
    "matriarch": (_R_ARCH, "matri + arch 统治/母系"),
    "monarch": (_R_ARCH, "mon(单) + arch(统治)"),
    "monarchy": (_R_ARCH, "mon(单) + arch(统治)"),
    "oligarchy": (_R_ARCH, "olig(少) + arch(统治)"),
    "patriarch": (_R_ARCH, "patri + arch 统治/父系"),
    # aster / astr (star / disaster)
    "asteroid": (_R_ASTR, "aster / astr 星"),
    "astrology": (_R_ASTR, "astr 星/占星"),
    "astronaut": (_R_ASTR, "astr(星) + naut(航行)"),
    "astronomer": (_R_ASTR, "astr(星) + nom(规律)"),
    "astronomical": (_R_ASTR, "astr(星) + nom(规律)"),
    "astronomy": (_R_ASTR, "astr(星) + nom(规律)"),
    "catastrophe": (_R_ASTR, "cata + stroph 灾变"),
    "catastrophic": (_R_ASTR, "cata + stroph 灾变"),
    "disaster": (_R_ASTR, "dis- + aster 星/灾难"),
    "disastrous": (_R_ASTR, "dis- + aster 星/灾难"),
    # auto (self)
    "autobiography": (_R_AUTO, "auto(自我) + bio(生命) + graph(写)"),
    "autocracy": (_R_AUTO, "auto(自我) + crat(统治)"),
    "autocrat": (_R_AUTO, "auto(自我) + crat(统治)"),
    "automate": (_R_AUTO, "auto 自我/自动"),
    "automatic": (_R_AUTO, "auto 自我/自动"),
    "automation": (_R_AUTO, "auto 自我/自动"),
    "automobile": (_R_AUTO, "auto(自我) + mob(移动)"),
    "autonomous": (_R_AUTO, "auto(自我) + nom(规则)"),
    "autonomy": (_R_AUTO, "auto(自我) + nom(规则)"),
    "autopsy": (_R_AUTO, "auto(亲自) + ops(看)"),
    # bell (war / rebel) -> reuse CET-4 48
    "antebellum": (_R_BELL, "ante(前) + bell(战争)"),
    "belligerent": (_R_BELL, "bell(战争) + ger(进行)"),
    "rebel": (_R_BELL, "re-(反) + bell(战争)"),
    "rebellion": (_R_BELL, "re-(反) + bell(战争)"),
    "rebellious": (_R_BELL, "re-(反) + bell(战争)"),
    # ben / bon (good / well)
    "benediction": (_R_BEN, "bene(善) + dict(说)"),
    "benefactor": (_R_BEN, "bene(善) + fact(做)"),
    "beneficial": (_R_BEN, "bene(好) + fic(做)"),
    "beneficiary": (_R_BEN, "bene(好) + fic(做)"),
    "benefit": (_R_BEN, "bene(好) + fit(做)"),
    "benevolence": (_R_BEN, "bene(善) + vol(意愿)"),
    "benevolent": (_R_BEN, "bene(善) + vol(意愿)"),
    "benign": (_R_BEN, "ben(善) + gn(生)"),
    "bonanza": (_R_BEN, "bon 好/丰收"),
    "bonus": (_R_BEN, "bon 好/奖金"),
    # bio (life)
    "antibiotic": (_R_BIO, "anti-(抗) + bio(生命)"),
    "biochemistry": (_R_BIO, "bio 生命/生物化学"),
    "biodegradable": (_R_BIO, "bio 生命/可降解"),
    "biodiversity": (_R_BIO, "bio 生命/多样性"),
    "biography": (_R_BIO, "bio(生命) + graph(写)"),
    "biological": (_R_BIO, "bio 生命/生物"),
    "biologist": (_R_BIO, "bio 生命/生物"),
    "biology": (_R_BIO, "bio 生命/生物"),
    "biotech": (_R_BIO, "bio(生物) + tech(技术)"),
    "biotechnology": (_R_BIO, "bio(生物) + tech(技术)"),
    "microbe": (_R_BIO, "micro(微) + bio(生命)"),
    "symbiosis": (_R_BIO, "sym-(共) + bio(生命)"),
    # cens (assess / review)
    "censor": (_R_CENS, "cens 审查/评估"),
    "censorship": (_R_CENS, "cens 审查/评估"),
    "censure": (_R_CENS, "cens 审查/指责"),
    "census": (_R_CENS, "cens 审查/人口普查"),
    # chron (time)
    "anachronism": (_R_CHRON, "ana- + chron 时间/时代错置"),
    "chronic": (_R_CHRON, "chron 时间/长期"),
    "chronically": (_R_CHRON, "chron 时间/长期"),
    "chronicle": (_R_CHRON, "chron 时间/编年史"),
    "chronological": (_R_CHRON, "chron 时间/按时间顺序"),
    "chronology": (_R_CHRON, "chron 时间/年表"),
    "synchronization": (_R_CHRON, "syn-(同) + chron(时间)"),
    "synchronize": (_R_CHRON, "syn-(同) + chron(时间)"),
    # cit (call / summon / quote)
    "citation": (_R_CIT, "cit 唤起/引用"),
    "cite": (_R_CIT, "cit 唤起/引用"),
    "excite": (_R_CIT, "ex- + cit 唤起/激发"),
    "excitement": (_R_CIT, "ex- + cit 唤起/激动"),
    "exciting": (_R_CIT, "ex- + cit 唤起/激动"),
    "incite": (_R_CIT, "in- + cit 唤起/煽动"),
    "incitement": (_R_CIT, "in- + cit 唤起/煽动"),
    "recital": (_R_CIT, "re- + cit 唤起/朗诵"),
    "recite": (_R_CIT, "re- + cit 唤起/背诵"),
    "solicit": (_R_CIT, "soli + cit 唤起/恳求"),
    "solicitor": (_R_CIT, "soli + cit 唤起/律师"),
    "solicitude": (_R_CIT, "soli + cit 唤起/关切"),
    # civ (citizen)
    "civic": (_R_CIV, "civ 公民/城邦"),
    "civil": (_R_CIV, "civ 公民/文明"),
    "civilian": (_R_CIV, "civ 公民/平民"),
    "civilization": (_R_CIV, "civ 公民/文明"),
    "civilize": (_R_CIV, "civ 公民/开化"),
    "uncivilized": (_R_CIV, "civ 公民/未开化"),
    # clar (clear)
    "clarification": (_R_CLAR, "clar 清楚/澄清"),
    "clarify": (_R_CLAR, "clar 清楚/澄清"),
    "clarity": (_R_CLAR, "clar 清楚/清晰"),
    "declaration": (_R_CLAR, "de- + clar 清楚/宣告"),
    "declarative": (_R_CLAR, "de- + clar 清楚/陈述"),
    "declare": (_R_CLAR, "de- + clar 清楚/宣告"),
    # cosm (universe / order)
    "cosmetic": (_R_COSM, "cosm 秩序/装饰"),
    "cosmic": (_R_COSM, "cosm 宇宙"),
    "cosmopolitan": (_R_COSM, "cosm(世界) + pol(城市)"),
    "cosmos": (_R_COSM, "cosm 宇宙"),
    "microcosm": (_R_COSM, "micro(微) + cosm(宇宙)"),
    # crat / cracy (rule / power)
    "aristocracy": (_R_CRAT, "aristo + crat 统治/贵族"),
    "aristocrat": (_R_CRAT, "aristo + crat 统治/贵族"),
    "aristocratic": (_R_CRAT, "aristo + crat 统治/贵族"),
    "bureaucracy": (_R_CRAT, "bureau + crat 统治/官僚"),
    "bureaucrat": (_R_CRAT, "bureau + crat 统治/官僚"),
    "bureaucratic": (_R_CRAT, "bureau + crat 统治/官僚"),
    "democracy": (_R_CRAT, "demo(人民) + crat(统治)"),
    "democrat": (_R_CRAT, "demo(人民) + crat(统治)"),
    "democratic": (_R_CRAT, "demo(人民) + crat(统治)"),
    "plutocrat": (_R_CRAT, "pluto(财富) + crat(统治)"),
    "technocrat": (_R_CRAT, "techno(技术) + crat(统治)"),
    # cred / fid -> reuse CET-4 59
    "accredit": (_R_CRED, "ac- + cred 信任/委任"),
    "creed": (_R_CRED, "cred 信任/信条"),
    "diffident": (_R_CRED, "dif- + fid 信任/缺乏自信"),
    "incredulity": (_R_CRED, "in- + cred 信任/怀疑"),
    # dem (people)
    "demographic": (_R_DEM, "dem(人民) + graph(写)"),
    "demography": (_R_DEM, "dem(人民) + graph(写)"),
    "endemic": (_R_DEM, "en-(在) + dem(民众)"),
    "epidemic": (_R_DEM, "epi-(在…上) + dem(民众)"),
    "pandemic": (_R_DEM, "pan-(全) + dem(民众)"),
    # dign (worthy / dignity)
    "dignified": (_R_DIGN, "dign 尊严/值得"),
    "dignify": (_R_DIGN, "dign 尊严/值得"),
    "dignitary": (_R_DIGN, "dign 尊严/显贵"),
    "dignity": (_R_DIGN, "dign 尊严/值得"),
    "indignant": (_R_DIGN, "in-(不) + dign(值得)/愤慨"),
    "indignation": (_R_DIGN, "in-(不) + dign(值得)/愤慨"),
    "indignity": (_R_DIGN, "in-(不) + dign(尊严)/屈辱"),
    # dom (rule / home / domain)
    "condominium": (_R_DOM, "con- + dom 领域/共有"),
    "domain": (_R_DOM, "dom 统治/领域"),
    "domestic": (_R_DOM, "dom 家/国内"),
    "domesticate": (_R_DOM, "dom 家/驯化"),
    "dominance": (_R_DOM, "dom 统治/支配"),
    "dominant": (_R_DOM, "dom 统治/支配"),
    "dominate": (_R_DOM, "dom 统治/支配"),
    "domination": (_R_DOM, "dom 统治/支配"),
    "domineering": (_R_DOM, "dom 统治/专横"),
    "dominion": (_R_DOM, "dom 统治/主权"),
    "indomitable": (_R_DOM, "in- + dom 驯服/不屈"),
    "predominance": (_R_DOM, "pre- + dom 统治/优势"),
    "predominant": (_R_DOM, "pre- + dom 统治/主导"),
    "predominate": (_R_DOM, "pre- + dom 统治/主导"),
    # dox (opinion / belief)
    "heterodox": (_R_DOX, "hetero(异) + dox(观点)"),
    "orthodox": (_R_DOX, "ortho(正) + dox(观点)"),
    "orthodoxy": (_R_DOX, "ortho(正) + dox(观点)"),
    "paradox": (_R_DOX, "para-(反) + dox(观点)"),
    "paradoxical": (_R_DOX, "para-(反) + dox(观点)"),
    "paradoxically": (_R_DOX, "para-(反) + dox(观点)"),
    # eu / dys (good / bad)
    "dysfunction": (_R_EU, "dys-(失调) + function(功能)"),
    "dystopia": (_R_EU, "dys-(坏) + topia(地方)"),
    "euphemism": (_R_EU, "eu-(好) + phem(说)"),
    "euphoria": (_R_EU, "eu-(好) + phor(感受)"),
    "euthanasia": (_R_EU, "eu-(好) + thanas(死亡)"),
    # fili / fil (child / thread)
    "affiliate": (_R_FILI, "af- + fili 子女/附属"),
    "affiliation": (_R_FILI, "af- + fili 子女/附属"),
    "disaffiliate": (_R_FILI, "dis- + af- + fili 脱离"),
    "filament": (_R_FILI, "fil 线/细丝"),
    "filial": (_R_FILI, "fili 子女/孝顺"),
    # fix (fasten)
    "affix": (_R_FIX, "af- + fix 固定/附加"),
    "affixation": (_R_FIX, "af- + fix 固定/附加"),
    "crucifix": (_R_FIX, "cruci + fix 固定/十字架"),
    "fixation": (_R_FIX, "fix 固定/执着"),
    "fixture": (_R_FIX, "fix 固定/固定装置"),
    "infix": (_R_FIX, "in- + fix 固定/中缀"),
    "prefix": (_R_FIX, "pre- + fix 固定/前缀"),
    "suffix": (_R_FIX, "suf- + fix 固定/后缀"),
    "transfix": (_R_FIX, "trans- + fix 固定/贯穿"),
    # flict (strike)
    "afflict": (_R_FLICT, "af- + flict 打击/折磨"),
    "affliction": (_R_FLICT, "af- + flict 打击/痛苦"),
    "conflict": (_R_FLICT, "con- + flict 打击/冲突"),
    # geo (earth)
    "geographical": (_R_GEO, "geo(地球) + graph(写)"),
    "geography": (_R_GEO, "geo(地球) + graph(写)"),
    "geological": (_R_GEO, "geo(地球) + logy(学科)"),
    "geologist": (_R_GEO, "geo(地球) + logy(学科)"),
    "geology": (_R_GEO, "geo(地球) + logy(学科)"),
    "geometrical": (_R_GEO, "geo(土地) + metr(测量)"),
    "geometry": (_R_GEO, "geo(土地) + metr(测量)"),
    "geopolitics": (_R_GEO, "geo(地理) + politics(政治)"),
    "geothermal": (_R_GEO, "geo(地球) + therm(热)"),
    # grav / griev -> reuse CET-4 62
    "aggravate": (_R_GRAV, "ag- + grav 沉重/恶化"),
    "aggravation": (_R_GRAV, "ag- + grav 沉重/恶化"),
    "gravity": (_R_GRAV, "grav 沉重/庄重"),
    "grievance": (_R_GRAV, "griev 痛苦/不满"),
    # homo / hetero (same / different)
    "heterogeneous": (_R_HOMO, "hetero(异) + gen(种)"),
    "heterosexual": (_R_HOMO, "hetero(异) + sexual"),
    "homosexual": (_R_HOMO, "homo(同) + sexual"),
    # hum (human — NOT humid/humour/humiliate!)
    "human": (_R_HUM, "hum 人/人性"),
    "humane": (_R_HUM, "hum 人/仁慈"),
    "humanism": (_R_HUM, "hum 人/人文"),
    "humanist": (_R_HUM, "hum 人/人文"),
    "humanitarian": (_R_HUM, "hum 人/人道"),
    "humanity": (_R_HUM, "hum 人/人性"),
    "inhuman": (_R_HUM, "in- + hum 不人道"),
    "inhumane": (_R_HUM, "in- + hum 不仁慈"),
    "superhuman": (_R_HUM, "super- + hum 超人"),
    # hydr (water)
    "carbohydrate": (_R_HYDR, "carbo + hydr 水/碳水化合物"),
    "dehydrate": (_R_HYDR, "de- + hydr 水/脱水"),
    "dehydration": (_R_HYDR, "de- + hydr 水/脱水"),
    "hydrate": (_R_HYDR, "hydr 水/水合"),
    "hydraulic": (_R_HYDR, "hydr 水/液压"),
    "hydrocarbon": (_R_HYDR, "hydr 水/烃"),
    "hydroelectric": (_R_HYDR, "hydr 水/水电"),
    "hydrogen": (_R_HYDR, "hydr(水) + gen(生)/氢"),
    # hypo / hyper (under / over)
    "hyperbole": (_R_HYP, "hyper-(过度) + bol(投)/夸张"),
    "hypersensitive": (_R_HYP, "hyper-(过度) + sensitive"),
    "hypertension": (_R_HYP, "hyper-(过度) + tension"),
    "hypocrite": (_R_HYP, "hypo-(在下面) + crit(判断)/伪君子"),
    "hypocritical": (_R_HYP, "hypo-(在下面) + crit(判断)/虚伪"),
    "hypotheses": (_R_HYP, "hypo-(在下面) + thes(放置)/假设"),
    "hypothesis": (_R_HYP, "hypo-(在下面) + thes(放置)/假设"),
    "hypothetical": (_R_HYP, "hypo-(在下面) + thet(放置)/假设"),
    # insul / isol (island)
    "insulate": (_R_INSUL, "insul 岛/绝缘/隔离"),
    "insulation": (_R_INSUL, "insul 岛/绝缘/隔离"),
    "insulator": (_R_INSUL, "insul 岛/绝缘体"),
    "insulin": (_R_INSUL, "insul 岛/胰岛素"),
    "isolate": (_R_INSUL, "isol / insul 岛/隔离"),
    "isolated": (_R_INSUL, "isol / insul 岛/隔离"),
    "isolation": (_R_INSUL, "isol / insul 岛/隔离"),
    "peninsula": (_R_INSUL, "pen(几乎) + insul(岛)/半岛"),
    # iso / ortho (equal / straight)
    "isomer": (_R_ISO, "iso(相等) + mer(部分)"),
    "isotope": (_R_ISO, "iso(相等) + top(位置)"),
    "orthopedic": (_R_ISO, "ortho(正确) + ped(脚/儿童)"),
    # light / luc / lum (light / shine — NOT aluminium!)
    "elucidate": (_R_LIGHT, "e- + luc 光亮/阐明"),
    "illuminate": (_R_LIGHT, "il- + lum 光亮/照明"),
    "illumination": (_R_LIGHT, "il- + lum 光亮/照明"),
    "lucid": (_R_LIGHT, "luc 光亮/清晰"),
    "lucidity": (_R_LIGHT, "luc 光亮/清晰"),
    "luminary": (_R_LIGHT, "lum 光亮/杰出人物"),
    "luminosity": (_R_LIGHT, "lum 光亮/光度"),
    "luminous": (_R_LIGHT, "lum 光亮/发光"),
    "translucent": (_R_LIGHT, "trans- + luc 透光/半透明"),
    # liter (letter)
    "illiteracy": (_R_LITER, "il- + liter 文字/文盲"),
    "illiterate": (_R_LITER, "il- + liter 文字/文盲"),
    "literacy": (_R_LITER, "liter 文字/读写"),
    "literal": (_R_LITER, "liter 文字/字面"),
    "literally": (_R_LITER, "liter 文字/逐字"),
    "literary": (_R_LITER, "liter 文字/文学"),
    "literature": (_R_LITER, "liter 文字/文学"),
    "obliterate": (_R_LITER, "ob- + liter 抹掉字迹/消除"),
    # lud / lus (play / mock / deceive)
    "allude": (_R_LUD, "al- + lud 玩耍/暗示"),
    "allusion": (_R_LUD, "al- + lus 玩耍/暗指"),
    "collude": (_R_LUD, "col- + lud 玩耍/勾结"),
    "collusion": (_R_LUD, "col- + lus 玩耍/勾结"),
    "delude": (_R_LUD, "de- + lud 玩弄/欺骗"),
    "delusion": (_R_LUD, "de- + lus 玩弄/错觉"),
    "elude": (_R_LUD, "e- + lud 躲闪/逃避"),
    "elusive": (_R_LUD, "e- + lus 躲闪/难懂"),
    "illude": (_R_LUD, "il- + lud 玩弄/欺骗"),
    "illusion": (_R_LUD, "il- + lus 玩弄/幻觉"),
    "illusory": (_R_LUD, "il- + lus 幻觉"),
    "interlude": (_R_LUD, "inter- + lud 插曲"),
    "ludicrous": (_R_LUD, "lud 玩耍/荒谬"),
    "prelude": (_R_LUD, "pre- + lud 前奏"),
    # lun (moon)
    "lunar": (_R_LUN, "lun 月亮"),
    "lunatic": (_R_LUN, "lun 月亮/疯狂"),
    # mal (bad / ill)
    "malaria": (_R_MAL, "mal(坏) + aria(空气)"),
    "malediction": (_R_MAL, "mal(恶) + dict(说)"),
    "malfunction": (_R_MAL, "mal(坏) + function(功能)"),
    "malice": (_R_MAL, "mal 坏/恶意"),
    "malicious": (_R_MAL, "mal 坏/恶毒"),
    "malign": (_R_MAL, "mal 坏/诽谤"),
    "malignant": (_R_MAL, "mal 坏/恶性"),
    "malnutrition": (_R_MAL, "mal(不良) + nutrition(营养)"),
    "malpractice": (_R_MAL, "mal(不当) + practice(执业)"),
    "maltreat": (_R_MAL, "mal(坏) + treat(对待)"),
    # mar (sea)
    "marine": (_R_MAR, "mar 海/海洋"),
    "mariner": (_R_MAR, "mar 海/海员"),
    "maritime": (_R_MAR, "mar 海/海事"),
    "submarine": (_R_MAR, "sub-(下) + mar(海)"),
    "ultramarine": (_R_MAR, "ultra-(超) + mar(海)"),
    # mech (machine)
    "mechanic": (_R_MECH, "mech 机械"),
    "mechanical": (_R_MECH, "mech 机械"),
    "mechanically": (_R_MECH, "mech 机械"),
    "mechanics": (_R_MECH, "mech 机械"),
    "mechanism": (_R_MECH, "mech 机械/机制"),
    "mechanization": (_R_MECH, "mech 机械化"),
    "mechanize": (_R_MECH, "mech 机械化"),
    # meter / metr (measure)
    "asymmetric": (_R_METR, "a- + sym- + metr 测量/不对称"),
    "asymmetry": (_R_METR, "a- + sym- + metr 测量/不对称"),
    "barometer": (_R_METR, "baro(压) + meter(测量)"),
    "centimeter": (_R_METR, "centi(百) + meter(米)"),
    "centimetre": (_R_METR, "centi(百) + metre(米)"),
    "diameter": (_R_METR, "dia(穿) + meter(测量)"),
    "metric": (_R_METR, "metr 测量/公制"),
    "millimeter": (_R_METR, "milli(千) + meter(米)"),
    "millimetre": (_R_METR, "milli(千) + metre(米)"),
    "parameter": (_R_METR, "para(旁) + meter(测量)"),
    "perimeter": (_R_METR, "peri(周) + meter(测量)"),
    "symmetrical": (_R_METR, "sym-(共) + metr(测量)"),
    "symmetry": (_R_METR, "sym-(共) + metr(测量)"),
    "thermometer": (_R_METR, "thermo(热) + meter(测量)"),
    # micro / macro (small / large)
    "macroeconomics": (_R_MICRO, "macro(宏观) + economics"),
    "macroscopic": (_R_MICRO, "macro(宏观) + scop(看)"),
    "microcomputer": (_R_MICRO, "micro(微) + computer"),
    "microeconomics": (_R_MICRO, "micro(微) + economics"),
    "microscope": (_R_MICRO, "micro(微) + scop(看)"),
    "microscopic": (_R_MICRO, "micro(微) + scop(看)"),
    "microwave": (_R_MICRO, "micro(微) + wave(波)"),
    # milit (soldier / military)
    "demilitarize": (_R_MILIT, "de- + milit 军事/非军事化"),
    "militancy": (_R_MILIT, "milit 军事/好战"),
    "militant": (_R_MILIT, "milit 军事/激进"),
    "militarism": (_R_MILIT, "milit 军事/军国主义"),
    "military": (_R_MILIT, "milit 军事"),
    "militia": (_R_MILIT, "milit 军事/民兵"),
    # mod (measure / manner / adjust)
    "accommodate": (_R_MOD, "ac- + com- + mod 调整/容纳"),
    "accommodation": (_R_MOD, "ac- + com- + mod 调整/住宿"),
    "commodity": (_R_MOD, "com- + mod 合适/商品"),
    "mode": (_R_MOD, "mod 模式/方式"),
    "model": (_R_MOD, "mod 模式/模型"),
    "moderate": (_R_MOD, "mod 衡量/适度"),
    "moderately": (_R_MOD, "mod 衡量/适度"),
    "moderation": (_R_MOD, "mod 衡量/节制"),
    "modest": (_R_MOD, "mod 衡量/谦虚"),
    "modesty": (_R_MOD, "mod 衡量/谦虚"),
    "modification": (_R_MOD, "mod(模式) + fic(做)"),
    "modify": (_R_MOD, "mod(模式) + fy(使)"),
    "modular": (_R_MOD, "mod 模式/模块"),
    "modulate": (_R_MOD, "mod 模式/调节"),
    "modulation": (_R_MOD, "mod 模式/调节"),
    "module": (_R_MOD, "mod 模式/模块"),
    "remodel": (_R_MOD, "re- + mod 改造"),
    # mor (moral / custom)
    "amoral": (_R_MOR, "a- + mor 道德/无关道德"),
    "immoral": (_R_MOR, "im- + mor 道德/不道德"),
    "immorality": (_R_MOR, "im- + mor 道德/不道德"),
    "moral": (_R_MOR, "mor 道德/习俗"),
    "morale": (_R_MOR, "mor 道德/士气"),
    "morality": (_R_MOR, "mor 道德/品行"),
    "mores": (_R_MOR, "mor 习俗/惯例"),
    # morph (form / shape)
    "amorphous": (_R_MORPH, "a- + morph 无定形"),
    "metamorphosis": (_R_MORPH, "meta- + morph 变形"),
    "morphological": (_R_MORPH, "morph 形态学"),
    "morphology": (_R_MORPH, "morph 形态学"),
    # mort (death)
    "immortal": (_R_MORT, "im- + mort 死亡/不朽"),
    "immortality": (_R_MORT, "im- + mort 死亡/不朽"),
    "mortal": (_R_MORT, "mort 死亡/凡人"),
    "mortality": (_R_MORT, "mort 死亡/死亡率"),
    "mortgage": (_R_MORT, "mort(死) + gage(抵押)"),
    "mortify": (_R_MORT, "mort 死亡/使羞愧"),
    "postmortem": (_R_MORT, "post-(后) + mort(死亡)"),
    # mono / multi / poly (one / many)
    "monogamy": (_R_MULTI, "mono(单) + gam(婚)"),
    "monopolize": (_R_MULTI, "mono(单) + pol(卖)/垄断"),
    "monopoly": (_R_MULTI, "mono(单) + pol(卖)/垄断"),
    "monotonous": (_R_MULTI, "mono(单) + ton(音)/单调"),
    "monotony": (_R_MULTI, "mono(单) + ton(音)/单调"),
    "multicultural": (_R_MULTI, "multi(多) + culture"),
    "multilateral": (_R_MULTI, "multi(多) + later(边)"),
    "multimedia": (_R_MULTI, "multi(多) + media"),
    "multinational": (_R_MULTI, "multi(多) + national"),
    "multitude": (_R_MULTI, "multi(多) + -tude"),
    "polygon": (_R_MULTI, "poly(多) + gon(角)"),
    "polymer": (_R_MULTI, "poly(多) + mer(部分)"),
    "polytechnic": (_R_MULTI, "poly(多) + tech(技术)"),
    # nom / nym (name / law)
    "acronym": (_R_NOM, "acro + nym 名字/首字母缩写"),
    "anonymity": (_R_NOM, "an- + nym 名字/匿名"),
    "anonymous": (_R_NOM, "an- + nym 名字/匿名"),
    "antonym": (_R_NOM, "ant- + nym 名字/反义词"),
    "denominate": (_R_NOM, "de- + nom 命名"),
    "denomination": (_R_NOM, "de- + nom 命名/面额"),
    "ignominy": (_R_NOM, "ig- + nom 名字/耻辱"),
    "nominal": (_R_NOM, "nom 名字/名义"),
    "nominate": (_R_NOM, "nom 名字/提名"),
    "nomination": (_R_NOM, "nom 名字/提名"),
    "nominee": (_R_NOM, "nom 名字/被提名者"),
    "pseudonym": (_R_NOM, "pseudo(假) + nym(名)"),
    "synonym": (_R_NOM, "syn-(同) + nym(名)"),
    "synonymous": (_R_NOM, "syn-(同) + nym(名)"),
    "taxonomy": (_R_NOM, "tax + nom 规则/分类学"),
    # nutr / nurs (nourish)
    "nourish": (_R_NUTR, "nutr / nour 滋养"),
    "nourishment": (_R_NUTR, "nutr / nour 滋养"),
    "nursery": (_R_NUTR, "nurs 抚育/托儿所"),
    "nutrient": (_R_NUTR, "nutr 滋养/营养素"),
    "nutrition": (_R_NUTR, "nutr 滋养/营养"),
    "nutritional": (_R_NUTR, "nutr 滋养/营养"),
    "nutritious": (_R_NUTR, "nutr 滋养/有营养"),
    "nurture": (_R_NUTR, "nutr 滋养/培育"),
    # omni / pan (all)
    "omnipotent": (_R_OMNI, "omni(全) + pot(能力)"),
    "omnipresent": (_R_OMNI, "omni(全) + present(在)"),
    "omniscient": (_R_OMNI, "omni(全) + sci(知)"),
    "omnivore": (_R_OMNI, "omni(全) + vor(吃)"),
    "panorama": (_R_OMNI, "pan(全) + orama(景)"),
    "panoramic": (_R_OMNI, "pan(全) + orama(景)"),
    "pantheon": (_R_OMNI, "pan(全) + theo(神)"),
    # oper (work)
    "cooperate": (_R_OPER, "co- + oper 工作/合作"),
    "cooperation": (_R_OPER, "co- + oper 工作/合作"),
    "cooperative": (_R_OPER, "co- + oper 工作/合作"),
    "opera": (_R_OPER, "oper 作品/歌剧"),
    "operate": (_R_OPER, "oper 工作/操作"),
    "operation": (_R_OPER, "oper 工作/运作"),
    "operational": (_R_OPER, "oper 工作/运作"),
    "operative": (_R_OPER, "oper 工作/有效"),
    "operator": (_R_OPER, "oper 工作/操作员"),
    # opt (choose / eye / best)
    "adopt": (_R_OPT, "ad- + opt 选择/采用"),
    "adoption": (_R_OPT, "ad- + opt 选择/采用"),
    "opt": (_R_OPT, "opt 选择"),
    "optic": (_R_OPT, "opt 眼睛/光学"),
    "optical": (_R_OPT, "opt 眼睛/光学"),
    "optimal": (_R_OPT, "opt 最佳"),
    "optimism": (_R_OPT, "opt 最佳/乐观"),
    "optimist": (_R_OPT, "opt 最佳/乐观者"),
    "optimistic": (_R_OPT, "opt 最佳/乐观"),
    "optimize": (_R_OPT, "opt 最佳/优化"),
    "optimum": (_R_OPT, "opt 最佳"),
    "option": (_R_OPT, "opt 选择/选项"),
    "optional": (_R_OPT, "opt 选择/可选"),
    # pac / peas (peace / pact)
    "appease": (_R_PAC, "ap- + peas 和平/安抚"),
    "appeasement": (_R_PAC, "ap- + peas 和平/安抚"),
    "pacific": (_R_PAC, "pac 和平/太平洋"),
    "pacifist": (_R_PAC, "pac 和平主义者"),
    "pacify": (_R_PAC, "pac 和平/平息"),
    "pact": (_R_PAC, "pac / pact 约定/契约"),
    "peace": (_R_PAC, "pac / peac 和平"),
    "peaceful": (_R_PAC, "pac / peac 和平"),
    # para (beside / beyond)
    "parachute": (_R_PARA, "para-(防) + chute(坠落)"),
    "paradigm": (_R_PARA, "para-(旁) + deigm(展示)/范式"),
    "parallel": (_R_PARA, "para-(旁) + allel(彼此)"),
    "paralyse": (_R_PARA, "para-(旁) + lys(解开)/麻痹"),
    "paralysis": (_R_PARA, "para-(旁) + lys(解开)/瘫痪"),
    "paralyze": (_R_PARA, "para-(旁) + lys(解开)/麻痹"),
    "parasite": (_R_PARA, "para-(旁) + sit(吃)/寄生"),
    "parasitic": (_R_PARA, "para-(旁) + sit(吃)/寄生"),
    # pass / pati (suffer / feel — NOT compass!)
    "compassion": (_R_PASS, "com- + pass 感受/同情"),
    "compassionate": (_R_PASS, "com- + pass 感受/同情"),
    "compatible": (_R_PASS, "com- + pati 承受/兼容"),
    "impassive": (_R_PASS, "im- + pass 无动于衷"),
    "passion": (_R_PASS, "pass 强烈情感"),
    "passionate": (_R_PASS, "pass 充满激情"),
    "passive": (_R_PASS, "pass 被动/承受"),
    "patience": (_R_PASS, "pati 承受/耐心"),
    "patient": (_R_PASS, "pati 承受/耐心"),
    # path (feeling / suffering / disease)
    "antipathy": (_R_PATH, "anti-(反) + path(感情)"),
    "apathetic": (_R_PATH, "a-(无) + path(感情)"),
    "apathy": (_R_PATH, "a-(无) + path(感情)"),
    "empathetic": (_R_PATH, "em-(入) + path(感情)"),
    "empathize": (_R_PATH, "em-(入) + path(感情)"),
    "empathy": (_R_PATH, "em-(入) + path(感情)"),
    "pathetic": (_R_PATH, "path 情感/可悲"),
    "pathological": (_R_PATH, "path(疾病) + logy(学科)"),
    "pathology": (_R_PATH, "path(疾病) + logy(学科)"),
    "sympathetic": (_R_PATH, "sym-(共) + path(情感)"),
    "sympathize": (_R_PATH, "sym-(共) + path(情感)"),
    "sympathy": (_R_PATH, "sym-(共) + path(情感)"),
    "telepathy": (_R_PATH, "tele(远) + path(感应)"),
    # patr / patri (father / homeland)
    "compatriot": (_R_PATR, "com- + patri 祖国/同胞"),
    "expatriate": (_R_PATR, "ex- + patri 祖国/移居国外"),
    "paternal": (_R_PATR, "pater 父亲"),
    "patriot": (_R_PATR, "patri 祖国/爱国者"),
    "patriotic": (_R_PATR, "patri 祖国/爱国"),
    "patriotism": (_R_PATR, "patri 祖国/爱国主义"),
    "patron": (_R_PATR, "patr 父亲/赞助人"),
    "patronage": (_R_PATR, "patr 资助/光顾"),
    "patronize": (_R_PATR, "patr 赞助/居高临下"),
    # peri (around)
    "period": (_R_PERI, "peri-(周) + hod(路)/周期"),
    "periodic": (_R_PERI, "peri-(周) + hod(路)/周期"),
    "periodical": (_R_PERI, "peri-(周) + hod(路)/期刊"),
    "peripheral": (_R_PERI, "peri-(周) + pher(带)/外围"),
    "periphery": (_R_PERI, "peri-(周) + pher(带)/外围"),
    # pet (seek / strive)
    "appetite": (_R_PET, "ap- + pet 追求/食欲"),
    "compete": (_R_PET, "com- + pet 共同追求/竞争"),
    "competence": (_R_PET, "com- + pet 胜任"),
    "competent": (_R_PET, "com- + pet 胜任"),
    "competition": (_R_PET, "com- + pet 竞争"),
    "competitive": (_R_PET, "com- + pet 竞争"),
    "competitor": (_R_PET, "com- + pet 竞争者"),
    "impetuous": (_R_PET, "im- + pet 冲动"),
    "impetus": (_R_PET, "im- + pet 推动力"),
    "perpetual": (_R_PET, "per- + pet 持续/永久"),
    "perpetuate": (_R_PET, "per- + pet 使永久"),
    "petition": (_R_PET, "pet 请求/请愿"),
    "petitioner": (_R_PET, "pet 请求/请愿人"),
    "repeat": (_R_PET, "re- + pet 再追求/重复"),
    "repetition": (_R_PET, "re- + pet 重复"),
    "repetitive": (_R_PET, "re- + pet 重复"),
    # phil (love)
    "philanthropic": (_R_PHIL, "phil(爱) + anthrop(人)"),
    "philanthropist": (_R_PHIL, "phil(爱) + anthrop(人)"),
    "philanthropy": (_R_PHIL, "phil(爱) + anthrop(人)"),
    "philosopher": (_R_PHIL, "phil(爱) + soph(智慧)"),
    "philosophical": (_R_PHIL, "phil(爱) + soph(智慧)"),
    "philosophy": (_R_PHIL, "phil(爱) + soph(智慧)"),
    # poli / pol (city / politics)
    "metropolis": (_R_POLI, "metro(母) + pol(城市)"),
    "metropolitan": (_R_POLI, "metro(母) + pol(城市)"),
    "police": (_R_POLI, "poli 城邦/治安"),
    "policy": (_R_POLI, "poli 城邦/政策"),
    "political": (_R_POLI, "poli 城邦/政治"),
    "politician": (_R_POLI, "poli 城邦/政治家"),
    "politics": (_R_POLI, "poli 城邦/政治"),
    # popul / publ (people / public)
    "depopulate": (_R_POPUL, "de- + popul 人民/人口减少"),
    "overpopulate": (_R_POPUL, "over- + popul 人民/人口过剩"),
    "popular": (_R_POPUL, "popul 民众/流行"),
    "popularity": (_R_POPUL, "popul 民众/普及"),
    "popularize": (_R_POPUL, "popul 民众/普及"),
    "populate": (_R_POPUL, "popul 民众/居住"),
    "population": (_R_POPUL, "popul 民众/人口"),
    "populous": (_R_POPUL, "popul 民众/人口稠密"),
    "public": (_R_POPUL, "publ 公众/公共"),
    "publication": (_R_POPUL, "publ 公众/出版物"),
    "publicity": (_R_POPUL, "publ 公众/宣传"),
    "publicize": (_R_POPUL, "publ 公众/公开"),
    "publish": (_R_POPUL, "publ 公众/出版"),
    "republic": (_R_POPUL, "re(事物) + publ(公共)/共和"),
    "republican": (_R_POPUL, "re + publ 共和"),
    # prim / prin (first)
    "primacy": (_R_PRIM, "prim 第一/首要"),
    "primal": (_R_PRIM, "prim 第一/原始"),
    "primarily": (_R_PRIM, "prim 第一/主要"),
    "primary": (_R_PRIM, "prim 第一/主要"),
    "primate": (_R_PRIM, "prim 第一/灵长类"),
    "prime": (_R_PRIM, "prim 第一/全盛"),
    "primitive": (_R_PRIM, "prim 第一/原始"),
    "prince": (_R_PRIM, "prin 第一/王子"),
    "principal": (_R_PRIM, "prin 第一/主要/校长"),
    "principally": (_R_PRIM, "prin 第一/主要"),
    "principle": (_R_PRIM, "prin 第一/原则"),
    # priv (private / deprive)
    "deprivation": (_R_PRIV, "de- + priv 剥夺"),
    "deprive": (_R_PRIV, "de- + priv 剥夺"),
    "privacy": (_R_PRIV, "priv 私人/隐私"),
    "private": (_R_PRIV, "priv 私人"),
    "privately": (_R_PRIV, "priv 私人"),
    "privatization": (_R_PRIV, "priv 私人/私有化"),
    "privatize": (_R_PRIV, "priv 私人/私有化"),
    "privilege": (_R_PRIV, "priv(私人) + leg(法)/特权"),
    "privileged": (_R_PRIV, "priv(私人) + leg(法)/享有特权"),
    # proxim (near)
    "approximate": (_R_PROXIM, "ap- + proxim 接近/大约"),
    "approximately": (_R_PROXIM, "ap- + proxim 接近/大约"),
    "approximation": (_R_PROXIM, "ap- + proxim 接近/近似"),
    "proximate": (_R_PROXIM, "proxim 接近/紧邻"),
    "proximity": (_R_PROXIM, "proxim 接近/邻近"),
    # psych (mind / spirit)
    "psyche": (_R_PSYCH, "psych 心理/灵魂"),
    "psychiatric": (_R_PSYCH, "psych 心理/精神病"),
    "psychiatrist": (_R_PSYCH, "psych 心理/精神病学家"),
    "psychiatry": (_R_PSYCH, "psych 心理/精神病学"),
    "psychological": (_R_PSYCH, "psych 心理"),
    "psychologist": (_R_PSYCH, "psych 心理学家"),
    "psychology": (_R_PSYCH, "psych 心理学"),
    "psychopath": (_R_PSYCH, "psych(心理) + path(病)"),
    "psychotherapy": (_R_PSYCH, "psych(心理) + therapy(治疗)"),
    # put (think / reckon / compute)
    "computation": (_R_PUT, "com- + put 计算"),
    "compute": (_R_PUT, "com- + put 计算"),
    "computer": (_R_PUT, "com- + put 计算"),
    "depute": (_R_PUT, "de- + put 委派"),
    "deputy": (_R_PUT, "de- + put 副手/代表"),
    "disputable": (_R_PUT, "dis- + put 争论"),
    "dispute": (_R_PUT, "dis- + put 争论"),
    "disrepute": (_R_PUT, "dis- + re- + put 坏名声"),
    "impute": (_R_PUT, "im- + put 归咎于"),
    "reputable": (_R_PUT, "re- + put 有声望"),
    "reputation": (_R_PUT, "re- + put 声誉"),
    "repute": (_R_PUT, "re- + put 声望"),
    # qual / quant (kind / amount)
    "disqualify": (_R_QUAL, "dis- + qual 使丧失资格"),
    "qualification": (_R_QUAL, "qual 性质/资格"),
    "qualify": (_R_QUAL, "qual 性质/使合格"),
    "qualitative": (_R_QUAL, "qual 性质/定性"),
    "quality": (_R_QUAL, "qual 性质/质量"),
    "quantify": (_R_QUAL, "quant 数量/量化"),
    "quantitative": (_R_QUAL, "quant 数量/定量"),
    "quantity": (_R_QUAL, "quant 数量"),
    "quantum": (_R_QUAL, "quant 数量/量子"),
    # rad / radi (ray / root)
    "eradicate": (_R_RAD, "e- + rad 根/根除"),
    "eradication": (_R_RAD, "e- + rad 根/根除"),
    "radial": (_R_RAD, "rad 光线/辐射"),
    "radiance": (_R_RAD, "rad 光线/光辉"),
    "radiant": (_R_RAD, "rad 光线/辐射"),
    "radiate": (_R_RAD, "rad 光线/辐射"),
    "radiation": (_R_RAD, "rad 光线/辐射"),
    "radiator": (_R_RAD, "rad 光线/散热器"),
    "radical": (_R_RAD, "rad 根/根本/激进"),
    "radically": (_R_RAD, "rad 根/彻底"),
    "radioactive": (_R_RAD, "radi + active 放射"),
    "radioactivity": (_R_RAD, "radi + activity 放射"),
    "radius": (_R_RAD, "rad 半径/辐射"),
    # retro (backward)
    "retroactive": (_R_RETRO, "retro-(向后) + act(行动)"),
    "retrograde": (_R_RETRO, "retro-(向后) + grad(走)"),
    "retrospection": (_R_RETRO, "retro-(向后) + spec(看)"),
    # rupt -> reuse CET-4 39
    "disrupt": (_R_RUPT, "dis- + rupt 破裂/扰乱"),
    "disruption": (_R_RUPT, "dis- + rupt 破裂/中断"),
    "disruptive": (_R_RUPT, "dis- + rupt 破裂/破坏性"),
    "erupt": (_R_RUPT, "e- + rupt 破裂/喷发"),
    "eruption": (_R_RUPT, "e- + rupt 破裂/爆发"),
    # sal / san / salut (health / save)
    "insane": (_R_SAL, "in- + san 健康/疯狂"),
    "insanity": (_R_SAL, "in- + san 健康/精神失常"),
    "salutation": (_R_SAL, "salut 健康/问候"),
    "salute": (_R_SAL, "salut 健康/致敬"),
    "salvage": (_R_SAL, "sal / salv 拯救/抢救"),
    "salvation": (_R_SAL, "sal / salv 拯救"),
    "sanitary": (_R_SAL, "san 健康/卫生"),
    "sanitation": (_R_SAL, "san 健康/环境卫生"),
    "sanity": (_R_SAL, "san 健康/理智"),
    # sat / satis (enough / fill)
    "insatiable": (_R_SAT, "in- + sat 满足/不知足"),
    "satisfaction": (_R_SAT, "satis(足够) + fact(做)"),
    "satisfactory": (_R_SAT, "satis(足够) + fact(做)"),
    "satisfy": (_R_SAT, "satis(足够) + fy(使)"),
    "saturate": (_R_SAT, "sat 满/饱和"),
    "saturated": (_R_SAT, "sat 满/饱和"),
    "saturation": (_R_SAT, "sat 满/饱和"),
    # scen (scene / stage)
    "obscene": (_R_SCEN, "ob- + scen 场景/淫秽"),
    "obscenity": (_R_SCEN, "ob- + scen 场景/淫秽"),
    "scenario": (_R_SCEN, "scen 场景/方案"),
    "scene": (_R_SCEN, "scen 场景/舞台"),
    "scenery": (_R_SCEN, "scen 场景/风景"),
    "scenic": (_R_SCEN, "scen 场景/风景优美"),
    # scop (look / viewer)
    "horoscope": (_R_SCOP, "horo(时辰) + scop(看)"),
    "kaleidoscope": (_R_SCOP, "kaleido + scop(看)"),
    "periscope": (_R_SCOP, "peri-(周) + scop(看)"),
    "scope": (_R_SCOP, "scop 看/范围"),
    "telescope": (_R_SCOP, "tele(远) + scop(看)"),
    "telescopic": (_R_SCOP, "tele(远) + scop(看)"),
    # semi (half)
    "semicircle": (_R_SEMI, "semi-(半) + circle"),
    "semicolon": (_R_SEMI, "semi-(半) + colon"),
    "semifinal": (_R_SEMI, "semi-(半) + final"),
    # separ / sep (apart)
    "inseparable": (_R_SEP, "in- + separ 分开/不可分"),
    "separate": (_R_SEP, "se- + par 分开"),
    "separately": (_R_SEP, "se- + par 分开"),
    "separation": (_R_SEP, "se- + par 分开"),
    "separatist": (_R_SEP, "se- + par 分离主义者"),
    # soc (companion / society)
    "antisocial": (_R_SOC, "anti- + soc 社会/反社会"),
    "associate": (_R_SOC, "as- + soc 伙伴/联合"),
    "association": (_R_SOC, "as- + soc 伙伴/协会"),
    "dissociate": (_R_SOC, "dis- + soc 伙伴/分离"),
    "sociable": (_R_SOC, "soc 伙伴/好交际"),
    "social": (_R_SOC, "soc 伙伴/社会"),
    "socialism": (_R_SOC, "soc 伙伴/社会主义"),
    "socialist": (_R_SOC, "soc 伙伴/社会主义者"),
    "society": (_R_SOC, "soc 伙伴/社会"),
    # sol (alone / solid / sun — NOT solemn or solicit!)
    "consolidate": (_R_SOL, "con- + sol 坚实/巩固"),
    "consolidation": (_R_SOL, "con- + sol 坚实/巩固"),
    "desolate": (_R_SOL, "de- + sol 单独/荒凉"),
    "desolation": (_R_SOL, "de- + sol 单独/荒凉"),
    "solar": (_R_SOL, "sol 太阳"),
    "sole": (_R_SOL, "sol 单独/唯一"),
    "solely": (_R_SOL, "sol 单独/仅仅"),
    "solid": (_R_SOL, "sol 坚实/固体"),
    "solidarity": (_R_SOL, "sol 坚实/团结"),
    "solidify": (_R_SOL, "sol 坚实/凝固"),
    "solitary": (_R_SOL, "sol 单独/孤独"),
    "solitude": (_R_SOL, "sol 单独/独处"),
    "solo": (_R_SOL, "sol 单独/独奏"),
    "soloist": (_R_SOL, "sol 单独/独奏者"),
    # solv / solut -> reuse CET-4 38
    "dissolution": (_R_SOLV, "dis- + solut 解开/解散"),
    "insoluble": (_R_SOLV, "in- + solv 解开/难解"),
    "solvency": (_R_SOLV, "solv 解开/偿付能力"),
    "solvent": (_R_SOLV, "solv 解开/溶剂/有偿付能力"),
    # spond / spons (pledge / answer)
    "correspond": (_R_SPOND, "cor- + spond 承诺/一致"),
    "correspondence": (_R_SPOND, "cor- + spond 对应/信件"),
    "correspondent": (_R_SPOND, "cor- + spond 记者/通讯"),
    "corresponding": (_R_SPOND, "cor- + spond 相应"),
    "despondent": (_R_SPOND, "de- + spond 沮丧"),
    "irresponsible": (_R_SPOND, "ir- + re- + spons 负责"),
    "respond": (_R_SPOND, "re- + spond 回应"),
    "respondent": (_R_SPOND, "re- + spond 被访者/被告"),
    "responsibility": (_R_SPOND, "re- + spons 责任"),
    "responsible": (_R_SPOND, "re- + spons 负责"),
    "sponsor": (_R_SPOND, "spons 承诺/赞助"),
    "sponsorship": (_R_SPOND, "spons 承诺/赞助"),
    # sym / syn (together)
    "syndicate": (_R_SYM, "syn-(共) + dic(判断)/辛迪加"),
    "syndrome": (_R_SYM, "syn-(共) + drom(跑)/综合征"),
    # tang / tact (touch — NOT tangle!)
    "contact": (_R_TANG, "con- + tact 接触"),
    "contagion": (_R_TANG, "con- + tag 接触/传染"),
    "contagious": (_R_TANG, "con- + tag 接触/传染"),
    "contaminate": (_R_TANG, "con- + tam/tang 接触/污染"),
    "contamination": (_R_TANG, "con- + tam/tang 接触/污染"),
    "intact": (_R_TANG, "in-(未) + tact(触)/完好"),
    "intangible": (_R_TANG, "in-(不) + tang(触)/无形"),
    "tact": (_R_TANG, "tact 触觉/得体"),
    "tactful": (_R_TANG, "tact 触觉/圆通"),
    "tactile": (_R_TANG, "tact 触觉"),
    "tangent": (_R_TANG, "tang 接触/切线"),
    "tangible": (_R_TANG, "tang 接触/有形"),
    # tech (craft / skill)
    "technical": (_R_TECH, "tech 技艺/技术"),
    "technically": (_R_TECH, "tech 技艺/技术"),
    "technician": (_R_TECH, "tech 技艺/技师"),
    "technique": (_R_TECH, "tech 技艺/技巧"),
    "technological": (_R_TECH, "tech 技艺/科技"),
    # tele (far)
    "telecommunication": (_R_TELE, "tele(远) + communication"),
    "television": (_R_TELE, "tele(远) + vis(看)"),
    "televise": (_R_TELE, "tele(远) + vis(看)"),
    # terr (land / earth — NEVER terrible/terrify/terror/terrorist/deterrent!)
    "extraterrestrial": (_R_TERR, "extra- + terr 土地/外星"),
    "mediterranean": (_R_TERR, "medi(中) + terr(陆)/地中海"),
    "subterranean": (_R_TERR, "sub-(下) + terr(地)"),
    "terrace": (_R_TERR, "terr 土地/梯田/露台"),
    "terrain": (_R_TERR, "terr 土地/地形"),
    "terrestrial": (_R_TERR, "terr 土地/陆生"),
    "territorial": (_R_TERR, "terr 土地/领土"),
    "territory": (_R_TERR, "terr 土地/领土"),
    # therm (heat)
    "thermal": (_R_THERM, "therm 热/热力"),
    "thermostat": (_R_THERM, "therm(热) + stat(稳定)"),
    # thes / thet (place / put)
    "aesthetic": (_R_THES, "aes + thet 感知/审美"),
    "aesthetics": (_R_THES, "aes + thet 感知/美学"),
    "antithesis": (_R_THES, "anti- + thes 放置/对立"),
    "esthetic": (_R_THES, "es + thet 感知/审美"),
    "parenthesis": (_R_THES, "para- + en- + thes 括号"),
    "prosthetic": (_R_THES, "pros- + thet 假体"),
    "synthesis": (_R_THES, "syn-(共) + thes(放置)/综合"),
    "synthesize": (_R_THES, "syn-(共) + thes(放置)/合成"),
    "synthetic": (_R_THES, "syn-(共) + thet(放置)/合成"),
    "thesis": (_R_THES, "thes 放置/论点"),
    # tort (twist)
    "contort": (_R_TORT, "con- + tort 扭曲"),
    "extort": (_R_TORT, "ex- + tort 拧出/勒索"),
    "extortion": (_R_TORT, "ex- + tort 拧出/勒索"),
    "tort": (_R_TORT, "tort 扭曲/侵权"),
    "tortuous": (_R_TORT, "tort 扭曲/曲折"),
    "torture": (_R_TORT, "tort 扭曲/折磨"),
    # trib (tribe)
    "tribal": (_R_TRIB, "trib 部落"),
    "tribe": (_R_TRIB, "trib 部落"),
    "tribunal": (_R_TRIB, "trib 部落/法庭"),
    "tribune": (_R_TRIB, "trib 部落/护民官"),
    # uni (one)
    "reunion": (_R_UNI, "re- + uni 一/团聚"),
    "reunite": (_R_UNI, "re- + uni 一/重聚"),
    "unification": (_R_UNI, "uni 一/统一"),
    "unify": (_R_UNI, "uni 一/统一"),
    "union": (_R_UNI, "uni 一/联盟"),
    "unique": (_R_UNI, "uni 一/独特"),
    "unison": (_R_UNI, "uni(一) + son(声)"),
    "unit": (_R_UNI, "uni 一/单元"),
    "unite": (_R_UNI, "uni 一/联合"),
    "unity": (_R_UNI, "uni 一/团结"),
    # urb (city)
    "conurbation": (_R_URB, "con- + urb 城市/连片都市"),
    "suburb": (_R_URB, "sub-(下) + urb(城)/郊区"),
    "suburban": (_R_URB, "sub-(下) + urb(城)/郊区"),
    "urban": (_R_URB, "urb 城市"),
    "urbanization": (_R_URB, "urb 城市化"),
    "urbanize": (_R_URB, "urb 城市化"),
    # verb (word)
    "adverb": (_R_VERB, "ad- + verb 词/副词"),
    "proverb": (_R_VERB, "pro- + verb 词/谚语"),
    "verb": (_R_VERB, "verb 词语/动词"),
    "verbal": (_R_VERB, "verb 词语/口头"),
    "verbally": (_R_VERB, "verb 词语/口头"),
    "verbatim": (_R_VERB, "verb 词语/逐字"),
    "verbose": (_R_VERB, "verb 词语/冗长"),
    # vict / vinc (conquer)
    "convince": (_R_VICT, "con- + vinc 征服/说服"),
    "convincing": (_R_VICT, "con- + vinc 征服/有说服力"),
    "evict": (_R_VICT, "e- + vict 征服/驱逐"),
    "eviction": (_R_VICT, "e- + vict 征服/驱逐"),
    "invincible": (_R_VICT, "in-(不) + vinc(征服)/无敌"),
    "province": (_R_VICT, "pro- + vinc 辖区/省份"),
    "provincial": (_R_VICT, "pro- + vinc 省份"),
    "vanquish": (_R_VICT, "vinc / vanqu 征服"),
    "victor": (_R_VICT, "vict 征服/胜利者"),
    "victorious": (_R_VICT, "vict 征服/胜利"),
    "victory": (_R_VICT, "vict 征服/胜利"),
    # viv / vit (life)
    "convivial": (_R_VIV, "con- + viv 生命/欢乐"),
    "survivor": (_R_VIV, "sur- + viv 生命/幸存者"),
    "viability": (_R_VIV, "viv / vi 生命/可行性"),
    "viable": (_R_VIV, "viv / vi 生命/可行"),
    "vital": (_R_VIV, "vit 生命/至关重要"),
    "vitality": (_R_VIV, "vit 生命/活力"),
    "vitalize": (_R_VIV, "vit 生命/赋予活力"),
    "vitamin": (_R_VIV, "vit 生命/维生素"),
    "vitamine": (_R_VIV, "vit 生命/维生素"),
    "vividly": (_R_VIV, "viv 生命/生动"),
    # vol (will / wish)
    "involuntary": (_R_VOL, "in- + vol 意愿/非自愿"),
    "malevolent": (_R_VOL, "mal(恶) + vol(意愿)"),
    "volition": (_R_VOL, "vol 意愿/意志"),
    "voluntary": (_R_VOL, "vol 意愿/自愿"),
    "volunteer": (_R_VOL, "vol 意愿/志愿者"),
    # zeal / zel (zeal / envy)
    "jealous": (_R_ZEAL, "zeal / jeal 热忱/嫉妒"),
    "jealousy": (_R_ZEAL, "zeal / jeal 热忱/嫉妒"),
    "zeal": (_R_ZEAL, "zeal 热忱"),
    "zealot": (_R_ZEAL, "zeal 热忱/狂热者"),
    "zealous": (_R_ZEAL, "zeal 热忱"),
}

for _pw, _pval in PHASE3_EXACT_ROOTS.items():
    EXACT_ROOT_DICT.setdefault(_pw, _pval)

# Strict word-safe Greek/Latin patterns for Phase 3 (with guard exclusions)
_PHASE3_RAW_PATTERNS: list[tuple[str, str, str, set[str]]] = [
    (r"^aero[a-z]{2,}", _R_AER, "aer / aero 空气/飞行", set()),
    (r"^auto(?:bio|crat|crac|mat|mob|nom|ps)", _R_AUTO, "auto 自我/自动", set()),
    (r"^bio(?:chem|degrad|divers|graph|log|tech|spher)", _R_BIO, "bio 生命/生物", set()),
    (r"^chron(?:ic|o)", _R_CHRON, "chron 时间/年代", set()),
    (r"^geo(?:graph|log|metr|polit|therm)", _R_GEO, "geo 地球/地理", set()),
    (r"^hydr(?:o|a|ic|at)", _R_HYDR, "hydr 水/氢", set()),
    (r"^hyper[a-z]{4,}", _R_HYP, "hyper- 过度/超", set()),
    (r"^hypo(?:cris|crit|thes|thet|ther)", _R_HYP, "hypo- 在下/不足", set()),
    (r"^macro[a-z]{4,}", _R_MICRO, "macro- 宏观/大", set()),
    (r"^micro(?:b|c|e|o|p|s|w)", _R_MICRO, "micro- 微小", set()),
    (r"^multi[a-z]{4,}", _R_MULTI, "multi- 多", set()),
    (r"^poly(?:gam|gon|mer|tech|the)", _R_MULTI, "poly- 多", set()),
    (r"^mono(?:gam|log|pol|ton)", _R_MULTI, "mono- 单", set()),
    (r"^pseudo[a-z]{3,}", _R_PSEUDO, "pseudo- 假/伪", set()),
    (r"^retro(?:act|grad|spec)", _R_RETRO, "retro- 向后/回顾", set()),
    (r"^psych(?:e|o|i)", _R_PSYCH, "psych 心理/精神", set()),
    (r"^therm(?:al|o)", _R_THERM, "therm 热/温度", set()),
    (r"^morph(?:o|i|ic|ous)", _R_MORPH, "morph 形状/形态", set()),
    (r"^tele(?:com|gram|graph|path|phon|scop|vis)", _R_TELE, "tele 远距离", set()),
    (r"^[a-z]*(?:meter|metre)$", _R_METR, "meter / metr 测量/米", {"cemetery", "diameter"}),
    (r"^[a-z]*(?:scope|scopic)$", _R_SCOP, "scop 看/镜", set()),
    (r"^[a-z]*(?:cracy|crat|cratic)$", _R_CRAT, "crat / cracy 统治/阶层", {"crate", "crackdown", "lucrative"}),
    (r"^[a-z]*(?:archy|archist|archic|archical)$", _R_ARCH, "arch / archy 统治/首要", set()),
    (r"^semi(?:circle|colon|conductor|final|annual|aut)", _R_SEMI, "semi- 半", set()),
    (r"^omni[a-z]{3,}", _R_OMNI, "omni- 全/万物", set()),
    (r"^ortho(?:dox|ped)", _R_ISO, "ortho- 正确/端正", set()),
    (r"^iso(?:lat|mer|top)", _R_ISO, "iso- 相等", set()),
    (r"^eu(?:phem|phor|thanas)", _R_EU, "eu- 良好", set()),
    (r"^dys(?:funct|top)", _R_EU, "dys- 失调/不良", set()),
    (r"^(?:allud|allusi|collud|collusi|delud|delusi|elud|elusiv|illud|illusi|interlud|prelud)", _R_LUD, "lud / lus 玩耍/暗示/欺骗", set()),
    (r"^(?:afflict|conflict|inflict)", _R_FLICT, "flict 打击/冲突", set()),
    (r"^(?:affiliat|disaffiliat|filial)", _R_FILI, "fili 子女/附属", set()),
    (r"^(?:affix|prefix|suffix|transfix|infix|crucifix)", _R_FIX, "fix 固定/安插", set()),
    (r"^(?:mal(?:ad|ed|f|ic|ig|nu|pr|tr))", _R_MAL, "mal 坏/恶/不当", {"mallet", "mall", "malt"}),
    (r"^(?:bene(?:d|f|v)|benign)", _R_BEN, "ben 好/善/益", set()),
    (r"^(?:sub|ultramar)?marin", _R_MAR, "mar 海/海洋", {"marigold", "marry", "marriage", "marsh", "marshal"}),
    (r"^(?:sub)?urban", _R_URB, "urb 城市/郊区", set()),
    (r"^civil(?:i|iz)", _R_CIV, "civ 公民/城邦", set()),
    (r"^(?:clarif|clarity|declar)", _R_CLAR, "clar 清楚/明亮", set()),
    (r"^(?:immort|mort(?:al|gag|if)|postmort)", _R_MORT, "mort 死亡", set()),
    (r"^(?:surviv|reviv|vital|vitam|viab|vivid)", _R_VIV, "viv / vit 生命/存活", set()),
]

for _pat, _grp, _rlbl, _excl in _PHASE3_RAW_PATTERNS:
    ROOT_PATTERNS.append({
        "pattern": re.compile(_pat, re.I),
        "group": _grp,
        "root": _rlbl,
        "exclude": _excl,
    })


_CLEAN_CANONICAL_SET: set[str] = (
    set(XWD_GROUP_MAP.values())
    | {grp for grp, _ in EXACT_ROOT_DICT.values()}
    | {item["group"] for item in ROOT_PATTERNS}
    | CANONICAL_NUMBERED_ROOT_SET
    | CANONICAL_PREFIX_GROUP_SET
    | CANONICAL_SCENE_GROUP_SET
)

# ---------------------------------------------------------------------------
# 4. Verified PREFIX_RULES & strict PREFIX_EXCLUSIONS
# ---------------------------------------------------------------------------
PREFIX_RULES: list[dict[str, Any]] = [
    {"prefix": "trans", "group": _PFX_SPACE, "label": "trans- 跨越/转变"},
    {"prefix": "inter", "group": _PFX_SPACE, "label": "inter- 在…之间"},
    {"prefix": "under", "group": _PFX_SPACE, "label": "under- 在…下/不足"},
    {"prefix": "over", "group": _PFX_SPACE, "label": "over- 过度/在上"},
    {"prefix": "sub", "group": _PFX_SPACE, "label": "sub- 在下/次要"},
    {"prefix": "sup", "group": _PFX_SPACE, "label": "sup- 在下/支撑"},
    {"prefix": "out", "group": _PFX_SPACE, "label": "out- 向外/超过"},
    {"prefix": "dis", "group": _PFX_NEG, "label": "dis- 分离/否定"},
    {"prefix": "non", "group": _PFX_NEG, "label": "non- 非/不"},
    {"prefix": "mis", "group": _PFX_NEG, "label": "mis- 错误/不当"},
    {"prefix": "un", "group": _PFX_NEG, "label": "un- 否定/相反"},
    {"prefix": "pre", "group": _PFX_TIME, "label": "pre- 提前/在…前"},
    {"prefix": "pro", "group": _PFX_TIME, "label": "pro- 向前/赞成"},
    {"prefix": "re", "group": _PFX_TIME, "label": "re- 返回/再"},
    {"prefix": "de", "group": _PFX_SPACE, "label": "de- 向下/离开/去"},
    {"prefix": "ex", "group": _PFX_SPACE, "label": "ex- 向外/前任"},
    {"prefix": "con", "group": _PFX_CO, "label": "con- 共同/加强"},
    {"prefix": "com", "group": _PFX_CO, "label": "com- 共同/加强"},
    {"prefix": "cor", "group": _PFX_CO, "label": "cor- 共同/加强"},
    {"prefix": "col", "group": _PFX_CO, "label": "col- 共同/加强"},
    {"prefix": "in", "group": _PFX_NEG, "label": "in- 否定/向内"},
    {"prefix": "im", "group": _PFX_NEG, "label": "im- 否定/向内"},
    {"prefix": "ab", "group": _PFX_NEG, "label": "ab- 远离/脱离"},
    {"prefix": "ad", "group": _PFX_CO, "label": "ad- 趋向/加强"},
    {"prefix": "ac", "group": _PFX_CO, "label": "ac- 趋向/加强"},
    {"prefix": "di", "group": _PFX_NEG, "label": "di- 分开/否定"},
    {"prefix": "e", "group": _PFX_SPACE, "label": "e- 向外"},
]

# Explicit false-positive exclusion sets (MUST prevent bogus prefix matches!)
PREFIX_EXCLUSIONS: dict[str, set[str]] = {
    "re": {
        "rectification", "recorder", "rectify", "rectitude", "record",
        "real", "reality", "realize", "realm", "read", "ready", "reason",
        "recent", "recipe", "reckon", "reckless", "reconcile", "reconciliation",
        "reconciliatory", "reciprocal", "red", "reef", "reel", "region", "regional",
        "regime", "regiment", "regimental", "regular", "regulate", "regulation",
        "rehearsal", "rehearse", "reign", "reindeer", "rein", "rejoice",
        "relentless", "relevant", "relevance", "relic", "relish", "remedy",
        "remnant", "renaissance", "renown", "renowned", "rent", "repertoire",
        "reproach", "reptile", "republic", "reputable", "reputation", "repute",
        "rescue", "resemble", "resemblance", "rest", "restaurant", "restless",
        "retail", "retarded", "retina", "revenge", "revengeful", "reverence",
        "rhetoric", "rhythm", "redemption", "redundant", "redundancy", "referendum",
        "refuge", "refugee", "regret", "rely", "reliance", "religion", "religious",
        "reach", "realistic", "reasonable", "reasonably",
    },
    "de": {
        "decimal", "deadlock", "delicacy", "delicate", "deadline", "dead", "deaf",
        "deal", "dear", "death", "debate", "debt", "debris", "debut", "decade",
        "decadent", "decay", "deceive", "decent", "decide", "decision", "deck",
        "declare", "decline", "decorate", "decree", "dedicate", "dedication",
        "deep", "deer", "defeat", "defect", "defend", "defer", "deficiency",
        "deficit", "define", "definite", "degree", "deity", "delay", "delegate",
        "delete", "deliberate", "delicious", "delight", "deliver", "delta", "delude",
        "delusion", "demand", "demean", "democracy", "democrat", "democratic",
        "demolish", "demon", "demonstrate", "den", "dense", "density", "dental",
        "dentist", "deny", "department", "depend", "depict", "depiction", "deplore",
        "depth", "deputy", "derive", "desert", "deserve", "design", "desire", "desk",
        "desolate", "despair", "desperate", "despise", "despite", "dessert",
        "destination", "destine", "destined", "destiny", "destroy", "detail",
        "detect", "deter", "deterrent", "determine", "detriment", "detrimental",
        "develop", "device", "devil", "devise", "devoid", "devote", "devour",
        "dexterous", "denim", "dent", "devastate", "devastation", "devastating",
        "desirable", "deafen", "deepen",
    },
    "in": {
        "increase", "increasingly", "inaugurate", "inauguration", "indigenous",
        "inch", "income", "indeed", "index", "indicate", "indigo", "individual",
        "indulge", "indulgence", "indulgent", "industry", "industrial", "infant",
        "infantry", "infect", "infer", "inferior", "inflate", "influence",
        "influential", "inform", "information", "ingenious", "ingenuity",
        "ingredient", "inherit", "initial", "initially", "initiate", "initiative",
        "inject", "ink", "inn", "inner", "innocent", "innovate", "innuendo",
        "insect", "inside", "insight", "insist", "instant", "instead", "instinct",
        "institute", "instrument", "insult", "insurance", "insure", "intact",
        "integer", "integral", "integrity", "intellect", "intelligent", "intend",
        "intense", "intent", "interest", "interesting", "interfere", "interim",
        "interior", "internal", "international", "internet", "interpret",
        "interrogate", "interrogation", "interrupt", "interval", "intervene",
        "interview", "interviewee", "interviewer", "intimate", "intimidate",
        "intimidation", "intricacy", "intricate", "intrigue", "intrinsic",
        "intrinsically", "introduce", "introvert", "intuit", "intuitive", "invade",
        "invent", "invest", "investigate", "invite", "invoice", "inborn",
        "incumbent", "incur", "indict", "indictment", "inert", "inertia",
        "inflict", "infliction", "infringe", "infringement", "inherent", "inmate",
        "inquire", "insulate", "insulation", "insulator", "iron", "island",
        "issue", "item", "index", "indebted", "indignant", "indignation",
    },
    "im": {
        "image", "imagine", "imitate", "immediate", "immense", "immerse",
        "immigrant", "impact", "impair", "impart", "impede", "implement", "imply",
        "import", "important", "impose", "impress", "improve", "impulse", "impel",
        "imprint", "imminent", "immune", "imperial", "imperative", "impromptu",
    },
    "ab": {
        "abide", "abundant", "abundance", "able", "ability", "aboard", "about",
        "above", "abroad", "abrupt", "absurd", "absurdity", "abdomen", "abolish",
        "abort", "abortion", "abreast", "abbreviate", "abbreviation", "abyss",
        "abacus", "abbey", "abbot", "abridge", "abrogate", "absorb", "abuse",
    },
    "ad": {
        "add", "additional", "address", "adequate", "adult", "advance", "advantage",
        "adventure", "adverse", "adversary", "advertise", "advice", "advise",
        "advisable", "advocate", "adapt", "addict", "adept", "adhere", "adherence",
        "adjacent", "adjective", "adjust", "administer", "admire", "admit",
        "adolescent", "adolescence", "adopt", "adore", "adorn", "adrenaline",
    },
    "ac": {
        "academy", "accent", "accept", "access", "accident", "accommodate",
        "accomplish", "accord", "according", "accordingly", "account", "accumulate",
        "accurate", "accuse", "accustom", "ache", "achieve", "acid", "acknowledge",
        "acorn", "acoustic", "acquaint", "acquire", "acquisition", "acquit", "acre",
        "across", "act", "activate", "acupuncture", "acute",
    },
    "dis": {
        "disc", "disco", "disk", "dismay", "distance", "distant", "distinct",
        "distinguish", "distinguished", "district", "ditch", "disturb", "disease",
        "dish", "discipline", "disciple", "discourse", "dissertation", "dissipate",
        "distill", "distress", "distribute", "dispatch", "dispense", "disperse",
        "disaster", "discrepancy", "dismantle",
    },
    "di": {
        "diagram", "dial", "dialect", "dialogue", "diameter", "diamond", "diaper",
        "diary", "dice", "dictate", "dictionary", "die", "diet", "differ",
        "difficult", "dig", "digest", "digit", "digital", "dignity", "dilemma",
        "diligent", "dim", "dimension", "diminish", "dine", "dinner", "dinosaur",
        "dip", "diploma", "direct", "dirt", "dive", "diverse", "divert", "divide",
        "divine", "division", "dizzy", "ditch", "dioxide",
        "diesel", "dialog", "diagnostic", "diagnose", "diagnosis",
    },
    "e": {
        "each", "eager", "eagle", "ear", "early", "earn", "earth", "ease", "east",
        "easter", "easy", "eat", "echo", "economy", "edge", "edible", "edit",
        "editor", "editorial", "educate", "effect", "effort", "egg", "ego",
        "egoism", "egoist", "eight", "either", "elbow", "elder", "elect",
        "electric", "elegant", "element", "elephant", "elevator", "eleven",
        "elite", "else", "email", "embargo", "embark", "embassy", "embed",
        "embodiment", "embody", "embrace", "embroidery", "emerge", "emotion",
        "emphasis", "empire", "employ", "empty", "emulate", "emulation", "enable",
        "enactment", "end", "enemy", "energy", "engine", "engineering", "enjoy",
        "enlist", "enormous", "enough", "enquire", "ensue", "ensure", "entail",
        "enter", "entire", "entity", "entrust", "entry", "envelop", "envelope",
        "envious", "envisage", "envoy", "envy", "episode", "epoch", "equal",
        "equip", "era", "erase", "erect", "errand", "error", "escalate",
        "escalation", "escalator", "escape", "escort", "essay", "essence",
        "estate", "esteem", "esthetic", "estimate", "eternal", "ethnic",
        "etiquette", "euro", "even", "evening", "event", "ever", "every", "evil",
        "exact", "exam", "examine", "examinee", "examiner", "example", "excel",
        "except", "exchange", "excite", "excuse", "execute", "exempt", "exercise",
        "exert", "exhibit", "exile", "exist", "exit", "exotic", "expand", "expect",
        "expense", "expert", "expire", "explain", "explicit", "explode", "exploit",
        "explore", "export", "expose", "express", "extend", "extent", "extra",
        "extract", "extravagance", "extravagant", "extreme", "eye",
        "earthenware", "ending", "endless", "ethical", "ethics", "everlasting", "eyesight",
    },
    "ex": {
        "exact", "exam", "examine", "examinee", "examiner", "example", "excel",
        "except", "excerpt", "exercise", "exile", "exist", "exit", "exotic",
        "expert", "extra", "extravagance", "extravagant", "extreme", "exquisite",
    },
    "con": {
        "cone", "concept", "concern", "concert", "conclude", "concrete", "condemn",
        "condition", "condolence", "conduct", "confess", "confirm", "confuse",
        "congress", "connect", "conquer", "conscious", "consider", "consist",
        "consul", "consulate", "consult", "consume", "contact", "contain",
        "contagious", "content", "contest", "context", "continent", "continue",
        "contract", "contrary", "contrast", "control", "contrive", "convenient",
        "convert", "convey", "convict", "conviction", "convince", "consolidate",
    },
    "com": {
        "comb", "combat", "combine", "come", "comedy", "comfort", "comic", "comma",
        "command", "comment", "commerce", "commit", "committee", "commodity",
        "common", "commonwealth", "communicate", "community", "compact", "company",
        "compare", "compass", "compassion", "compassionate", "compete", "competent",
        "compile", "complain", "complacency", "complacent", "complete", "complex",
        "comply", "component", "compose", "compound", "comprehensive", "compress",
        "comprise", "compromise", "compute", "computer", "comrade",
        "commonsense", "communism", "communist",
    },
    "cor": {
        "coral", "cord", "core", "cork", "corn", "corner", "corps", "corpse",
        "correct", "corridor", "corrode", "corrupt", "corporal",
    },
    "col": {
        "cola", "cold", "collar", "colleague", "college", "colon", "colony",
        "color", "colour", "column",
    },
    "pre": {
        "preach", "precious", "precise", "predatory", "pregnant", "premier",
        "premise", "prepare", "present", "presently", "president", "press",
        "prestige", "prestigious", "presume", "pretend", "pretty", "prevail",
        "prevent", "previous", "prey", "prepare", "presence",
    },
    "pro": {
        "probable", "probe", "problem", "process", "proclaim", "produce", "product",
        "profane", "profession", "professor", "profile", "profit", "profound",
        "program", "progress", "project", "promise", "promote", "prompt", "prone",
        "pronoun", "pronounce", "proof", "propaganda", "propagate", "propagation",
        "propel", "proper", "properly", "property", "prophet", "proportion",
        "propose", "prose", "prosper", "prosperity", "prosperous", "protect",
        "protein", "protest", "protocol", "prototype", "proud", "prove", "provide",
        "province", "provoke", "proximate", "proximity",
        "probably", "proofread", "prophecy", "prophesy", "proton",
    },
    "sub": {
        "subject", "sublime", "submit", "suburb", "subtle", "subtlety", "subway",
        "subdue", "substance",
    },
    "sup": {
        "super", "superb", "superficial", "superior", "supper", "supply", "support",
        "suppose", "supreme",
    },
    "un": {
        "uncle", "under", "undergo", "understand", "undo", "uniform", "unify",
        "union", "unique", "unit", "unite", "unity", "universe", "university",
        "unless", "until", "unto", "unilateral", "underwear",
    },
    "pro_": set(),
    "out": {"outer", "outing"},
    "over": {"overt", "oven", "overall", "overalls"},
    "under": {"underneath"},
    "inter": {"interest", "interesting", "interim", "interior", "internal", "internet"},
    "trans": {"trance"},
    "non": {"none", "noon", "nonsense"},
    "mis": {"miss", "missed", "missile", "mission", "mist", "mister", "mistress", "misery", "miser", "miserable"},
}

# Remove helper dummy key if present
PREFIX_EXCLUSIONS.pop("pro_", None)

# Explicit false-positive exclusions for regex-based ROOT_PATTERNS
_ROOT_REGEX_EXCLUSIONS: set[str] = {
    "cardinal", "clamp", "cluster", "considerable", "flutter", "formidable",
    "fragrance", "logistics", "mindset", "mingle", "mint", "valve", "tentative",
    "advice", "advise", "advisable", "avid", "visa", "visit", "visitor",
    "visceral", "viscous", "dividend", "individual", "divide", "division",
    "subdivide", "curb", "curd", "cure", "curious", "curiosity", "curl",
    "curry", "curse", "curt", "curtain", "curve", "agenda", "agent", "agency",
    "emergency", "reagent", "very", "verbal", "verdict", "verify", "vermilion",
    "miser", "miserable", "misery", "mist", "mistake", "missile", "vomit",
    "summit", "mishap", "mischief", "mislead", "misconduct", "mismatch",
    "misprint", "misunderstand", "mistrust", "misuse", "fickle", "fictional",
    "fiction", "plea", "plead", "pleasant", "please", "pleasure", "pledge",
    "plenty", "plentiful", "besides", "inside", "outside", "side", "sideways",
    "ten", "tender", "tennis", "teen", "tiny", "tinsel", "tint", "tinkle",
    "tangle", "avocado", "vocabulary", "ferry", "fern", "ferret", "ferrous",
    "fervid", "fervent", "fervor", "fever", "find", "finding", "finger",
    "finery", "fluke", "flung", "flush", "flute", "fluff", "penny",
    "peninsula", "penal", "penalty", "penance", "penitent", "pencil", "penguin",
    "penthouse", "clam", "clammy", "porch", "pork", "porn", "porous", "portal",
    "pelican", "pellet", "pelvis", "pelt", "valley", "term", "terrible",
    "terribly", "terrify", "terror", "territory", "terrace", "terrain",
    "terrestrial", "card", "cardboard", "cardigan", "discard", "postcard",
    "placard", "down", "downward", "downtown", "downfall", "downright",
    "download", "during", "dusk", "dust", "lock", "locker", "locket", "medal",
    "meddle", "mine", "miner", "mineral", "mince", "nothing", "here", "heresy",
    "heretic", "hero", "heroic", "heroin", "herring", "mother", "moth", "log",
    "login", "logo", "clog", "flog", "slog", "scent", "crescent", "turban",
    "spicy", "spice", "coincide", "coincidence", "incident", "accidental",
    "acid", "lucid", "placid", "rancid", "sordid", "timid", "humid", "tent",
    "tenth", "authentic", "threat", "threaten", "retreat", "post", "postal",
    "poster", "postage", "abstain",
}


# ---------------------------------------------------------------------------
# 5. OCR typo fixes & unrecoverable garbage words in cet6_words_data.js
# ---------------------------------------------------------------------------
KNOWN_OCR_TYPO_FIXES: dict[str, str] = {
    # Reported in audit
    "aceerd": "accord",
    "acqtllre": "acquire",
    "comprlse": "comprise",
    "processton": "procession",
    "stlbmission": "submission",
    # Discovered via full scan of cet6_words_data.js & @verifier
    "aceept": "accept",
    "adventfeedvent": "advent",
    "ageressive": "aggressive",
    "avaii": "avail",
    "cceur": "occur",
    "citic": "critic",
    "concem": "concern",
    "conshitution": "constitution",
    "ebviously": "obviously",
    "epponent": "opponent",
    "erdict": "verdict",
    "fracti": "fraction",
    "genume": "genuine",
    "glamo": "glamour",
    "infomation": "information",
    "intemnittent": "intermittent",
    "interrogationi": "interrogation",
    "lmmense": "immense",
    "penslon": "pension",
    "peresive": "perceive",
    "portay": "portray",
    "preduce": "produce",
    "recerver": "receiver",
    "reinforee": "reinforce",
    "revlve": "revive",
    "serutiny": "scrutiny",
    "suc": "sue",
    "supamarket": "supermarket",
    "tlllderlie": "underlie",
    "transmisslon": "transmission",
    "valll": "vain",
    # Discovered via full ECDICT cross-check
    "hurdie": "hurdle",
    "neldao": "tornado",
    "prror": "prior",
    "ransact": "transact",
    "riple": "triple",
    "superusor": "supervisor",
    "ternper": "temper",
    "wearabaots": "whereabouts",
}

DROP_GARBAGE_WORDS: set[str] = {
    "cia",
    "cl",
    "cll",
    "co",
    "frm",
    "preble",
    "ra",
    "ret",
    "rivialtricycle",
    "sc",
    "st",
    "tlllld",
    "tloll",
    "tr",
    "trl",
    "trz",
}

# ---------------------------------------------------------------------------
# 6. Rigorous morphological / etymological fixes for all 6 missing cet6_polysemy words
# ---------------------------------------------------------------------------
POLYSEMY_ANALYSIS_FIXES: dict[str, dict[str, str]] = {
    "compromise": {
        "analysis": "com-(共同) + promise(承诺：pro-向前 + miss送/放) -> 双方共同作出承诺与让步 -> 妥协，折衷；引申为危及、损害（原则/安全等）。",
        "analysis_type": "构词",
        "root": "mit / miss 送/放/派/发",
        "group": _R_MIT,
    },
    "deduction": {
        "analysis": "de-(向下/减去) + duct(引导/拉) + -ion(名词后缀) -> 从总数中减去或由一般原理向下推出结论 -> 扣除，扣除额；演绎，推论。",
        "analysis_type": "构词",
        "root": "duc / duct 引导/带领/带来",
        "group": _R_DUC,
    },
    "plant": {
        "analysis": "源自拉丁语 planta（幼苗；脚掌），动词义为“将幼苗插入土中”。由“栽种/安置”引申为“安插、栽赃”及固定设立的“工厂/成套设备”。",
        "analysis_type": "词源",
        "root": "plant 种植/安置",
        "group": CANONICAL_SCENE_GROUPS.get("87", "【87. 场景专题 3：自然生态、地理环境与动植物】"),
    },
    "pool": {
        "analysis": "古英语 pōl（池塘、水潭），表示水汇聚之处。近代英语由“水池汇聚”引申为动词“汇集、共用（资源/资金）”，名词引申为“联营、共用库”。",
        "analysis_type": "引申",
        "root": "pool 汇聚/共用",
        "group": CANONICAL_SCENE_GROUPS.get("87", "【87. 场景专题 3：自然生态、地理环境与动植物】"),
    },
    "promise": {
        "analysis": "pro-(向前) + mise(送/放，源自拉丁语 mittere) -> 事先把话放出去 -> 承诺，诺言；引申为显露出某种迹象 -> 预示，有望。",
        "analysis_type": "构词",
        "root": "mit / miss 送/放/派/发",
        "group": _R_MIT,
    },
    "stage": {
        "analysis": "经古法语 estage（居所、楼层），源自拉丁语 stare（站立）+ -age -> 搭建供人站立展示的平台 -> 舞台；引申为“阶段”及动词“筹划、上演”。",
        "analysis_type": "词源",
        "root": "sta / stat / stit / sist 站立/确立/安置/固定",
        "group": _R_STA,
    },
}


# ---------------------------------------------------------------------------
# 7. Root / prefix matching helpers & resolve_group()
# ---------------------------------------------------------------------------
def _strip_group_root(group_label: str) -> str:
    """Turn '【01. cap / capt ... 抓/拿】' -> 'cap / capt ... 抓/拿'."""
    if not group_label:
        return ""
    if group_label == UNGROUPED_LABEL or group_label in CANONICAL_SCENE_GROUP_SET:
        return ""
    inner = group_label.strip("【】").strip()
    inner = re.sub(r"^\d+(?:\.\d+)?\.?\s*", "", inner)
    inner = re.sub(r"^前缀群：", "", inner)
    return inner.strip()


def match_root_pattern(word: str) -> tuple[str, str]:
    """Return (canonical_group, clean_root) if word matches exact dict or strict ROOT_PATTERNS."""
    w = (word or "").strip().lower()
    if not w or len(w) < 3:
        return "", ""
    if w in EXACT_ROOT_DICT:
        return EXACT_ROOT_DICT[w]
    if w in _ROOT_REGEX_EXCLUSIONS:
        return "", ""
    for item in ROOT_PATTERNS:
        excl = item.get("exclude")
        if excl and w in excl:
            continue
        if item["pattern"].search(w):
            return item["group"], item["root"]
    return "", ""


def inherit_group_from_base(
    word: str,
    base_word: str,
    base_group: str = "",
    base_root: str = "",
) -> tuple[str, str]:
    """
    Safely inherit canonical (group, root) from a verified derivation base word.
    Permitted:
      - Numbered CET-4 root families (01–80)
      - Verified prefix groups (81–84)
      - Clean canonical XWD / Phase-3 Greek-Latin root families
    Forbidden (returns ("", "")):
      - Scene topics (85–90)
      - UNGROUPED_LABEL ("【未归族 · 核心大纲词】")
      - Any raw / garbled OCR string
    """
    w = (word or "").strip().lower()
    bw = (base_word or "").strip().lower()
    if not w or not bw or w == bw:
        return "", ""
    bg = _ensure_brackets(base_group) if base_group else ""
    if not bg or bg == UNGROUPED_LABEL or bg in CANONICAL_SCENE_GROUP_SET:
        return "", ""
    if _GARBLE_BANNER_RE.search(bg):
        return "", ""

    # Only allow verified canonical groups (01–84 or clean XWD / Phase-3 root groups)
    clean_g = ""
    if (
        bg in CANONICAL_NUMBERED_ROOT_SET
        or bg in CANONICAL_PREFIX_GROUP_SET
        or bg in _CLEAN_CANONICAL_SET
    ):
        clean_g = bg
    else:
        mapped = map_xwd_group(bg, bw)
        if mapped and mapped != UNGROUPED_LABEL and mapped not in CANONICAL_SCENE_GROUP_SET:
            clean_g = mapped

    if not clean_g:
        return "", ""

    # Normalize root cleanly (strip any leading numbering & reject garbled hints)
    clean_r = _strip_group_root(clean_g)
    if base_root and not _GARBLE_BANNER_RE.search(base_root):
        cand_r = re.sub(r"^\d+(?:\.\d+)?\.?\s*", "", base_root.strip("【】").strip())
        if cand_r and len(cand_r) <= 48:
            clean_r = cand_r
    return clean_g, clean_r


def match_verified_prefix(word: str) -> tuple[str, str]:
    """Return (canonical_prefix_group, prefix_label) if word passes strict prefix & exclusion check."""
    w = (word or "").strip().lower()
    if not w or len(w) < 5:
        return "", ""
    for rule in PREFIX_RULES:
        pfx = rule["prefix"]
        if not w.startswith(pfx):
            continue
        if len(w) - len(pfx) < 3:
            continue
        if w in PREFIX_EXCLUSIONS.get(pfx, set()):
            continue
        # Require at least one vowel in the remaining stem so garbage stubs never match
        stem = w[len(pfx):]
        if not re.search(r"[aeiouy]", stem):
            continue
        return rule["group"], rule["label"]
    return "", ""


def resolve_group(
    word: str,
    c4_group: str = "",
    xwd_group: str = "",
    analysis: str = "",
    root_hint: str = "",
) -> tuple[str, str]:
    """
    Resolve (clean_group, clean_root) with strict priority:
      1. Numbered CET-4 root family (01–80)
      2. Canonical XWD root (disambiguated per word, ZERO raw OCR banners)
      3. Dictionary exact root / strict ROOT_PATTERNS
      4. Scene topic (85–90)
      5. Verified prefix group (81–84) with false-positive exclusions
      6. UNGROUPED_LABEL ("【未归族 · 核心大纲词】")
    """
    w = (word or "").strip().lower()
    c4g = _ensure_brackets(c4_group) if c4_group else ""

    # Special guard: reject known baseline/XWD banner misclassifications & pin curated roots
    _EXACT_GROUP_OVERRIDES = {
        "surge": (_R_REG, "reg / rig / surg 升起/直立"),
        "abandon": (
            CANONICAL_SCENE_GROUPS.get("90", "【90. 场景专题 6：动作触碰、物理力量与核心特质】"),
            "ban / bandon (宣告放逐/弃之不顾)",
        ),
        "fascinate": (UNGROUPED_LABEL, ""),
        "abbreviate": ("【brev / bri 短/简】", "ab-(强调) + brev(短) + -iate"),
        "abbreviation": ("【brev / bri 短/简】", "ab-(强调) + brev(短) + -iation"),
        "acquaint": (_PFX_CO, "ac-(强调) + quaint(知晓/熟悉)"),
        "adept": ("【apt / ept 适应/合适】", "ad-(去) + ept(apt 元音互换：合适/掌握)"),
        "curtail": ("【curt 短/截断】", "curt(短) + -ail"),
        "enquire": ("【quir / quest 寻求/询问】", "en-(向内/使) + quir(寻求) + -e"),
    }
    if w in _EXACT_GROUP_OVERRIDES:
        return _EXACT_GROUP_OVERRIDES[w]

    # 1. Numbered root family (01-80) from CET-4 baseline
    if c4g in CANONICAL_NUMBERED_ROOT_SET:
        return c4g, _strip_group_root(c4g)

    # 2. Canonical XWD root (mapped from raw banner or already clean canonical XWD label)
    mapped_xwd = map_xwd_group(xwd_group, w)
    if mapped_xwd and mapped_xwd != UNGROUPED_LABEL and mapped_xwd not in CANONICAL_PREFIX_GROUP_SET:
        if mapped_xwd not in CANONICAL_SCENE_GROUP_SET:
            return mapped_xwd, _strip_group_root(mapped_xwd)

    # Also check root_hint if it maps cleanly to a non-garbled canonical group
    if root_hint:
        mapped_hint = map_xwd_group(root_hint, w)
        if mapped_hint and mapped_hint != UNGROUPED_LABEL and mapped_hint not in CANONICAL_PREFIX_GROUP_SET:
            if mapped_hint not in CANONICAL_SCENE_GROUP_SET:
                return mapped_hint, _strip_group_root(mapped_hint)

    # 3. Dictionary exact root / strict regex root pattern
    dict_grp, dict_root = match_root_pattern(w)
    if dict_grp:
        return dict_grp, dict_root or _strip_group_root(dict_grp)

    # 4. Scene topic (85-90) from CET-4 baseline
    if c4g in CANONICAL_SCENE_GROUP_SET:
        return c4g, ""

    # 5. Verified prefix group (81-84) — only if word passes strict exclusions!
    pfx_grp, pfx_lbl = match_verified_prefix(w)
    if pfx_grp:
        return pfx_grp, pfx_lbl
    if c4g in CANONICAL_PREFIX_GROUP_SET:
        return c4g, _strip_group_root(c4g)

    # 6. Clean fallback bucket
    return UNGROUPED_LABEL, ""


__all__ = [
    "CANONICAL_CET4_ROOTS",
    "CANONICAL_NUMBERED_ROOT_SET",
    "CANONICAL_PREFIX_GROUPS",
    "CANONICAL_PREFIX_GROUP_SET",
    "CANONICAL_SCENE_GROUPS",
    "CANONICAL_SCENE_GROUP_SET",
    "DROP_GARBAGE_WORDS",
    "EXACT_ROOT_DICT",
    "KNOWN_OCR_TYPO_FIXES",
    "PHASE3_EXACT_ROOTS",
    "POLYSEMY_ANALYSIS_FIXES",
    "PREFIX_EXCLUSIONS",
    "PREFIX_RULES",
    "ROOT_PATTERNS",
    "UNGROUPED_LABEL",
    "XWD_GROUP_MAP",
    "inherit_group_from_base",
    "map_xwd_group",
    "match_root_pattern",
    "match_verified_prefix",
    "resolve_group",
]
