#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
CET-6 Dual-Layer Vocabulary Builder (scripts/build_cet6_pack.py)
Sources:
  - Layer B (Syllabus): d:\DownLoad\六级词汇大纲词.pdf (55 pages, vector-outlined, gray watermark removed)
  - Layer A (Curated):  d:\DownLoad\2023年6月刘晓艳向往的六级词汇.pdf (40 pages, 2-column, djky66 stripped)
                      + d:\DownLoad\词汇加练-1.pdf / 词汇加练-2-04.pdf (rules, examRefs, writingUpgrade)
  - Cross-alignment:    words_data.js (inherits clean phonetic, analysis, synonyms, antonyms, collocation, sentences)

OCR Engine:
  Windows built-in zh-Hans-CN (Windows.Media.Ocr) invoked via PowerShell 5.1 in batches.
  No Tesseract Chinese garbling! Raw OCR IPA is NOT blindly trusted when garbled;
  overlapping CET-4 words inherit verified IPA from words_data.js, and unverified IPAs
  are flagged in cet6_ocr_audit_report.json.

Outputs:
  - cet6_words_data.js (exports window.CET6_VOCABULARY_PACKS & window.CET6_RULES_DATA; NO localStorage IIFE)
  - cet6_phrases_data.js (exports window.CET6_PHRASES)
  - cet6_ocr_audit_report.json (metrics, typo fixes, unverified/flagged rows)
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pymupdf

WORKSPACE = Path(__file__).resolve().parent.parent
_SCRIPTS_DIR = WORKSPACE / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import canonical_roots as cr  # noqa: E402
import morpho_analyzer as ma  # noqa: E402

DOWNLOAD = Path(r"d:\DownLoad")
OUTLINE_PDF = DOWNLOAD / "六级词汇大纲词.pdf"
LXY_PDF = DOWNLOAD / "2023年6月刘晓艳向往的六级词汇.pdf"
XWD_PDF = DOWNLOAD / "2022年四六级高频词根及词汇.pdf.pdf"
WORDS_JS = WORKSPACE / "words_data.js"
OUT_JS = WORKSPACE / "cet6_words_data.js"
OUT_PHRASES_JS = WORKSPACE / "cet6_phrases_data.js"
OUT_REPORT = WORKSPACE / "cet6_ocr_audit_report.json"

PS1_SCRIPT = r"""param([string]$ListFile)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Globalization, ContentType=WindowsRuntime]

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    return $netTask.Result
}

$lang = [Windows.Globalization.Language]::new('zh-Hans-CN')
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)

$paths = Get-Content -Path $ListFile -Encoding UTF8 | Where-Object { $_.Trim().Length -gt 0 }
$results = @()
foreach ($p in $paths) {
    $pStr = [string]$p
    $full = (Resolve-Path $pStr).Path
    $file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($full)) ([Windows.Storage.StorageFile])
    $stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bmp = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $res = Await ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
    $stream.Dispose()
    $lines = @()
    foreach ($ln in $res.Lines) {
        $minY = 999999
        $minX = 999999
        foreach ($w in $ln.Words) {
            if ($w.BoundingRect.Y -lt $minY) { $minY = $w.BoundingRect.Y }
            if ($w.BoundingRect.X -lt $minX) { $minX = $w.BoundingRect.X }
        }
        $lines += [PSCustomObject]@{
            text = $ln.Text
            x = [math]::Round($minX, 1)
            y = [math]::Round($minY, 1)
        }
    }
    $results += [PSCustomObject]@{ path = $pStr; lines = $lines }
}
$results | ConvertTo-Json -Depth 5 -Compress
"""

# Known OCR word/POS fixes & Layer A typo corrections
KNOWN_WORD_FIXES: dict[str, str] = {
    "corelate": "correlate",
    "corelated": "correlated",
    "compulsary": "compulsory",
    "reversable": "reversible",
    "absurdlty": "absurdity",
    "abbreviatlon": "abbreviation",
    "adheslve": "adhesive",
    "afflllate": "affiliate",
    "afflliation": "affiliation",
    "aggresive": "aggressive",
    "accomodate": "accommodate",
    "accomodation": "accommodation",
    "occurr": "occur",
    "occurence": "occurrence",
    "benefical": "beneficial",
    "consclous": "conscious",
    "conscence": "conscience",
    "definltely": "definitely",
    "embarass": "embarrass",
    "exaggerate": "exaggerate",
    "goverment": "government",
    "independant": "independent",
    "neccessary": "necessary",
    "priviledge": "privilege",
    "recieve": "receive",
    "seperate": "separate",
    "sucessful": "successful",
    "untll": "until",
    "ort": "fort",
    "maniplulate": "manipulate",
    "reservior": "reservoir",
    **cr.KNOWN_OCR_TYPO_FIXES,
}

XWD_STOP_WORDS = {
    "djky", "unit", "page", "part", "new", "from", "pl", "us", "uk", "en", "vs",
    "by", "of", "to", "in", "on", "at", "with", "for", "and", "or", "adj", "adv",
    "vt", "vi", "prep", "conj", "int", "num", "pron", "also", "sth", "sb", "see",
    "syn", "ant", "cf", "eng", "gime", "note", "tips",
}

XWD_IPA_OVERRIDES = {
    "vertical": "/ˈvɜːtɪkl/",
}

XWD_POS_OVERRIDES = {
    "advisable": "adj.",
    "intellect": "n.",
    "tense": "n./v./adj.",
}

OUTLINE_MEANING_FALLBACKS = {
    "compromise": ("n./vi./vt.", "妥协，折衷；危害，危及，放弃（原则等）"),
    "congregate": ("vi./vt.", "聚集，集合"),
    "deduction": ("n.", "扣除，扣除额；演绎，推论"),
    "impart": ("vt.", "给予，传递，传授，告知"),
    "plant": ("n./vt.", "植物；工厂；栽赃，安插，种植"),
    "pool": ("n./vt.", "池塘；联营；汇集，共用"),
    "abide": ("vi./vt.", "遵守（abide by）；容忍，忍受"),
    "proclaim": ("vt.", "宣告，宣布；声明，表明"),
    "vertical": ("adj./n.", "垂直的，竖的；垂线"),
    "advisable": ("adj.", "明智的，可取的"),
    "fort": ("n.", "堡垒，要塞"),
    "act": ("v./n.", "表演；举动；起作用；做；行为，法令，一幕"),
    "reservoir": ("n.", "水库，蓄水池"),
    "fertile": ("adj.", "肥沃的，富饶的；多产的；（创造力）丰富的"),
    "deduct": ("vt.", "扣除；演绎，推理"),
    "manipulate": ("vt.", "操作，控制，影响；（熟练地）使用"),
    "parallel": ("adj./n./vt.", "平行的；类似的；平行线；与……相似"),
    "ultimate": ("adj./n.", "极端的，最大的，最终的；终极，极限"),
    "worthwhile": ("adj.", "值得（做）的"),
    "preferable": ("adj.", "更可取的，更好的"),
}

BAD_HEADWORD_DROP = {
    "oilspicllotls", "djky", "djky66", "ran", "spo", "rt", "sh", "ph", "ch",
    *cr.DROP_GARBAGE_WORDS,
}

POS_TOKEN_FIXES = [
    (r"(?<=\s)a\s*砌\s*\.?", "adj."),
    (r"(?<=\s)a\s*dj\s*\.?(?=\s|$|[；;，,])", "adj."),
    (r"(?<=\s)a\s*dv\s*\.?(?=\s|$|[；;，,])", "adv."),
    (r"(?<=\s)v\s*t\s*\.?(?=\s|$|/|；|;)", "vt."),
    (r"(?<=\s)v\s*i\s*\.?(?=\s|$|/|；|;)", "vi."),
    (r"[冂门问内][\.．、,，]?(?=\s|$|[^\u4e00-\u9fa5])", "n."),
    (r"呶\s*[\.．]?", "adj."),
    (r"呐\s*[\.．]?", "n."),
    (r"\b11\.", "n."),
    (r"(?<=\s)n\s*[,，．]\s*", "n. "),
]

NOISE_PATTERNS = [
    re.compile(r"微\s*信\s*公\s*众\s*号\s*[:：]?\s*dj\s*ky\s*66", re.I),
    re.compile(r"微\s*信\s*公\s*众\s*号\s*[:：]?", re.I),
    re.compile(r"dj\s*ky\s*66", re.I),
    re.compile(r"[（\(]?\s*顶\s*尖\s*考\s*研\s*祝\s*您\s*上\s*岸\s*[）\)]?"),
    re.compile(r"顶\s*尖\s*考\s*研"),
    re.compile(r"启\s*航\s*教\s*育"),
    re.compile(r"六\s*级\s*大\s*纲\s*词\s*汇"),
    re.compile(r"祝\s*您\s*上\s*岸"),
    re.compile(r"考\s*研"),
]

# Valid CET-6 academic polysemy / unexpected words
CET6_UNEXPECTED_WORDS = {
    "appreciate": ("升值；赏识；充分意识到", "vt."),
    "accommodate": ("适应；迎合；容纳；调解", "vt."),
    "faculty": ("全体教员；院系；天赋能力", "n."),
    "discipline": ("学科；自律；纪律；惩罚", "n./vt."),
    "address": ("致辞；演讲；处理解决；称呼", "vt./n."),
    "resume": ("恢复，重新开始", "vt./vi."),
    "deduction": ("扣除额；推论，演绎", "n."),
    "conceive": ("构想，设想；怀孕", "vt./vi."),
    "compromise": ("危害，危及；妥协", "vt./vi."),
    "exploit": ("剥削；开发利用；英勇事迹", "vt./n."),
    "harbor": ("怀有（想法/怨恨）；庇护；港口", "vt./n."),
    "observe": ("遵守（规则）；庆祝；观察", "vt."),
    "register": ("登记；流露出（情感）；意识到", "vt./vi."),
    "strike": ("突然想到；侵袭；罢工；打动", "vt./vi."),
    "subject": ("易受……的；使遭受；学科", "adj./vt./n."),
    "suspend": ("暂停；停职；悬挂", "vt."),
    "credit": ("学分；赞誉；把……归功于", "n./vt."),
    "minute": ("微小的；详尽的", "adj."),
    "present": ("呈现；出席；礼物", "vt./adj./n."),
    "digest": ("消化；领会理解；文摘", "vt./n."),
    "engage": ("参与；吸引；雇用；订婚", "vt./vi."),
    "deliver": ("发表（演讲）；兑现；接生", "vt."),
    "assume": ("承担（责任）；假定；呈现", "vt."),
    "check": ("抑制，阻止；检查", "vt."),
    "court": ("招致（危险）；追求；法院", "vt./n."),
    "entertain": ("怀有（想法）；招待", "vt."),
    "feature": ("以……为特色；专题报道", "vt./n."),
    "novel": ("新颖的；长篇小说", "adj./n."),
    "plant": ("工厂；栽赃；植物", "n./vt."),
    "pool": ("汇集，共用；池塘", "vt./n."),
    "project": ("预计，投射；项目", "vt./n."),
    "promise": ("预示，有望；承诺", "vt./n."),
    "raw": ("未加工的；生硬的；原始的", "adj."),
    "sound": ("合理的，健全的；声音", "adj./n."),
    "spare": ("饶恕，免去；备用的；抽出", "vt./adj."),
    "stage": ("筹划，上演；阶段", "vt./n."),
    "stamp": ("消除；打上烙印；邮票", "vt./n."),
    "stem": ("阻止；源自（stem from）", "vt./vi."),
    "strain": ("拉伤；重负；品系", "n./vt."),
    "tender": ("脆弱的；投标；温柔的", "adj./vt."),
    "yield": ("屈服；产生收益；产量", "vi./vt./n."),
}

# Curated Layer A CET-6 high-frequency enhancements from 词汇加练-1 & 词汇加练-2-04
LAYER_A_CURATED: dict[str, dict[str, Any]] = {
    "accommodate": {
        "pos": "vt.",
        "meaning": "容纳；为……提供住宿；适应，迎合；调解",
        "root": "ac-(强调) + com-(共同) + mod(模式/尺度) + -ate",
        "stressSyllables": "ac·COM·mo·date",
        "mnemonic_type": "构词",
        "analysis": "ac-（强调）+ com-（共同）+ mod（尺度/合适，同 moderate/modify）+ -ate（动词后缀）→ 一再调整到大家共同合适的尺度 → 适应；迎合；容纳。",
        "derivatives": ["accommodation n. 住宿；适应", "accommodating adj. 乐于助人的"],
        "examRefs": [
            {"year": "2014.12", "sentence": "They can _______ students with special needs.", "answer": "accommodate", "pos": "vt."},
            {"year": "2020.12", "sentence": "Consider my coffee table. It increases in size to _______ guests.", "answer": "accommodate", "pos": "vt."},
        ],
        "freq": 3,
        "isUnexpected": True,
        "register": "formal",
    },
    "accelerate": {
        "pos": "vt./vi.",
        "meaning": "加速，促进，加快",
        "root": "ac-(强调) + celer(快) + -ate",
        "stressSyllables": "ac·CEL·er·ate",
        "mnemonic_type": "构词",
        "analysis": "ac-（双写辅音表强调）+ celer（速度/快，联想 celebrity 迅速出名）+ -ate → 一再变快 → 加速，促进。",
        "derivatives": ["acceleration n. 加速", "accelerator n. 加速器", "decelerate v. 减速"],
        "freq": 3,
    },
    "acquaint": {
        "pos": "vt.",
        "meaning": "使熟悉，使了解",
        "root": "ac-(强调) + quaint(知晓/熟悉)",
        "stressSyllables": "ac·QUAINT",
        "mnemonic_type": "构词",
        "analysis": "ac-（+c/q/k 表动作强调）+ quaint（知晓）→ 让对方彻底知晓 → 使熟悉，使了解（be acquainted with）。",
        "derivatives": ["acquaintance n. 熟人；了解"],
        "freq": 4,
    },
    "adapt": {
        "pos": "vt./vi.",
        "meaning": "适应（adapt to）；改编，改造",
        "root": "ad-(去/强调) + apt(合适的)",
        "stressSyllables": "a·DAPT",
        "mnemonic_type": "构词",
        "analysis": "ad-（趋向/强调）+ apt（合适的）→ 使变得合适 → 适应；改编。",
        "confusables": ["adept", "adopt", "adjust"],
        "derivatives": ["adaptation n. 适应；改编本", "adapter n. 适配器"],
        "freq": 3,
    },
    "adept": {
        "pos": "adj.",
        "meaning": "熟练的，擅长的，精通的",
        "root": "ad-(去) + ept(apt 元音互换：合适/掌握)",
        "stressSyllables": "a·DEPT",
        "mnemonic_type": "构词",
        "analysis": "ad- + ept（由 apt 元音互换 a↔e）→ 已经掌握妥帖 → 熟练的，擅长的（be adept at/in）。",
        "confusables": ["adapt", "adopt", "adjust"],
        "freq": 2,
    },
    "adopt": {
        "pos": "vt.",
        "meaning": "采用，采纳；收养，领养",
        "root": "ad-(去) + opt(选择)",
        "stressSyllables": "a·DOPT",
        "mnemonic_type": "构词",
        "analysis": "ad-（趋向）+ opt（选择，同 option/optional）→ 选择并接纳 → 采用；收养。",
        "confusables": ["adapt", "adept", "adjust"],
        "derivatives": ["adoption n. 采用；收养", "adoptive adj. 收养关系的"],
        "freq": 6,
    },
    "adjust": {
        "pos": "vt./vi.",
        "meaning": "调整，调节；适应（adjust to）",
        "root": "ad-(去) + just(正确/恰当)",
        "stressSyllables": "ad·JUST",
        "mnemonic_type": "构词",
        "analysis": "ad-（强调）+ just（恰当/公正，ad-+j 不双写）→ 使变得恰当 → 调整；适应。",
        "confusables": ["adapt", "adept", "adopt"],
        "derivatives": ["adjustment n. 调整", "adjustable adj. 可调节的"],
        "freq": 6,
    },
    "adhere": {
        "pos": "vi.",
        "meaning": "黏附，附着；遵守，坚持（adhere to）",
        "root": "ad-(去/强调) + her(黏着)",
        "stressSyllables": "ad·HERE",
        "mnemonic_type": "构词",
        "analysis": "ad-（+h 不双写表强调）+ her/hes（黏着，同 cohere/hesitate）→ 紧紧黏附在……上 → 黏附；遵守。",
        "derivatives": ["adherence n. 遵守；黏附", "adhesive adj./n. 黏性的；黏合剂"],
        "freq": 7,
    },
    "appreciate": {
        "pos": "vt.",
        "meaning": "欣赏，赏识；感激；充分意识到；升值",
        "root": "ap-(强调) + preci(价格/价值) + -ate",
        "stressSyllables": "ap·PRE·ci·ate",
        "mnemonic_type": "构词",
        "analysis": "ap-（双写辅音表强调）+ preci（价值，同 price/precious）+ -ate → 充分认识到价值 → 欣赏；感激；升值。",
        "isUnexpected": True,
        "derivatives": ["appreciation n. 欣赏；升值；感激", "appreciative adj. 感激的"],
        "freq": 1,
    },
    "diminish": {
        "pos": "vt./vi.",
        "meaning": "减小，减弱，降低（正式用语）",
        "root": "di-(分开) + mini(小) + -sh(动词后缀)",
        "stressSyllables": "di·MIN·ish",
        "mnemonic_type": "构词",
        "analysis": "di-（分开/使分散）+ mini（小，同 minimum/minor）+ -sh（动词后缀）→ 使越分越小 → 减小，减弱。",
        "writingUpgrade": "reduce → diminish / curtail",
        "register": "formal",
        "paraphraseGroup": "reduce",
        "examRefs": [
            {"year": "2016.6", "sentence": "Self-control problems will _______ as one grows up.", "answer": "diminish", "pos": "vi."},
        ],
        "freq": 5,
    },
    "curtail": {
        "pos": "vt.",
        "meaning": "削减，缩减，限制（正式用语）",
        "root": "curt(短) + -ail",
        "stressSyllables": "cur·TAIL",
        "mnemonic_type": "构词",
        "analysis": "curt（短，同 short/curt 简短的）+ -ail → 截短 → 削减开支、限制权利。",
        "writingUpgrade": "cut/reduce → curtail",
        "register": "formal",
        "paraphraseGroup": "reduce",
        "freq": 4,
    },
    "utilize": {
        "pos": "vt.",
        "meaning": "利用，使用（正式书面语）",
        "root": "ut/us(使用) + -il + -ize(使)",
        "stressSyllables": "U·ti·lize",
        "mnemonic_type": "构词",
        "analysis": "ut/us（使用，同 use/utility/usage）+ -ilize → 有效加以利用（作文替换 use 的高分升级词）。",
        "writingUpgrade": "use → utilize / harness",
        "register": "formal",
        "paraphraseGroup": "use",
        "derivatives": ["utilization n. 利用率", "utility n. 效用；公用事业"],
        "freq": 5,
    },
    "abbreviate": {
        "pos": "vt.",
        "meaning": "缩写，缩短",
        "root": "ab-(强调) + brev(短) + -iate",
        "stressSyllables": "ab·BRE·vi·ate",
        "mnemonic_type": "构词",
        "analysis": "ab-（双写辅音表强调）+ brev（短，同 brief）+ -iate → 一再缩短 → 缩写。",
        "derivatives": ["abbreviation n. 缩写词"],
    },
    "accomplish": {
        "pos": "vt.",
        "meaning": "完成，实现，达成",
        "root": "ac-(强调) + compl(填满) + -ish",
        "stressSyllables": "ac·COM·plish",
        "mnemonic_type": "构词",
        "analysis": "ac-（强调）+ compl（满，同 complete）+ -ish → 彻底填满完成 → 达成。",
        "writingUpgrade": "finish/do → accomplish",
        "register": "formal",
        "derivatives": ["accomplishment n. 成就"],
    },
    "address": {
        "pos": "vt./n.",
        "meaning": "处理，解决；致辞，演讲；地址",
        "root": "ad-(去/强调) + dress(直接/排列)",
        "stressSyllables": "ad·DRESS",
        "mnemonic_type": "构词",
        "analysis": "ad-（双写辅音表强调）+ dress（引申为直面/指向）→ 直面问题 → 处理解决；向听众直面发言 → 致辞。",
        "isUnexpected": True,
        "writingUpgrade": "solve → address / tackle",
        "register": "formal",
    },
    "correlate": {
        "pos": "vt./vi.",
        "meaning": "使相关联；相互关联",
        "root": "cor-(共同) + relat(带来/关联) + -e",
        "stressSyllables": "COR·re·late",
        "mnemonic_type": "构词",
        "analysis": "cor-（com- 在 r 前双写，表共同）+ relate（关联）→ 彼此产生关联 → 相关联。",
        "derivatives": ["correlation n. 相关性"],
    },
    "compulsory": {
        "pos": "adj.",
        "meaning": "强制性的，义务的，必修的",
        "root": "com-(共同) + puls(推) + -ory",
        "stressSyllables": "com·PUL·so·ry",
        "mnemonic_type": "构词",
        "analysis": "com-（强调）+ puls（推动，同 compel/pulse）+ -ory（形容词后缀）→ 被外力强推着去做的 → 强制的；必修的。",
    },
    "reversible": {
        "pos": "adj.",
        "meaning": "可逆的，可撤销的；可双面穿的",
        "root": "re-(回) + vers(转) + -ible(可……的)",
        "stressSyllables": "re·VER·si·ble",
        "mnemonic_type": "构词",
        "analysis": "re-（反向）+ vers（旋转，同 reverse）+ -ible（能……的）→ 能转回去的 → 可逆的。",
        "derivatives": ["irreversible adj. 不可逆转的"],
    },
    "acquire": {
        "pos": "vt.",
        "meaning": "获得，取得；习得（知识/技能）",
        "root": "ac-(强调) + quir(寻求) + -e",
        "stressSyllables": "ac·QUIRE",
        "mnemonic_type": "构词",
        "analysis": "ac-（强调）+ quir（寻求，同 quest/query）+ -e → 一再寻求最终得到 → 获得；习得。",
        "confusables": ["require", "enquire", "inquire"],
        "derivatives": ["acquisition n. 习得；收购"],
    },
    "require": {
        "pos": "vt.",
        "meaning": "需要，要求，规定",
        "root": "re-(一再) + quir(寻求) + -e",
        "stressSyllables": "re·QUIRE",
        "mnemonic_type": "构词",
        "analysis": "re-（一再）+ quir（寻求）+ -e → 一再寻求索取 → 需要；要求。",
        "confusables": ["acquire", "enquire", "inquire"],
    },
    "inquire": {
        "pos": "vt./vi.",
        "meaning": "询问，打听；调查（inquire into）",
        "root": "in-(向内) + quir(寻求) + -e",
        "stressSyllables": "in·QUIRE",
        "mnemonic_type": "构词",
        "analysis": "in-（深入）+ quir（寻求）+ -e → 深入查寻 → 询问；调查。",
        "confusables": ["acquire", "require", "enquire"],
    },
    "enquire": {
        "pos": "vt./vi.",
        "meaning": "询问，打听（多用于英式）",
        "root": "en-(向内/使) + quir(寻求) + -e",
        "stressSyllables": "en·QUIRE",
        "mnemonic_type": "构词",
        "analysis": "en-（同 in-）+ quir（寻求）+ -e → 询问，打听（英式拼写变体）。",
        "confusables": ["acquire", "require", "inquire"],
    },
    "restrict": {
        "pos": "vt.",
        "meaning": "限制，约束（范围/数量）",
        "root": "re-(回) + strict(拉紧)",
        "stressSyllables": "re·STRICT",
        "mnemonic_type": "构词",
        "analysis": "re-（拉回）+ strict（拉紧，同 strict 严格的）→ 拉紧边界不让越出 → 限制。",
        "confusables": ["restrain", "constrict", "constrain"],
    },
    "restrain": {
        "pos": "vt.",
        "meaning": "抑制，克制（情绪/行为）",
        "root": "re-(回) + strain(拉紧)",
        "stressSyllables": "re·STRAIN",
        "mnemonic_type": "构词",
        "analysis": "re-（拉回）+ strain（拉紧/张力）→ 把情绪或冲动拉住 → 抑制，克制。",
        "confusables": ["restrict", "constrict", "constrain"],
    },
    "constrict": {
        "pos": "vt.",
        "meaning": "压缩，收紧，收缩（物理/血管）",
        "root": "con-(共同) + strict(拉紧)",
        "stressSyllables": "con·STRICT",
        "mnemonic_type": "构词",
        "analysis": "con-（向中心聚拢）+ strict（拉紧）→ 往中间收紧 → 收缩，压缩。",
        "confusables": ["restrict", "restrain", "constrain"],
    },
    "constrain": {
        "pos": "vt.",
        "meaning": "强迫，束缚，限制（行动自由）",
        "root": "con-(共同) + strain(拉紧)",
        "stressSyllables": "con·STRAIN",
        "mnemonic_type": "构词",
        "analysis": "con-（强调）+ strain（拉紧）→ 紧绑住迫使就范 → 强迫，束缚。",
        "confusables": ["restrict", "restrain", "constrict"],
    },
    "employer": {"pos": "n.", "meaning": "雇主，老板", "confusables": ["employee"], "analysis": "employ（雇用）+ -er（施动者）→ 雇主。"},
    "employee": {"pos": "n.", "meaning": "雇员，员工", "confusables": ["employer"], "analysis": "employ（雇用）+ -ee（受动者）→ 雇员。"},
    "interviewer": {"pos": "n.", "meaning": "面试官，采访者", "confusables": ["interviewee"], "analysis": "interview + -er（施动者）→ 面试官。"},
    "interviewee": {"pos": "n.", "meaning": "被面试者，受访者", "confusables": ["interviewer"], "analysis": "interview + -ee（受动者）→ 应聘者/受访者。"},
    "trainer": {"pos": "n.", "meaning": "教练，培训师", "confusables": ["trainee"], "analysis": "train + -er（施动者）→ 教练，培训师。"},
    "trainee": {"pos": "n.", "meaning": "受训者，实习生", "confusables": ["trainer"], "analysis": "train + -ee（受动者）→ 受训者。"},
    "examiner": {"pos": "n.", "meaning": "主考人，考官", "confusables": ["examinee"], "analysis": "examine + -er（施动者）→ 主考官。"},
    "examinee": {"pos": "n.", "meaning": "应试者，考生", "confusables": ["examiner"], "analysis": "examine + -ee（受动者）→ 考生。"},
    "abroad": {"pos": "adv.", "meaning": "在国外，到海外", "confusables": ["aboard"], "examRefs": [{"year": "CET-6", "sentence": "Mary has never been _______ a ship.", "answer": "aboard", "pos": "prep."}]},
    "aboard": {"pos": "adv./prep.", "meaning": "在船/飞机/车上；上船", "confusables": ["abroad"], "examRefs": [{"year": "CET-6", "sentence": "Mary has never been _______ a ship.", "answer": "aboard", "pos": "prep."}]},
}


def load_cet4_words() -> dict[str, dict[str, Any]]:
    raw = WORDS_JS.read_text(encoding="utf-8")
    c_marker = "WORDS_DATA_COMPACT = "
    c_idx = raw.find(c_marker)
    if c_idx >= 0:
        payload, _ = json.JSONDecoder().raw_decode(raw, c_idx + len(c_marker))
        defaults = payload.get("defaults") or {}
        parts = payload.get("parts") or []
        groups = payload.get("groups") or []
        roots = payload.get("roots") or []
        items = []
        for src in payload["words"]:
            obj = {k: (list(v) if isinstance(v, list) else v) for k, v in defaults.items()}
            obj.update(src)
            if isinstance(obj.get("part"), int):
                obj["part"] = parts[obj["part"]]
            if isinstance(obj.get("group"), int):
                obj["group"] = groups[obj["group"]]
            if isinstance(obj.get("root"), int):
                obj["root"] = roots[obj["root"]]
            items.append(obj)
    else:
        marker = "WORDS_DATA = "
        idx = raw.find(marker)
        if idx < 0:
            raise RuntimeError("Cannot find WORDS_DATA in words_data.js")
        arr_start = raw.find("[", idx)
        # Find matching end before the next top-level assignment / EOF
        end_marker = "\n];"
        arr_end = raw.find(end_marker, arr_start)
        if arr_end < 0:
            arr_end = raw.rfind("]") - 1
        arr_text = raw[arr_start : arr_end + 2]
        items = json.loads(arr_text)
    out: dict[str, dict[str, Any]] = {}
    for it in items:
        w = str(it.get("word", "")).strip()
        if w:
            out[w.lower()] = it
    return out


def run_win_ocr_batch(png_paths: list[Path], batch_size: int = 12) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    with tempfile.TemporaryDirectory() as td:
        ps1 = Path(td) / "win_ocr_batch.ps1"
        ps1.write_text(PS1_SCRIPT, encoding="utf-8-sig")
        for i in range(0, len(png_paths), batch_size):
            batch = png_paths[i : i + batch_size]
            lf = Path(td) / f"batch_{i}.txt"
            lf.write_text("\n".join(str(p) for p in batch), encoding="utf-8-sig")
            proc = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(ps1),
                    "-ListFile",
                    str(lf),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if proc.returncode != 0:
                print(f"[WARN] OCR batch {i} stderr: {proc.stderr[:300]}", file=sys.stderr)
                continue
            txt = proc.stdout.strip()
            if not txt:
                continue
            # Find JSON start
            jstart = min([p for p in (txt.find("["), txt.find("{")) if p >= 0], default=-1)
            if jstart < 0:
                continue
            parsed = json.loads(txt[jstart:])
            if isinstance(parsed, dict):
                parsed = [parsed]
            for item in parsed:
                kp = item["path"]
                if isinstance(kp, dict):
                    kp = kp.get("value", "")
                out[str(kp)] = item.get("lines") or []
            print(f"  OCR batch {i + 1}-{i + len(batch)}/{len(png_paths)} done", flush=True)
    return out


def strip_noise(text: str) -> str:
    t = text.replace("／", "/").replace("ｉ", "i").replace("司根", "词根").replace("i 词根", "词根").replace("i词根", "词根")
    # Collapse spaces between CJK characters introduced by Windows OCR
    t = re.sub(r"(?<=[\u4e00-\u9fa5，。；：、（）《》])\s+(?=[\u4e00-\u9fa5，。；：、（）《》])", "", t)
    t = re.sub(r"(?<=[\u4e00-\u9fa5])\s+(?=[，。；：、（）])", "", t)
    t = re.sub(r"(?<=[，。；：、（）])\s+(?=[\u4e00-\u9fa5])", "", t)
    for pat in NOISE_PATTERNS:
        t = pat.sub("", t)
    for pat, repl in POS_TOKEN_FIXES:
        t = re.sub(pat, repl, t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def normalize_headword(w: str) -> str:
    w = w.strip().lower()
    w = w.strip(".,;:()[]{}\"'`—–-")
    w = re.sub(r"\s+", "", w)
    w = KNOWN_WORD_FIXES.get(w, w)
    return w


def is_valid_headword(w: str) -> bool:
    if not w or len(w) < 2 or len(w) > 28:
        return False
    return bool(re.fullmatch(r"[a-z]+(?:-[a-z]+)*", w))


def parse_outline_lines(lines: list[dict[str, Any]], page_num: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    entries: list[dict[str, Any]] = []
    flagged: list[dict[str, Any]] = []
    # Sort lines top-to-bottom
    sorted_lines = sorted(lines, key=lambda l: (float(l.get("y", 0)), float(l.get("x", 0))))
    current: dict[str, Any] | None = None

    for ln in sorted_lines:
        raw = str(ln.get("text", "")).strip()
        if not raw or re.fullmatch(r"\d{1,3}", raw):
            continue
        if "六 级 大 纲" in raw or "六级大纲" in raw:
            continue

        cleaned = strip_noise(raw)
        if not cleaned:
            continue

        # Typical line: "abbreviation /.../ 缩略词，缩写形式，缩写 n."
        # Also tolerate OCR missing leading slash or space inside headword ("a bsurdity /.../")
        m = re.match(r"^([A-Za-z][A-Za-z\- ]{1,30}?)\s*/([^/]{1,65})/\s*(.*)$", cleaned)
        if not m:
            # Fallback: headword + slash (unclosed) + CJK meaning
            m2 = re.match(r"^([A-Za-z][A-Za-z\-]{1,26})\s*/([^/\u4e00-\u9fa5]{1,40})\s*([\u4e00-\u9fa5].*)$", cleaned)
            if m2:
                m = m2
        if not m:
            # Fallback: headword + CJK directly (rare OCR slash drop)
            m3 = re.match(r"^([A-Za-z][A-Za-z\-]{2,24})\s+(?:[A-Za-z\'ˈˌː:\(\)\s]{0,20}\s)?([\u4e00-\u9fa5].*)$", cleaned)
            if m3 and float(ln.get("x", 0)) < 360:
                hw = normalize_headword(m3.group(1))
                rest = strip_noise(m3.group(2))
                if is_valid_headword(hw) and len(rest) >= 1:
                    if current:
                        entries.append(current)
                    current = {"word": hw, "rawIpa": "", "meaning": rest, "page": page_num, "ocrFallback": True}
                    flagged.append({"page": page_num, "word": hw, "reason": "missing_ipa_slash", "raw": raw[:120]})
                    continue

        if m:
            raw_hw = m.group(1).strip()
            # Collapse single/short-chunk split OCR noise like "a bsurdity" -> "absurdity", "a re n a" -> "arena"
            parts = raw_hw.split()
            if len(parts) >= 2 and all(len(p) <= 3 for p in parts):
                hw = normalize_headword("".join(parts))
            elif len(parts) == 2 and (len(parts[0]) <= 2 or len(parts[1]) <= 2):
                hw = normalize_headword("".join(parts))
            elif len(parts) > 1:
                hw = normalize_headword(parts[0])
            else:
                hw = normalize_headword(raw_hw)

            ipa = m.group(2).strip()
            rest = strip_noise(m.group(3))

            if not is_valid_headword(hw):
                flagged.append({"page": page_num, "word": raw_hw, "reason": "invalid_headword", "raw": raw[:120]})
                continue

            if current:
                entries.append(current)
            current = {"word": hw, "rawIpa": ipa, "meaning": rest, "page": page_num, "ocrFallback": False}
        elif current and re.search(r"[\u4e00-\u9fa5]", cleaned):
            # Continuation line of previous word's meaning
            current["meaning"] = (current["meaning"] + " " + cleaned).strip()
        else:
            if len(cleaned) > 3 and not re.fullmatch(r"[\d\W]+", cleaned):
                flagged.append({"page": page_num, "word": "", "reason": "unparsed_line", "raw": raw[:120]})

    if current:
        entries.append(current)

    # Normalize trailing OCR punctuation & split merged headword lines inside meaning
    for e in entries:
        m_str = e["meaning"]
        m_str = re.sub(r"\s+", " ", m_str).strip()
        # Strip leaked second entry accidentally glued on the right side
        merged_cut = re.search(r"\s+(?:[a-z]\s+){1,6}[a-z]\s*/[^/]{2,40}/|\s+[a-z]{3,18}\s*/[^/]{2,40}/", m_str)
        if merged_cut:
            m_str = m_str[:merged_cut.start()].strip()
        pos_matches = re.findall(r"\b(?:vt\.?/vi\.?|vi\.?/vt\.?|vt\.?|vi\.?|adj\.?|adv\.?|prep\.?|conj\.?|pron\.?|int\.?|num\.?|art\.?|n\.?|v\.?)\b", m_str)
        dedup_pos = []
        for pm in pos_matches:
            pm_norm = pm if pm.endswith(".") else pm + "."
            if pm_norm not in dedup_pos:
                dedup_pos.append(pm_norm)
        e["pos"] = "/".join(dedup_pos[:3]) if dedup_pos else ""
        # Strip stray punctuation dots left by OCR like "n. ．" at the very end
        m_str = re.sub(r"[\.．·。]{2,}\s*$", "", m_str).strip()
        m_str = re.sub(r"\s*n\.\s*．\s*$", " n.", m_str).strip()
        cjk_count = len(re.findall(r"[\u4e00-\u9fa5]", m_str))
        if cjk_count == 0:
            flagged.append({"page": e["page"], "word": e["word"], "reason": "empty_meaning", "raw": m_str[:80]})
        e["meaning"] = m_str

    return entries, flagged


def parse_lxy_column_lines(lines: list[dict[str, Any]], page_num: int) -> dict[str, dict[str, Any]]:
    """Parse one column of 刘晓艳向往的六级词汇.pdf extracting headword, meaning, and mnemonicAlt."""
    sorted_lines = sorted(lines, key=lambda l: float(l.get("y", 0)))
    blocks: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None

    for ln in sorted_lines:
        raw = str(ln.get("text", "")).strip()
        if not raw:
            continue
        if any(k in raw for k in ["djky66", "顶尖考研", "微信公众号", "Unit-", "UNIT-"]):
            continue
        if re.fullmatch(r"[•·\-\s\d]+", raw):
            continue
        # Detect English headword line (isolated lowercase word)
        no_space = raw.replace(" ", "")
        if re.fullmatch(r"[a-zA-Z]{2,24}(?:-[a-zA-Z]{2,15})?", no_space) and len(raw.split()) <= 2:
            hw = normalize_headword(no_space)
            if hw not in {"unit", "page", "part", "英", "美"} and is_valid_headword(hw):
                if cur:
                    blocks.append(cur)
                cur = {"word": hw, "lines": [], "page": page_num}
                continue
        if cur:
            cleaned = strip_noise(raw)
            if cleaned and "巧记单词" not in cleaned:
                cur["lines"].append(cleaned)
    if cur:
        blocks.append(cur)

    result: dict[str, dict[str, Any]] = {}
    for b in blocks:
        hw = b["word"]
        meaning_lines = []
        mnemonic_lines = []
        in_mnemonic = False
        for t in b["lines"]:
            # Skip phonetic lines
            if ("英/" in t or "美/" in t or re.search(r"/.{2,30}/", t)) and len(re.findall(r"[\u4e00-\u9fa5]", t)) <= 3:
                continue
            if not in_mnemonic and re.search(r"(?:词根|发音|谐音|拆分为|拆分|可理解为|可拆|联想|缩写|记作|音同|酒吧|小\s*s|阿姨)", t):
                in_mnemonic = True
            if in_mnemonic:
                mnemonic_lines.append(t)
            else:
                meaning_lines.append(t)
        m_text = " ".join(meaning_lines).strip()
        alt_text = "".join(mnemonic_lines).strip()
        # Clean stray leading punctuation or OCR noise in mnemonicAlt
        alt_text = re.sub(r"^[：:、，。\s]+", "", alt_text)
        m_text = re.sub(r"^[0-9①②③④⑤\.\s]+", "", m_text)
        # Strip OCR-leaked mnemonic text accidentally glued to meaning line in LXY
        if m_text and re.search(r"(?:词根|谐音|发音类似于)", m_text):
            cut = re.search(r"(?:词根|谐音|发音类似于)", m_text)
            if cut and cut.start() >= 4:
                alt_text = (m_text[cut.start():] + " " + alt_text).strip()
                m_text = m_text[:cut.start()].strip()
        # Reject pure watermark noise entries
        if re.search(r"(?:dj\s*ky|微信公众号|顶尖考研|祝您上岸)", m_text, re.I) or len(re.sub(r"[\W\d_]+", "", m_text)) < 2:
            m_text = ""
        if hw not in result and (len(m_text) >= 2 or len(alt_text) >= 6):
            result[hw] = {
                "word": hw,
                "meaning": m_text,
                "mnemonicAlt": alt_text,
                "page": page_num,
            }
    return result


def infer_root_family(word: str, analysis: str, fallback_group: str) -> str:
    clean_grp, _ = cr.resolve_group(word, c4_group="", xwd_group=fallback_group, analysis=analysis)
    return clean_grp


def build_stress_syllables(word: str) -> str:
    wl = word.lower()
    if len(wl) <= 4:
        return wl
    # Simple vowel-cluster syllable heuristic for P-F-M outline
    chunks = re.findall(r"[^aeiouy]*[aeiouy]+(?:[^aeiouy](?![aeiouy]))?", wl)
    if len(chunks) <= 1:
        return wl
    # Highlight primary stressed chunk (heuristic: 2nd for prefixed >=3-syllable words, else 1st)
    stress_idx = 1 if (len(chunks) >= 3 and chunks[0] in {"a", "ac", "ad", "af", "ag", "ap", "ar", "as", "at", "be", "co", "com", "con", "de", "dis", "em", "en", "ex", "im", "in", "ob", "per", "pre", "pro", "re", "sub", "un"}) else 0
    out = [c.upper() if i == stress_idx else c for i, c in enumerate(chunks)]
    return "·".join(out)


def build_rules_data() -> dict[str, Any]:
    return {
        "examComparison": {
            "cet4": {"label": "CET-4 四级", "durationMin": 125, "listeningMin": 25, "listeningNote": "短篇新闻 7% + 长对话 8% + 听力篇章 20%", "vocabCount": "≈ 4,500 词"},
            "cet6": {"label": "CET-6 六级", "durationMin": 130, "listeningMin": 30, "listeningNote": "长对话 8% + 听力篇章 7% + 讲座/报道/讲话 20%", "vocabCount": "≈ 5,500–6,000 词"},
        },
        "doubledConsonantRule": {
            "title": "双写辅音强化前缀规律",
            "summary": "ab-, ac-, ad-, af-, ag-, an-, ap-, ar-, as-, at- 加在同辅音开头的词根前（双写辅音），表示「一再 / 一直 / 趋向」的动作强调。",
            "examples": ["abbreviate", "accommodate", "accelerate", "address", "affect", "aggravate", "allege", "appoint", "arrange", "arrest", "attend", "attainment"],
            "exceptions": "例外：ad- 遇到 h, j, q, k, x, y, z 等辅音时不双写（如 adhere, adjust, acquaint），但同样表动作强调。",
        },
        "rootMemoryLaws": [
            {"id": 1, "title": "首字母（组合）象形原则", "detail": "如 _ave 词族：cave（凹洞）、save（保护）、wave（波浪）、have（拥有）、pave（铺路）、grave（坟墓/严重）。"},
            {"id": 2, "title": "元音字母互换含义相同 (a/e/i/o/u)", "detail": "如 adapt / adept / adopt（apt/ept 同源），sit / set / seat，sing / song，fall / fell。"},
            {"id": 3, "title": "清浊辅音转换含义相同 (t-d, p-b, c/k-g)", "detail": "如 extend / extent，spend / spent，cap / gab，mark / margin。"},
            {"id": 4, "title": "首字母相同词性变换 (s-t / s-d)", "detail": "如 stable / stand / stay，strict / strain / stress，词形变体围绕同一核心画面。"},
        ],
        "threeStepMethod": [
            {"step": 1, "title": "看脸 · 拆词形", "detail": "前缀（方向/正反/强调）+ 词根（核心DNA）+ 后缀（词性/属性/人物）。"},
            {"step": 2, "title": "看站位 · 判词性", "detail": "n. 冠词后/主宾语/介词后；adj. 冠词与名词之间；v. 主语后接宾语或介词。"},
            {"step": 3, "title": "猜语境 · 定褒贬", "detail": "结合上下文逻辑（转折/并列/因果）、时态语态与正式度快速锁定唯一答案。"},
        ],
        "rootMatchPairs": [
            {"left": "ac- / ad- (双写)", "right": "一再 / 强调动作"},
            {"left": "brev / bri", "right": "短（brief/abbreviate）"},
            {"left": "celer", "right": "快（accelerate）"},
            {"left": "cept / cap / ceiv", "right": "抓 / 拿 / 容纳"},
            {"left": "curt", "right": "短 / 截断（curtail）"},
            {"left": "di- / dis-", "right": "分开 / 否定"},
            {"left": "her / hes", "right": "黏附（adhere）"},
            {"left": "mini / min", "right": "小（diminish）"},
            {"left": "mod", "right": "尺度 / 合适（accommodate）"},
            {"left": "opt", "right": "选择（adopt/option）"},
            {"left": "preci", "right": "价值（appreciate）"},
            {"left": "puls / pel", "right": "推 / 驱使（compulsory）"},
            {"left": "quir / quest", "right": "寻求（acquire/inquire）"},
            {"left": "re-", "right": "返回 / 一再"},
            {"left": "strict / strain", "right": "拉紧（restrict/restrain）"},
            {"left": "ut / us", "right": "使用（utilize/utility）"},
            {"left": "vers / vert", "right": "转（reversible）"},
            {"left": "hum", "right": "泥土 / 潮湿（humid）"},
        ],
        "prefixMatchPairs": [
            {"left": "abbreviate", "right": "ab- + brev（缩短）"},
            {"left": "accommodate", "right": "ac- + com + mod（适应）"},
            {"left": "accelerate", "right": "ac- + celer（加速）"},
            {"left": "accomplish", "right": "ac- + compl（完成）"},
            {"left": "accustom", "right": "ac- + custom（习惯）"},
            {"left": "acquaint", "right": "ac- + quaint（熟悉）"},
            {"left": "address", "right": "ad- + dress（致辞/解决）"},
            {"left": "addict", "right": "ad- + dict（沉迷）"},
            {"left": "adhere", "right": "ad- + her（不双写：黏附）"},
            {"left": "adjust", "right": "ad- + just（不双写：调整）"},
            {"left": "affect", "right": "af- + fect（影响）"},
            {"left": "aggravate", "right": "ag- + grav（加重）"},
            {"left": "appoint", "right": "ap- + point（任命）"},
            {"left": "appreciate", "right": "ap- + preci（欣赏/升值）"},
            {"left": "arrest", "right": "ar- + rest（逮捕/阻止）"},
        ],
        "confusablePools": [
            {
                "id": "er_ee",
                "title": "-er / -ee 主动被动成对",
                "desc": "-er 表施动者（发出动作），-ee 表受动者（承受动作）。",
                "groups": [
                    {"words": ["employer", "employee"], "tip": "employer 雇主（雇人者） vs employee 雇员（被雇者）"},
                    {"words": ["interviewer", "interviewee"], "tip": "interviewer 面试官 vs interviewee 应聘者/受访者"},
                    {"words": ["trainer", "trainee"], "tip": "trainer 教练/培训师 vs trainee 受训者/实习生"},
                    {"words": ["examiner", "examinee"], "tip": "examiner 主考官 vs examinee 考生"},
                ],
            },
            {
                "id": "minimal",
                "title": "形近短词最小对",
                "desc": "仅差一个元音或辅音的高频陷阱词。",
                "groups": [
                    {"words": ["adapt", "adept", "adopt", "adjust"], "tip": "adapt 适应(to)/改编；adept 精通(at)；adopt 采纳/收养；adjust 调整"},
                    {"words": ["abroad", "aboard"], "tip": "abroad 在国外；aboard 在船/飞机/车上（例：on board a ship）"},
                    {"words": ["affect", "effect"], "tip": "affect v. 影响；effect n. 效果 / vt. 促成"},
                    {"words": ["adverse", "averse"], "tip": "adverse 不利的/有害的；averse 反对的/厌恶的(to)"},
                ],
            },
            {
                "id": "same_root",
                "title": "同根动词家族",
                "desc": "同一词根加不同前缀产生的语义分化。",
                "groups": [
                    {"words": ["acquire", "require", "enquire", "inquire"], "tip": "acquire 获得；require 需要/要求；inquire/enquire 询问/调查"},
                    {"words": ["restrict", "restrain", "constrict", "constrain"], "tip": "restrict 限制范围；restrain 克制情绪；constrict 收缩；constrain 强迫束缚"},
                    {"words": ["adhere", "cohere", "inherent"], "tip": "adhere 遵守/黏附；cohere 连贯；inherent 固有的"},
                    {"words": ["deduct", "induct", "conduct"], "tip": "deduct 扣除/推论；induct 引入/使就职；conduct 传导/执行"},
                ],
            },
            {
                "id": "paraphrase",
                "title": "同义改写 / 正式度升阶簇",
                "desc": "听力同义替换 & 写作/翻译从基础词升级到学术词。",
                "groups": [
                    {"words": ["use", "utilize", "employ", "apply"], "tip": "基础 use → 学术 utilize / harness / employ"},
                    {"words": ["reduce", "diminish", "curtail", "decrease"], "tip": "基础 reduce → 正式 diminish（减弱）/ curtail（削减）"},
                    {"words": ["finish", "accomplish", "fulfill", "attain"], "tip": "基础 finish → 书面 accomplish / attain / fulfill"},
                    {"words": ["solve", "address", "tackle", "resolve"], "tip": "基础 solve → 写作高分 address / tackle / resolve"},
                ],
            },
        ],
    }


def build_cet6_phrases() -> list[dict[str, Any]]:
    return [
        {"phrase": "abide by", "meaning": "遵守，遵循（规则/法律/决定）", "example": "All participants must abide by the contest regulations.", "track": "cet6", "category": "高频动词搭配"},
        {"phrase": "accommodate to", "meaning": "适应，迎合", "example": "She quickly accommodated to the demanding schedule.", "track": "cet6", "category": "高频动词搭配"},
        {"phrase": "be acquainted with", "meaning": "熟悉，了解", "example": "Make sure you are acquainted with the safety procedures.", "track": "cet6", "category": "高频形容词搭配"},
        {"phrase": "adapt to", "meaning": "适应（新环境/条件）", "example": "Graduates must adapt to rapid technological change.", "track": "cet6", "category": "高频动词搭配"},
        {"phrase": "be adept at", "meaning": "擅长，精通于", "example": "He is remarkably adept at negotiating complex deals.", "track": "cet6", "category": "高频形容词搭配"},
        {"phrase": "adhere to", "meaning": "坚持，遵守，黏附于", "example": "The agency strictly adheres to international standards.", "track": "cet6", "category": "高频动词搭配"},
        {"phrase": "adjust to", "meaning": "调整以适应", "example": "It took months for her eyes to adjust to the dim light.", "track": "cet6", "category": "高频动词搭配"},
        {"phrase": "be affiliated with", "meaning": "隶属于，附属于", "example": "The research center is affiliated with a leading university.", "track": "cet6", "category": "高频形容词搭配"},
        {"phrase": "inquire into", "meaning": "调查，探究", "example": "A special committee was formed to inquire into the cause.", "track": "cet6", "category": "高频动词搭配"},
        {"phrase": "restrain from", "meaning": "克制，抑制不去做", "example": "He could hardly restrain himself from commenting.", "track": "cet6", "category": "高频动词搭配"},
        {"phrase": "stem from", "meaning": "源自，起因于", "example": "Many urban conflicts stem from inadequate housing.", "track": "cet6", "category": "写作高分短语"},
        {"phrase": "at the expense of", "meaning": "以……为代价", "example": "Growth should not come at the expense of the environment.", "track": "cet6", "category": "写作高分短语"},
        {"phrase": "be subjected to", "meaning": "遭受，经受", "example": "Samples were subjected to extreme temperature changes.", "track": "cet6", "category": "学术高频"},
        {"phrase": "yield to", "meaning": "屈服于，让步于", "example": "The committee refused to yield to political pressure.", "track": "cet6", "category": "高频动词搭配"},
        {"phrase": "correlate with", "meaning": "与……相关联", "example": "Higher literacy rates correlate strongly with economic output.", "track": "cet6", "category": "学术高频"},
        {"phrase": "take advantage of", "meaning": "充分利用；占……便宜", "example": "Students should take advantage of open online lectures.", "track": "cet6", "category": "高频动词搭配"},
        {"phrase": "be averse to", "meaning": "厌恶，反对", "example": "Many traditional firms are averse to sudden disruption.", "track": "cet6", "category": "高频形容词搭配"},
        {"phrase": "comply with", "meaning": "遵守，符合（法规/要求）", "example": "All suppliers must comply with environmental guidelines.", "track": "cet6", "category": "学术高频"},
        {"phrase": "refrain from", "meaning": "避免，克制", "example": "Please refrain from using mobile phones during the lecture.", "track": "cet6", "category": "写作高分短语"},
        {"phrase": "subscribe to", "meaning": "同意，赞成；订阅", "example": "Few scholars subscribe to that outdated hypothesis.", "track": "cet6", "category": "熟词生义"},
    ]


def sanitize_xwd_ipa(raw_ipa: str, word: str) -> str:
    if word in XWD_IPA_OVERRIDES:
        return XWD_IPA_OVERRIDES[word]
    if not raw_ipa:
        return ""
    ipa = raw_ipa.strip().strip("[]/").strip()
    # Reject OCR garbage glyphs or CJK leaked into IPA (e.g. 鹐 / 鹍)
    if re.search(r"[\u4e00-\u9fa5]", ipa) or len(ipa) > 38:
        return ""
    if not re.search(r"[a-zæɑɒɔəɜɪʊʌθðʃʒŋ]", ipa):
        return ""
    ipa = ipa.replace("：", ":").replace("’", "'").replace("‘", "'").replace("`", "'")
    return f"/{ipa}/"


def clean_meaning_and_pos(meaning: str, existing_pos: str = "", word: str = "") -> tuple[str, str]:
    """P0 sanitizer: cut merged neighbor entries, strip trailing POS markers into pos field, clean OCR artifacts."""
    m = (meaning or "").strip()
    pos = (existing_pos or "").strip()

    # Known publisher/OCR fixes
    m = m.replace("i 司根", "词根").replace("司根", "词根").replace("(abide (y)", "(abide by)").replace("abide (y", "abide by").replace("(abide by;", "(abide by);")
    m = m.replace("个 gime", "").replace("[英]skeptical", "[英]sceptical")
    if word == "worthwhile":
        m = re.sub(r"【助记】.*", "", m).strip()
    if word == "scepticism":
        m = re.sub(r"\s*/[a-zA-Z'ˈˌ].*$", "", m).strip()

    # Cut leaked second entries glued on right (e.g. "glamo(u)r /'glæme(r)/ ...", "hierarchy /.../", "v.hierarchy")
    cut_patterns = [
        r"\s+[a-z]{3,16}(?:\(u\)r)?\s*/[^/]{2,35}/.*$",
        r"\s*/[a-zA-Z0-9'ˈˌː\\^æəɪɒɔʊʌθðʃʒŋ\.\s,]{3,30}/.*$",
        r"\s+(?:[a-z]\s+){2,}[a-z]\s*/.*$",
        r"\s*(?:v|vt|vi|n|adj|adv)\.\s*[a-z]{3,18}\s*$",
        r"\s+【?词根】?\s*mit\s*=.*$",
        r"\s+表示\s*[“\"].*$",
    ]
    for cp in cut_patterns:
        mm = re.search(cp, m)
        if mm and mm.start() >= 2:
            m = m[:mm.start()].strip()

    # Strip leading bullets / stray numbers / OCR phonetic scraps like "英/.../ 美/.../"
    m = re.sub(r"^(?:英|美)\s*/?[^/\u4e00-\u9fa5]{0,45}/?\s*(?:(?:英|美)\s*/?[^/\u4e00-\u9fa5]{0,45}/?\s*)?", "", m).strip()
    m = re.sub(r"^[0-9①②③④⑤“\"‘'·•\.\-—：:;；,\s]+", "", m).strip()
    m = re.sub(r"^[a-zA-Z]{1,4}\s*[·．]\s*(?=[\u4e00-\u9fa5])", "", m).strip()

    # Extract and strip trailing POS tokens cleanly
    extracted_pos: list[str] = []
    if pos:
        for p in re.split(r"[/,\s]+", pos):
            p = p.strip()
            if p:
                extracted_pos.append(p if p.endswith(".") else p + ".")

    def norm_pos_token(tok: str) -> str:
        t = tok.strip().lower().rstrip(".")
        if t == "a":
            return "adj."
        if t == "ad":
            return "adv."
        return t + "."

    # Strip leading POS token (e.g. "vt.给予" or "a.清晰的")
    lead_pos = re.match(r"^((?:vt\.?|vi\.?|adj\.?|adv\.?|prep\.?|conj\.?|pron\.?|int\.?|num\.?|art\.?|n\.?|v\.?|a\.|ad\.)(?:\s*(?:&|/)\s*(?:vt\.?|vi\.?|adj\.?|adv\.?|n\.?|v\.?|a\.|ad\.))*)\s*(?=[\u4e00-\u9fa5\(\[（【])", m, re.I)
    if lead_pos:
        for tok in re.findall(r"vt|vi|adj|adv|prep|conj|pron|int|num|art|n|v|a|ad", lead_pos.group(1), re.I):
            np_tok = norm_pos_token(tok)
            if np_tok not in extracted_pos:
                extracted_pos.append(np_tok)
        m = m[lead_pos.end():].strip()

    # Repeatedly strip trailing standalone POS tokens (e.g. "贫瘠的，不毛的 adj.")
    while True:
        tail = re.search(r"[\s；;，,。]*((?:vt\.?|vi\.?|adj\.?|adv\.?|prep\.?|conj\.?|pron\.?|int\.?|num\.?|art\.?|n\.?|v\.?)(?:\s*(?:&|/)\s*(?:vt\.?|vi\.?|adj\.?|adv\.?|n\.?|v\.?))*)\s*[\.．·。]*\s*$", m, re.I)
        if not tail or tail.start() < 2:
            break
        # Make sure the part before tail actually has Chinese characters
        if not re.search(r"[\u4e00-\u9fa5]", m[:tail.start()]):
            break
        for tok in re.findall(r"vt|vi|adj|adv|prep|conj|pron|int|num|art|n|v", tail.group(1), re.I):
            np_tok = norm_pos_token(tok)
            if np_tok not in extracted_pos:
                extracted_pos.append(np_tok)
        m = m[:tail.start()].strip()

    # Also capture inline POS before second sense (e.g. "荒谬 n. 荒谬的 adj." → keep clean CJK, record POS)
    m = re.sub(r"\s*[\.．·]+\s*$", "", m).strip()
    m = re.sub(r"\s{2,}", " ", m).strip()

    # Normalize OCR dot separators in Chinese meanings ("．" / " . " -> "；")
    m = re.sub(r"\s*．\s*", "；", m)
    m = re.sub(r"\s*\.\s*(?=[\u4e00-\u9fa5])", "；", m)
    m = re.sub(r"[；;]{2,}", "；", m).strip("；; ")
    # Drop meaning if it has zero Chinese characters (garbage OCR like "PI ℃ fe r")
    if not re.search(r"[\u4e00-\u9fa5]", m):
        m = ""

    final_pos = XWD_POS_OVERRIDES.get(word) or "/".join(extracted_pos[:3])
    return m, final_pos


def parse_xwd_pdf(tmp: Path) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]], int]:
    """Extract 新文道 2022 四六级高频词根及词汇 PDF via Hybrid Tesseract-eng (headword+IPA x) + Windows-OCR-zh (meaning) + HSV green banners."""
    import pytesseract
    from concurrent.futures import ThreadPoolExecutor

    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    print(f"[XWD] Rendering & Hybrid OCR {XWD_PDF.name} (44 pages: Tesseract-eng headwords + WinOCR-zh meanings)...")
    doc = pymupdf.open(str(XWD_PDF))
    body_pngs: list[Path] = []
    body_bands: list[list[tuple[int, int]]] = []
    banner_pngs: list[tuple[int, int, Path]] = []

    for idx, page in enumerate(doc):
        pix = page.get_pixmap(dpi=250, colorspace=pymupdf.csRGB)
        rgb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        h, w = bgr.shape[:2]
        y_top, y_bot = int(h * 0.068), int(h * 0.945)

        # Detect green root banner bars
        gmask = cv2.inRange(hsv, (35, 95, 55), (88, 255, 255))
        g_body = gmask[y_top:y_bot, :]
        row_flags = g_body.sum(axis=1) > (w * 0.35 * 255)
        bars: list[tuple[int, int]] = []
        in_bar, b_start = False, 0
        for ry, fl in enumerate(row_flags):
            if fl and not in_bar:
                b_start, in_bar = ry, True
            elif not fl and in_bar:
                if ry - b_start >= 16:
                    bars.append((b_start, ry))
                in_bar = False
        if in_bar and len(row_flags) - b_start >= 16:
            bars.append((b_start, len(row_flags)))

        for bi, (bs, be) in enumerate(bars):
            crop = bgr[y_top + max(0, bs - 2) : y_top + min(y_bot - y_top, be + 2), :]
            c_hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
            # Keep white/yellow text cleanly + pad white border on all sides so first letter never clips!
            text_mask = (c_hsv[:, :, 2] > 165) & ((c_hsv[:, :, 1] < 110) | ((c_hsv[:, :, 0] >= 12) & (c_hsv[:, :, 0] <= 42)))
            banner_bw = np.where(text_mask, 0, 255).astype(np.uint8)
            banner_pad = cv2.copyMakeBorder(banner_bw, 10, 10, 18, 18, cv2.BORDER_CONSTANT, value=255)
            bp = tmp / f"xwd_p{idx + 1:02d}_bar{bi:02d}.png"
            cv2.imwrite(str(bp), banner_pad)
            banner_pngs.append((idx, (bs + be) // 2, bp))

        # Remove pink phoenix watermark & green banners cleanly, preserve crisp black ink
        pink_mask = ((rgb[:, :, 0].astype(int) - rgb[:, :, 1].astype(int)) > 16) & (rgb[:, :, 1] > 105)
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        clean = np.where(pink_mask | (gmask > 0), 255, gray).astype(np.uint8)[y_top:y_bot, :]
        bw = np.where(clean < 210, 0, 255).astype(np.uint8)

        # Horizontal projection row bands (zero cross-line merging!)
        row_ink = (bw == 0).sum(axis=1)
        bands: list[tuple[int, int]] = []
        in_b, s = False, 0
        for ry, cnt in enumerate(row_ink):
            if cnt >= 16 and not in_b:
                s, in_b = ry, True
            elif cnt < 16 and in_b:
                if ry - s >= 12:
                    bands.append((s, ry))
                in_b = False
        if in_b and len(row_ink) - s >= 12:
            bands.append((s, len(row_ink)))

        p = tmp / f"xwd_p{idx + 1:02d}.png"
        cv2.imwrite(str(p), bw)
        body_pngs.append(p)
        body_bands.append(bands)
    doc.close()

    # Run Tesseract-eng (left headword + "]" boundary) in parallel!
    def _tess_page(p: Path) -> tuple[str, dict[str, Any]]:
        im = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
        td = pytesseract.image_to_data(im, lang="eng", config="--psm 6", output_type=pytesseract.Output.DICT)
        return str(p), td

    print(f"  Running parallel Tesseract-eng on {len(body_pngs)} pages...")
    with ThreadPoolExecutor(max_workers=6) as ex:
        tess_results = dict(ex.map(_tess_page, body_pngs))

    # Run Windows OCR with word bounding boxes on body pages + banners
    # Invoke dedicated PS1 returning per-word {t,x,y,h}
    ps1_words = tmp / "win_ocr_words.ps1"
    ps1_words.write_text(r"""param([string]$ListFile)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Globalization, ContentType=WindowsRuntime]
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op,$t){ $n=$asTaskGeneric.MakeGenericMethod($t).Invoke($null,@($op)); $n.Wait(-1)|Out-Null; $n.Result }
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('zh-Hans-CN'))
$paths = Get-Content -Path $ListFile -Encoding UTF8 | Where-Object { $_.Trim().Length -gt 0 }
$results = @()
foreach ($p in $paths) {
    $ps = [string]$p
    $file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync((Resolve-Path $ps).Path)) ([Windows.Storage.StorageFile])
    $stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $dec = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bmp = Await ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $res = Await ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
    $stream.Dispose()
    $words = @()
    foreach ($ln in $res.Lines) {
        foreach ($wd in $ln.Words) {
            $b = $wd.BoundingRect
            $words += [PSCustomObject]@{ t = $wd.Text; x = [math]::Round($b.X,1); y = [math]::Round($b.Y,1); h = [math]::Round($b.Height,1) }
        }
    }
    $results += [PSCustomObject]@{ path = $ps; words = $words }
}
$results | ConvertTo-Json -Depth 5 -Compress
""", encoding="utf-8-sig")

    def _run_win_words(paths: list[Path], batch_size: int = 12) -> dict[str, list[dict[str, Any]]]:
        out: dict[str, list[dict[str, Any]]] = {}
        for i in range(0, len(paths), batch_size):
            batch = paths[i : i + batch_size]
            lf = tmp / f"ww_{i}.txt"
            lf.write_text("\n".join(str(p) for p in batch), encoding="utf-8-sig")
            pr = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1_words), "-ListFile", str(lf)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            txt = pr.stdout.strip()
            js = min([q for q in (txt.find("["), txt.find("{")) if q >= 0], default=-1)
            if js < 0:
                continue
            parsed = json.loads(txt[js:])
            if isinstance(parsed, dict):
                parsed = [parsed]
            for it in parsed:
                kp = it["path"]["value"] if isinstance(it["path"], dict) else it["path"]
                out[str(kp)] = it.get("words") or []
            print(f"  WinOCR-words batch {i+1}-{i+len(batch)}/{len(paths)} done", flush=True)
        return out

    win_body = _run_win_words(body_pngs, batch_size=12)
    win_banners = _run_win_words([b[2] for b in banner_pngs], batch_size=24) if banner_pngs else {}

    # Assemble green banner labels
    page_banners: dict[int, list[tuple[int, str]]] = {}
    banner_count = 0
    for pg_idx, yc, bp in banner_pngs:
        ws = sorted(win_banners.get(str(bp), []), key=lambda z: z["x"])
        txt = strip_noise(" ".join(z["t"] for z in ws))
        txt = re.sub(r"\s*=\s*", " = ", txt)
        txt = re.sub(r"\s+", " ", txt).strip()
        if txt and len(txt) >= 3:
            page_banners.setdefault(pg_idx, []).append((yc, f"【{txt}】"))
            banner_count += 1

    entries_map: dict[str, dict[str, Any]] = {}
    ordered_list: list[dict[str, Any]] = []
    cur_group = "【CET-6 核心词根】"

    for pg_idx, p in enumerate(body_pngs):
        banners = sorted(page_banners.get(pg_idx, []), key=lambda x: x[0])
        b_cursor = 0
        bands = body_bands[pg_idx]
        td = tess_results.get(str(p), {})
        w_tokens = win_body.get(str(p), [])

        # Bucket Tesseract & WinOCR tokens by exact row band
        tess_by_b: list[list[tuple[int, str, int]]] = [[] for _ in bands]
        n_t = len(td.get("text", []))
        for k in range(n_t):
            t = str(td["text"][k]).strip()
            if not t:
                continue
            yc = td["top"][k] + td["height"][k] / 2
            x_end = td["left"][k] + td["width"][k]
            for bi, (bs, be) in enumerate(bands):
                if bs - 6 <= yc <= be + 6:
                    tess_by_b[bi].append((td["left"][k], t, x_end))
                    break

        win_by_b: list[list[tuple[float, str]]] = [[] for _ in bands]
        for wd in w_tokens:
            yc = wd["y"] + wd["h"] / 2
            for bi, (bs, be) in enumerate(bands):
                if bs - 6 <= yc <= be + 6:
                    win_by_b[bi].append((float(wd["x"]), str(wd["t"])))
                    break

        for bi, (bs, be) in enumerate(bands):
            yc_band = (bs + be) // 2
            while b_cursor < len(banners) and banners[b_cursor][0] <= yc_band:
                cur_group = banners[b_cursor][1]
                b_cursor += 1
            t_row = sorted(tess_by_b[bi])
            if not t_row:
                continue
            raw_hw = t_row[0][1]
            # Clean trailing "[" glued onto headword by Tesseract (e.g. "actor[eekte]")
            raw_hw = re.split(r"[\[\(/]", raw_hw)[0].strip()
            hw = normalize_headword(raw_hw)
            if not is_valid_headword(hw) or hw in XWD_STOP_WORDS or hw in BAD_HEADWORD_DROP:
                continue
            if t_row[0][0] > 320:
                continue  # skip indented continuation lines

            # Find x right edge of "]" bracket (end of phonetic) so WinOCR Chinese never picks up garbled bracket glyphs!
            ipa_end_x = t_row[0][2]
            pos_hint = ""
            for lx, tok, x_end in t_row[1:]:
                if "]" in tok or "/" in tok:
                    ipa_end_x = max(ipa_end_x, x_end)
                    break
                if re.fullmatch(r"(?:n|v|vt|vi|a|ad|adj|adv|prep|conj|int|num|pron)\.", tok.lower()):
                    pos_hint = tok.lower()
                    ipa_end_x = max(ipa_end_x, lx - 2)
                    break
                if lx < 780 and len(tok) <= 22:
                    ipa_end_x = max(ipa_end_x, x_end)

            # Gather clean WinOCR Chinese tokens strictly after headword/IPA region
            w_row = sorted(win_by_b[bi])
            zh_parts = [t for wx, t in w_row if wx >= ipa_end_x - 8]
            # Drop any stray leading non-CJK OCR bracket junk like "刂", "司", "冚", "@", "廿"
            while zh_parts and not re.search(r"[\u4e00-\u9fa5]", zh_parts[0]) and not re.fullmatch(r"(?:n|v|vt|vi|a|ad|adj|adv|prep|conj)\.", zh_parts[0].lower()):
                zh_parts.pop(0)
            zh_line = strip_noise(" ".join(zh_parts))
            # Strip single OCR junk char before meaning (e.g., "刂活动" -> "活动")
            zh_line = re.sub(r"^[刂司冚廿@•·\s\-\.\[\]（）]+", "", zh_line).strip()
            meaning_clean, pos_clean = clean_meaning_and_pos(zh_line, pos_hint, hw)
            if not meaning_clean:
                continue

            rec = {
                "word": hw,
                "phonetic": XWD_IPA_OVERRIDES.get(hw, ""),
                "pos": pos_clean,
                "meaning": meaning_clean,
                "group": cur_group,
                "page": pg_idx + 1,
            }
            if hw not in entries_map:
                entries_map[hw] = rec
                ordered_list.append(rec)
            else:
                ex = entries_map[hw]
                if not ex["pos"] and pos_clean:
                    ex["pos"] = pos_clean
                if len(meaning_clean) > len(ex["meaning"]) and len(meaning_clean) < 120:
                    ex["meaning"] = meaning_clean

        while b_cursor < len(banners):
            cur_group = banners[b_cursor][1]
            b_cursor += 1

    print(f"  XWD Hybrid parsed: {len(entries_map)} unique words across {banner_count} green root banners.")
    return entries_map, ordered_list, banner_count


def main() -> None:
    t0 = time.time()
    print("[1/5] Loading CET-4 baseline words_data.js...")
    cet4_map = load_cet4_words()
    print(f"  Loaded {len(cet4_map)} CET-4 entries.")

    outline_entries: list[dict[str, Any]] = []
    outline_flagged: list[dict[str, Any]] = []
    lxy_entries: dict[str, dict[str, Any]] = {}
    xwd_map: dict[str, dict[str, Any]] = {}
    xwd_ordered: list[dict[str, Any]] = []
    xwd_banner_count = 0

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)

        # Render & OCR 新文道 2022 高频词根及词汇 (44 pages) — New clean backbone!
        xwd_map, xwd_ordered, xwd_banner_count = parse_xwd_pdf(tmp)

        # Render & OCR 六级词汇大纲词.pdf (55 pages)
        print(f"[2/5] Rendering & OCR {OUTLINE_PDF.name}...")
        doc = pymupdf.open(str(OUTLINE_PDF))
        outline_pngs: list[Path] = []
        for idx, page in enumerate(doc):
            pix = page.get_pixmap(dpi=250, colorspace=pymupdf.csGRAY)
            img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
            clean = np.where(img > 180, 255, img).astype(np.uint8)
            p = tmp / f"out_p{idx + 1:02d}.png"
            cv2.imwrite(str(p), clean)
            outline_pngs.append(p)
        doc.close()

        ocr_outline = run_win_ocr_batch(outline_pngs, batch_size=14)
        for idx, p in enumerate(outline_pngs):
            lines = ocr_outline.get(str(p), [])
            ents, flg = parse_outline_lines(lines, idx + 1)
            outline_entries.extend(ents)
            outline_flagged.extend(flg)
        print(f"  Outline parsed: {len(outline_entries)} raw entries, {len(outline_flagged)} flagged lines.")

        # Render & OCR 刘晓艳 PDF (40 pages, split into left/right columns)
        print(f"[3/5] Rendering & OCR {LXY_PDF.name} (2-column split)...")
        doc_lxy = pymupdf.open(str(LXY_PDF))
        lxy_pngs: list[tuple[int, str, Path]] = []
        for idx, page in enumerate(doc_lxy):
            if idx < 2:
                continue  # skip cover/TOC
            pix = page.get_pixmap(dpi=220, colorspace=pymupdf.csGRAY)
            img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
            clean = np.where(img > 175, 255, img).astype(np.uint8)
            mid = clean.shape[1] // 2
            pl = tmp / f"lxy_p{idx + 1:02d}_L.png"
            pr = tmp / f"lxy_p{idx + 1:02d}_R.png"
            cv2.imwrite(str(pl), clean[:, : mid + 8])
            cv2.imwrite(str(pr), clean[:, mid - 8 :])
            lxy_pngs.append((idx + 1, "L", pl))
            lxy_pngs.append((idx + 1, "R", pr))
        doc_lxy.close()

        ocr_lxy = run_win_ocr_batch([x[2] for x in lxy_pngs], batch_size=16)
        for pg, side, p in lxy_pngs:
            lines = ocr_lxy.get(str(p), [])
            col_map = parse_lxy_column_lines(lines, pg)
            for k, v in col_map.items():
                if k not in lxy_entries:
                    lxy_entries[k] = v
        print(f"  Liu Xiaoyan parsed: {len(lxy_entries)} unique core words with mnemonicAlt.")

    # Merge Layer A (curated + words_data.js + 新文道 2022 root backbone + LXY) + Layer B (Outline)
    print("[4/5] Aligning with words_data.js & assembling packs...")
    merged_map: dict[str, dict[str, Any]] = {}
    overlap_count = 0
    unverified_ipa = 0
    typo_fixes_applied = 0

    def upsert_word(hw: str, outline_e: dict[str, Any] | None = None) -> None:
        nonlocal overlap_count, unverified_ipa, typo_fixes_applied
        if not is_valid_headword(hw) or hw in BAD_HEADWORD_DROP:
            return
        if hw in KNOWN_WORD_FIXES.values() and outline_e and outline_e.get("word") != hw:
            typo_fixes_applied += 1
        c4 = cet4_map.get(hw)
        xwd = xwd_map.get(hw)
        lxy = lxy_entries.get(hw)
        cur = LAYER_A_CURATED.get(hw)
        fb = OUTLINE_MEANING_FALLBACKS.get(hw)
        if c4:
            overlap_count += 1

        # Clean phonetic priority: CET-4 verified > XWD clean non-garbled IPA > empty (no garbled OCR IPA)
        phonetic = (c4 or {}).get("phonetic", "") or (xwd or {}).get("phonetic", "")
        if not phonetic:
            unverified_ipa += 1

        # Meaning priority: curated > words_data.js (verified pristine!) > fallback > outline (clean sans-serif) > XWD > lxy
        raw_meaning = ""
        raw_pos = ""
        if cur and cur.get("meaning"):
            raw_meaning = cur["meaning"]
            raw_pos = cur.get("pos", "")
        elif c4 and c4.get("meaning"):
            raw_meaning = c4["meaning"]
            raw_pos = c4.get("pos", "")
        elif fb:
            raw_pos, raw_meaning = fb
        elif outline_e and outline_e.get("meaning"):
            raw_meaning = outline_e["meaning"]
            raw_pos = outline_e.get("pos", "")
        elif xwd and xwd.get("meaning"):
            raw_meaning = xwd["meaning"]
            raw_pos = xwd.get("pos", "")
        elif lxy and lxy.get("meaning"):
            raw_meaning = lxy["meaning"]

        meaning, pos = clean_meaning_and_pos(raw_meaning, raw_pos or (c4 or {}).get("pos", "") or (outline_e or {}).get("pos", ""), hw)
        # Fallback if OCR meaning was completely empty or garbage
        if not meaning:
            for alt_m, alt_p in [
                ((c4 or {}).get("meaning", ""), (c4 or {}).get("pos", "")),
                ((xwd or {}).get("meaning", ""), (xwd or {}).get("pos", "")),
                ((fb[1] if fb else ""), (fb[0] if fb else "")),
            ]:
                if alt_m:
                    meaning, pos = clean_meaning_and_pos(alt_m, alt_p or pos, hw)
                    if meaning:
                        break
        # Drop pure OCR-garbage entries that still have no valid Chinese meaning
        if not meaning:
            return

        analysis = (cur or {}).get("analysis") or (c4 or {}).get("analysis") or ""
        analysis_type = ""
        if cur and cur.get("analysis"):
            analysis_type = cur.get("mnemonic_type") or "构词"
        elif c4 and c4.get("analysis"):
            analysis_type = c4.get("analysis_type") or "构词"
        if ma.BOILERPLATE_PHRASE in analysis and hw in ma.CET4_BOILERPLATE_FIXES:
            fix = ma.CET4_BOILERPLATE_FIXES[hw]
            analysis = fix["analysis"]
            analysis_type = fix["analysis_type"]

        mnemonic_alt = (lxy or {}).get("mnemonicAlt", "")

        is_unexp = bool((cur or {}).get("isUnexpected") or (hw in CET6_UNEXPECTED_WORDS))
        if hw in CET6_UNEXPECTED_WORDS and not cur and meaning:
            extra_m = CET6_UNEXPECTED_WORDS[hw][0]
            if extra_m.split("；")[0] not in meaning:
                meaning = f"{extra_m}；{meaning}"

        # Group & root priority via canonical_roots.resolve_group() (ZERO garbled banners)
        xwd_grp = (xwd or {}).get("group", "")
        c4_grp = (c4 or {}).get("group", "")
        cur_root = (cur or {}).get("root", "")
        group_label, clean_root = cr.resolve_group(
            hw,
            c4_group=c4_grp,
            xwd_group=xwd_grp,
            analysis=analysis,
            root_hint=cur_root,
        )
        root_label = cur_root if (cur_root and "+" in cur_root) else clean_root

        # Apply authoritative polysemy fixes for missing core polysemy words
        if hw in cr.POLYSEMY_ANALYSIS_FIXES:
            pfix = cr.POLYSEMY_ANALYSIS_FIXES[hw]
            analysis = pfix["analysis"]
            analysis_type = pfix["analysis_type"]
            root_label = pfix["root"]
            group_label = pfix["group"]

        # Conservative morphological derivation when analysis is still empty
        if not analysis:
            res = ma.analyze_word(hw, meaning, pos, known_words_lookup, root_hint=root_label)
            if res is not None and res.get("analysis"):
                analysis = res["analysis"]
                analysis_type = res["analysis_type"]
            else:
                analysis = ""
                analysis_type = "待补"
        elif analysis_type not in {"构词", "词源", "派生", "引申", "拟声", "词根"}:
            analysis_type = "构词"

        mnemonic_type = analysis_type if analysis else ("谐音" if mnemonic_alt else "待补")

        has_layer_a = bool(cur or lxy or xwd)
        entry: dict[str, Any] = {
            "word": hw,
            "phonetic": phonetic,
            "phoneticUk": "",
            "phoneticUs": "",
            "pos": pos,
            "meaning": meaning,
            "part": "CET-6 六级核心词库",
            "group": group_label,
            "analysis_type": analysis_type,
            "analysis": analysis,
            "mnemonic_type": mnemonic_type,
            "mnemonicAlt": mnemonic_alt,
            "examLevel": "cet4+cet6" if c4 else "cet6",
            "freq": (cur or {}).get("freq", 0),
            "isUnexpected": is_unexp,
            "root": root_label,
            "stressSyllables": (cur or {}).get("stressSyllables") or build_stress_syllables(hw),
            "derivatives": (cur or {}).get("derivatives", []),
            "confusables": (cur or {}).get("confusables", []),
            "paraphraseGroup": (cur or {}).get("paraphraseGroup", ""),
            "writingUpgrade": (cur or {}).get("writingUpgrade", ""),
            "register": (cur or {}).get("register", ""),
            "examRefs": (cur or {}).get("examRefs", []),
            "synonyms": (c4 or {}).get("synonyms", []),
            "antonyms": (c4 or {}).get("antonyms", []),
            "collocation": (c4 or {}).get("collocation", ""),
            "sentenceEn": (c4 or {}).get("sentenceEn", ""),
            "sentenceCn": (c4 or {}).get("sentenceCn", ""),
            "sourceTag": (
                "layerA+B" if (has_layer_a and outline_e) else ("layerA" if has_layer_a else "layerB")
            ),
        }
        if not entry["sentenceEn"] and entry["examRefs"]:
            ref = entry["examRefs"][0]
            entry["sentenceEn"] = ref["sentence"].replace("_______", ref["answer"])
            entry["sentenceCn"] = f"（{ref['year']} 真题例句）"
        merged_map[hw] = entry

    outline_by_word: dict[str, dict[str, Any]] = {}
    for e in outline_entries:
        hw = e["word"]
        if hw not in outline_by_word:
            outline_by_word[hw] = e
        elif not outline_by_word[hw].get("meaning") and e.get("meaning"):
            outline_by_word[hw]["meaning"] = e["meaning"]

    known_words_lookup: dict[str, dict[str, Any]] = {}
    for src_map in (xwd_map, outline_by_word, LAYER_A_CURATED, cet4_map):
        for k, v in src_map.items():
            if isinstance(v, dict) and v.get("meaning"):
                known_words_lookup[k.lower()] = {"meaning": v["meaning"], "pos": v.get("pos", "")}

    all_keys = (
        list(outline_by_word.keys())
        + list(xwd_map.keys())
        + list(lxy_entries.keys())
        + list(LAYER_A_CURATED.keys())
        + list(CET6_UNEXPECTED_WORDS.keys())
        + list(OUTLINE_MEANING_FALLBACKS.keys())
    )
    seen_keys: set[str] = set()
    for hw in all_keys:
        if hw in seen_keys:
            continue
        seen_keys.add(hw)
        upsert_word(hw, outline_by_word.get(hw))

    cet6_all = sorted(merged_map.values(), key=lambda x: x["word"])
    cet6_delta = [w for w in cet6_all if w["examLevel"] == "cet6"]
    cet6_xwd_roots = [merged_map[r["word"]] for r in xwd_ordered if r["word"] in merged_map]
    cet6_core_dayan = [w for w in cet6_all if w["sourceTag"] in {"layerA", "layerA+B"} or w["isUnexpected"]]
    cet6_unexpected = [w for w in cet6_all if w["isUnexpected"]]
    cet6_confusable_words = [w for w in cet6_all if w["confusables"]]
    cet6_writing_upgrade = [w for w in cet6_all if w["writingUpgrade"] or w["register"] == "formal"]

    packs_meta = [
        {"id": "cet6_all", "name": "CET-6 六级全量融合词库", "track": "cet6", "isTotal": True, "words": cet6_all},
        {"id": "cet6_delta", "name": "CET-6 六级增量词（剔除四级重叠）", "track": "cet6", "isTotal": False, "words": cet6_delta},
        {"id": "cet6_xwd_roots", "name": "CET-6 高频词根核心精编（新文道词根族）", "track": "cet6", "isTotal": False, "words": cet6_xwd_roots},
        {"id": "cet6_core_dayan", "name": "CET-6 高频精编核心词（含助记/真题）", "track": "cet6", "isTotal": False, "words": cet6_core_dayan},
        {"id": "cet6_polysemy", "name": "CET-6 学术熟词生义专项", "track": "cet6", "isTotal": False, "words": cet6_unexpected},
        {"id": "cet6_writing", "name": "CET-6 写作/翻译升阶正式词", "track": "cet6", "isTotal": False, "words": cet6_writing_upgrade},
    ]

    # Emit compact JS (NO top-level localStorage IIFE!)
    print("[5/5] Writing cet6_words_data.js, cet6_phrases_data.js & cet6_ocr_audit_report.json...")
    payload_packs = {p["id"]: p for p in packs_meta}
    rules_data = build_rules_data()

    js_lines = [
        "// CET-6 六级全能词库 (自动由 scripts/build_cet6_pack.py 构建)",
        "// 纯静态数据导出，无任何顶层存储副作用。",
        'if (typeof window === "undefined") { var window = global; }',
        "window.CET6_RULES_DATA = " + json.dumps(rules_data, ensure_ascii=False, separators=(",", ":")) + ";",
        "window.CET6_VOCABULARY_PACKS = " + json.dumps(payload_packs, ensure_ascii=False, separators=(",", ":")) + ";",
    ]
    OUT_JS.write_text("\n".join(js_lines), encoding="utf-8")

    phrases_js = [
        "// CET-6 六级核心词组搭配 (自动由 scripts/build_cet6_pack.py 构建)",
        'if (typeof window === "undefined") { var window = global; }',
        "window.CET6_PHRASES = " + json.dumps(build_cet6_phrases(), ensure_ascii=False, separators=(",", ":")) + ";",
    ]
    OUT_PHRASES_JS.write_text("\n".join(phrases_js), encoding="utf-8")

    reason_counts = Counter(f["reason"] for f in outline_flagged)
    report = {
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "elapsedSec": round(time.time() - t0, 2),
        "sources": {
            "xwdPdf": str(XWD_PDF),
            "outlinePdf": str(OUTLINE_PDF),
            "lxyPdf": str(LXY_PDF),
            "cet4Baseline": str(WORDS_JS),
        },
        "counts": {
            "cet4Baseline": len(cet4_map),
            "xwdUniqueEntries": len(xwd_map),
            "xwdGreenRootBanners": xwd_banner_count,
            "outlineRawEntries": len(outline_entries),
            "lxyUniqueEntries": len(lxy_entries),
            "curatedLayerA": len(LAYER_A_CURATED),
            "cet6All": len(cet6_all),
            "cet6Delta": len(cet6_delta),
            "cet6XwdRoots": len(cet6_xwd_roots),
            "cet6OverlapWithCet4": overlap_count,
            "cet6CoreDayan": len(cet6_core_dayan),
            "cet6Polysemy": len(cet6_unexpected),
            "cet6WritingUpgrade": len(cet6_writing_upgrade),
            "cet6ConfusableWords": len(cet6_confusable_words),
            "totalUnionCet4PlusCet6": len(set(cet4_map.keys()) | set(merged_map.keys())),
            "unverifiedPhoneticCount": unverified_ipa,
            "flaggedLineCount": len(outline_flagged),
            "flaggedByReason": dict(reason_counts),
        },
        "flaggedSamples": outline_flagged[:80],
    }
    OUT_REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== BUILD COMPLETE ===")
    print(json.dumps(report["counts"], ensure_ascii=False, indent=2))
    print(f"Elapsed: {report['elapsedSec']}s | Out: {OUT_JS.name} ({OUT_JS.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
