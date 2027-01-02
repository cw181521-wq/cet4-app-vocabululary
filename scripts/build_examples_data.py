#!/usr/bin/env python3
"""
Build standalone lazy-loaded example sentence pack: examples_data.js

Sources (clean, attributed, zero bloat to words_data.js / cet6_words_data.js):
  1. Curated exam-sense examples for ALL isUnexpected === true polysemous words
     (100% coverage illustrating tested secondary/exam meanings) + high-freq gaps.
  2. Existing curated sentenceEn/sentenceCn entries in cet6_words_data.js.
  3. Open MIT-licensed CET-6 corpus (wcx1208/cet6-words) — strictly filtered to
     complete, standalone 6-22 word sentences (no '...' fragments).
  4. Open Tatoeba EN-ZH corpus (CC-BY 2.0 FR, leonsilicon export) — Traditional
     Chinese converted cleanly to Simplified Chinese via Windows LCMapStringW
     (with fallback filter on non-Windows).

Output:
  examples_data.js defining:
    window.MORPHO_EXAMPLES_MAP = { "<lowercase_word>": ["<en>", "<zh>", "<src>"] };

Quality gates enforced strictly before writing:
  - Target word (or valid English inflection) appears as whole token in EN sentence
  - Length strictly 6..22 English words
  - Clean punctuation, zero HTML/URLs/OCR garbage/ellipses
  - Globally unique English sentences (zero duplicates across unrelated words)
  - Non-empty natural Simplified Chinese translation
  - 100% coverage of isUnexpected words across words_data.js & cet6_exam_5300
  - Output file <= 1.2 MiB
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "examples_data.js"

# Local downloaded open corpora (cached in conversation scratch)
DEFAULT_SCRATCH = Path(
    r"C:\Users\Administrator\.gemini\antigravity\brain\5a031419-d063-4492-a236-9e4db5635c4a\scratch"
)
WCX_PATH = Path(os.environ.get("MORPHO_WCX_PATH", str(DEFAULT_SCRATCH / "wcx_cet6_data.js")))
TATOEBA_PATH = Path(os.environ.get("MORPHO_TATOEBA_PATH", str(DEFAULT_SCRATCH / "tatoeba_zh_en.json")))

MAX_FILE_BYTES = int(1.2 * 1024 * 1024)  # 1.2 MiB hard gate

# ---------------------------------------------------------------------------
# Priority 1: Curated exam-sense examples for ALL 114 isUnexpected words
# Each sentence specifically demonstrates the TESTED SECONDARY / EXAM sense!
# Format: word -> (en_sentence, zh_translation)
# ---------------------------------------------------------------------------
UNEXPECTED_CURATED: dict[str, tuple[str, str]] = {
    "accommodate": (
        "The new policy was revised to accommodate the needs of small businesses.",
        "新政策经过修订，以迎合和照顾小型企业的需求。",
    ),
    "address": (
        "The government must take immediate action to address the rising housing shortage.",
        "政府必须立即采取行动，解决日益严重的住房短缺问题。",
    ),
    "appreciate": (
        "Investors bought waterfront property expecting its value to appreciate steadily.",
        "投资者买下滨水房产，期待其价值能够稳步增值。",
    ),
    "assume": (
        "She agreed to assume full responsibility for coordinating the international project.",
        "她同意承担协调这项国际项目的全部责任。",
    ),
    "bear": (
        "Under the contract, the supplier must bear all transportation costs and risks.",
        "根据合同，供应商必须承担所有的运输费用和风险。",
    ),
    "bill": (
        "Lawmakers narrowly passed a bill aimed at reducing carbon emissions nationwide.",
        "立法者以微弱优势通过了一项旨在减少全国碳排放的法案。",
    ),
    "capital": (
        "Startups often struggle to raise enough capital during their first two years.",
        "初创企业在头两年往往很难筹集到足够的资金。",
    ),
    "charge": (
        "An experienced engineer was placed in charge of inspecting every bridge weekly.",
        "一名经验丰富的工程师被委派负责每周检查每一座桥梁。",
    ),
    "check": (
        "Central banks raised interest rates sharply to check runaway inflation.",
        "央行大幅加息，以遏制失控的通货膨胀。",
    ),
    "clear": (
        "Workers arrived before dawn to clear the fallen trees from the highway.",
        "工人们黎明前赶到，清除倒在高速公路上的树木。",
    ),
    "close": (
        "The panel carried out a close examination of the financial records.",
        "审查小组对这些财务记录进行了仔细严密的核查。",
    ),
    "coach": (
        "Volunteer mentors coach freshmen on effective reading strategies before final exams.",
        "志愿者导师在期末考试前辅导大一新生掌握高效的阅读策略。",
    ),
    "compromise": (
        "Cutting safety inspections would seriously compromise the reliability of the railway.",
        "削减安全检查将会严重危及铁路的可靠性。",
    ),
    "conceive": (
        "Architects tried to conceive a public library powered entirely by solar energy.",
        "建筑师们试图构想一座完全由太阳能供电的公共图书馆。",
    ),
    "content": (
        "Few scholars remain content with outdated theories when new evidence emerges.",
        "当新的证据出现时，很少有学者仍满足于过时的理论。",
    ),
    "course": (
        "Technology has dramatically reshaped global communication over the course of two decades.",
        "在二十年的进程中，科技极大地重塑了全球通信方式。",
    ),
    "court": (
        "Ignoring early warning signs means companies risk courting a major financial disaster.",
        "忽视早期预警信号意味着企业可能会招致重大的财务灾难。",
    ),
    "credit": (
        "Historians largely credit the breakthrough to decades of quiet laboratory teamwork.",
        "历史学家主要将这一突破归功于数十年默默无闻的实验室团队合作。",
    ),
    "current": (
        "A strong current of skepticism runs through the latest public opinion survey.",
        "最新的民意调查中流露出一股强烈的怀疑思潮。",
    ),
    "custom": (
        "All international passengers must declare taxable goods at airport customs upon arrival.",
        "所有国际旅客抵达时都必须在机场海关申报应税物品。",
    ),
    "deal": (
        "Local clinics struggle to deal with the sudden surge in seasonal patients.",
        "当地诊所难以应对季节性病患的突然激增。",
    ),
    "deduction": (
        "Through careful deduction from the clues, detectives identified the true source.",
        "通过对线索的周密演绎推断，侦探们找出了真正的源头。",
    ),
    "deliver": (
        "The newly elected leader promised to deliver measurable improvements in healthcare.",
        "新当选的领导人承诺在医疗保健领域兑现可衡量的改进。",
    ),
    "digest": (
        "Students need quiet time to digest complex concepts after a dense lecture.",
        "听完信息量很大的讲座后，学生需要安静的时间来领会复杂概念。",
    ),
    "discipline": (
        "Marine biology is a rapidly growing discipline with urgent environmental relevance.",
        "海洋生物学是一门发展迅速且具有紧迫环境意义的学科。",
    ),
    "engage": (
        "Universities encourage undergraduates to engage in independent research projects early.",
        "大学鼓励本科生尽早参与独立研究项目。",
    ),
    "entertain": (
        "The board refused to entertain any proposal that ignored employee safety.",
        "董事会拒绝抱有或考虑任何忽视员工安全的提议。",
    ),
    "even": (
        "Careful budgeting helps maintain an even balance between income and expenses.",
        "审慎的预算安排有助于在收支之间保持均匀的平衡。",
    ),
    "exploit": (
        "Coastal nations are working to exploit offshore wind resources more efficiently.",
        "沿海国家正在努力更高效地开发利用海上风能资源。",
    ),
    "express": (
        "The contract sets out express guidelines governing how customer data is stored.",
        "合同制定了明确清晰的准则，规定客户数据的存储方式。",
    ),
    "faculty": (
        "Regular mental exercise helps preserve the faculty of memory in later life.",
        "经常进行脑力锻炼有助于在晚年保持记忆能力。",
    ),
    "fair": (
        "The film received only fair reviews from critics despite its huge budget.",
        "尽管预算庞大，这部电影从影评人那里只获得了尚可的评价。",
    ),
    "fast": (
        "Tie the rope fast to the wooden post before the storm arrives.",
        "暴风雨来临前，把绳子牢牢系在木桩上。",
    ),
    "feature": (
        "The summer exhibition will feature rare manuscripts borrowed from European museums.",
        "夏季展览将以借自欧洲博物馆的珍稀手稿为特色亮点。",
    ),
    "figure": (
        "Economists figure that consumer spending will rebound gradually next quarter.",
        "经济学家推测，消费支出将在下个季度逐步反弹。",
    ),
    "fine": (
        "Regulators can fine manufacturers heavily for failing to report product defects.",
        "监管机构可对未报告产品缺陷的制造商处以高额罚款。",
    ),
    "firm": (
        "A consulting firm was hired to streamline the hospital's appointment system.",
        "医院聘请了一家咨询公司来简化预约系统。",
    ),
    "flat": (
        "After three months of rapid growth, retail sales suddenly went flat.",
        "经过三个月的快速增长后，零售销售额突然陷入停滞。",
    ),
    "given": (
        "Given the limited funding, the team prioritized the most urgent repairs first.",
        "考虑到资金有限，团队优先进行了最紧迫的维修工作。",
    ),
    "harbor": (
        "Some residents still harbor doubts about the safety of the chemical plant.",
        "一些居民仍然对这家化工厂的安全性心怀疑虑。",
    ),
    "interest": (
        "Long-term environmental protection serves the vital interest of future generations.",
        "长期的环境保护符合子孙后代的切身利益。",
    ),
    "issue": (
        "The ministry plans to issue updated safety regulations before the end of spring.",
        "该部门计划在春季结束前发布更新后的安全规定。",
    ),
    "last": (
        "Economists doubt whether the current boom in housing prices can last long.",
        "经济学家怀疑当前的房价繁荣能否持续很久。",
    ),
    "light": (
        "The sudden remark helped light a lively debate among the audience.",
        "这番突如其来的言论在观众中点燃了一场热烈的辩论。",
    ),
    "mean": (
        "A small gap separates the top score from the overall class mean.",
        "最高分与全班整体平均值之间的差距很小。",
    ),
    "minute": (
        "Forensic experts discovered minute traces of ink along the torn envelope.",
        "法证专家在撕开的信封边缘发现了极其微小的墨水痕迹。",
    ),
    "novel": (
        "Researchers proposed a novel approach to filtering microplastics from drinking water.",
        "研究人员提出了一种从饮用水中过滤微塑料的新颖方法。",
    ),
    "object": (
        "Many local commuters strongly object to the proposed congestion charge.",
        "许多当地通勤者强烈反对这项拟议的拥堵费。",
    ),
    "observe": (
        "All laboratory visitors must strictly observe the posted safety protocols.",
        "所有实验室访客都必须严格遵守张贴的安全规程。",
    ),
    "odds": (
        "Their aggressive pricing strategy put them directly at odds with smaller rivals.",
        "他们激进的定价策略使自己与规模较小的竞争对手产生了直接分歧。",
    ),
    "park": (
        "Please do not park delivery vans in front of the emergency exit.",
        "请不要将送货厢式货车停放在紧急出口前。",
    ),
    "plant": (
        "The automotive plant shifted half of its output to electric vehicles.",
        "这家汽车工厂将一半的产能转向了电动汽车。",
    ),
    "point": (
        "Recent survey findings point to a growing demand for flexible remote work.",
        "最近的调查结果指出，对灵活远程工作的需求正在不断增长。",
    ),
    "pool": (
        "Neighboring hospitals decided to pool their resources to buy advanced scanners.",
        "邻近的医院决定汇集资源，共同购置先进的扫描设备。",
    ),
    "post": (
        "Universities must post exam schedules online at least three weeks ahead.",
        "高校必须至少提前三周在网上公布考试时间表。",
    ),
    "present": (
        "The keynote speaker will present compelling data on renewable energy adoption.",
        "主旨演讲者将呈现有关可再生能源普及的有力数据。",
    ),
    "project": (
        "Analysts project that global electric bike sales will double within five years.",
        "分析师预计，全球电动自行车销量将在五年内翻一番。",
    ),
    "promise": (
        "Early clinical trials promise an effective alternative to conventional antibiotic therapy.",
        "早期临床试验预示着一种可替代传统抗生素疗法的有效方案。",
    ),
    "raw": (
        "Statisticians carefully clean raw data before running any predictive models.",
        "统计人员在运行任何预测模型之前都会仔细清洗原始数据。",
    ),
    "record": (
        "Automatic sensors continuously record temperature changes inside the greenhouse.",
        "自动传感器持续记录温室内发生的气温变化。",
    ),
    "refuse": (
        "Municipal trucks collect household refuse separately for recycling every Tuesday.",
        "市政卡车每周二分类收集生活垃圾以供回收利用。",
    ),
    "register": (
        "Her quiet anxiety began to register clearly in the tone of her voice.",
        "她内心隐秘的焦虑开始清晰地从说话的语气中流露出来。",
    ),
    "rest": (
        "Success in this long experiment ultimately rests on patience and careful measurement.",
        "这项漫长实验的成功最终取决于耐心和精确的测量。",
    ),
    "resume": (
        "Ferry services are expected to resume once coastal winds drop below gale force.",
        "一旦沿海风力减弱到强风以下，轮渡服务预计将恢复运行。",
    ),
    "round": (
        "Security guards make a routine round of the museum every two hours.",
        "保安人员每隔两小时对博物馆进行一次例行巡视。",
    ),
    "row": (
        "The chart compares productivity across several industries in the bottom row.",
        "该图表在底部一行比较了多个行业的生产率。",
    ),
    "safe": (
        "Original contracts are locked inside a fireproof safe in the basement office.",
        "原始合同锁在地下室办公室的一个防火保险箱里。",
    ),
    "save": (
        "Ordering materials in bulk can save the startup substantial shipping expenses.",
        "批量订购材料能为这家初创公司节省大量运费支出。",
    ),
    "scale": (
        "Developers plan to scale the pilot program across twenty additional districts.",
        "开发团队计划按比例将该试点项目推广到另外二十个地区。",
    ),
    "sentence": (
        "The judge decided to sentence the reckless driver to two years of probation.",
        "法官决定判处这名鲁莽的司机两年缓刑。",
    ),
    "share": (
        "The company plans to buy back a large share of its outstanding stock.",
        "该公司计划回购其流通股中的很大一部分股份。",
    ),
    "sign": (
        "Falling inventories are often an early sign of recovering consumer demand.",
        "库存下降往往是消费需求回暖的早期迹象。",
    ),
    "sound": (
        "Independent auditors praised the bank for maintaining sound financial reserves.",
        "独立审计机构称赞该银行维持着稳健可靠的财务储备。",
    ),
    "space": (
        "Instructors recommend spacing study sessions evenly rather than cramming overnight.",
        "教师建议将学习时段均匀隔开，而不是熬夜突击。",
    ),
    "spare": (
        "Could you spare ten minutes to review the draft before our briefing?",
        "你能在简报会前抽出十分钟帮我审阅一下初稿吗？",
    ),
    "spot": (
        "Experienced proofreaders can spot subtle factual errors within seconds.",
        "经验丰富的校对人员能在几秒钟内发现细微的事实错误。",
    ),
    "stage": (
        "Student volunteers worked together to stage a charity concert for local shelters.",
        "学生志愿者齐心协力，为当地收容所筹办了一场慈善音乐会。",
    ),
    "stand": (
        "The committee took a firm stand against lowering academic admission standards.",
        "委员会采取了坚定立场，反对降低学术录取标准。",
    ),
    "state": (
        "Applicants must state their research objectives clearly on the first page.",
        "申请人必须在第一页清楚地陈述自己的研究目标。",
    ),
    "stem": (
        "Many sleep disorders stem from irregular screen exposure late at night.",
        "许多睡眠障碍都源于深夜不规律的屏幕暴露。",
    ),
    "step": (
        "Expanding public transit is a practical step toward cutting urban traffic jams.",
        "扩大公共交通是缓解城市交通拥堵的一项切实步骤。",
    ),
    "still": (
        "The lake remained completely still under the calm autumn morning sky.",
        "在宁静的秋日清晨天空下，湖面保持着完全的静止。",
    ),
    "stock": (
        "Retailers keep extra stock on hand ahead of the busy holiday season.",
        "零售商在繁忙的假日季到来前会备好额外的库存。",
    ),
    "strain": (
        "Prolonged drought placed severe strain on regional drinking water supplies.",
        "持续的干旱给该地区的饮用水供应带来了严重压力。",
    ),
    "strand": (
        "A sudden snowstorm threatened to strand hundreds of commuters overnight.",
        "一场突如其来的暴风雪可能会让数百名通勤者滞留过夜。",
    ),
    "strike": (
        "What strikes most visitors first is the unusual quietness of the electric buses.",
        "最先给大多数游客留下深刻印象的，是电动公交车不同寻常的安静。",
    ),
    "strong": (
        "She has always been particularly strong in statistics and quantitative modeling.",
        "她在统计学和定量建模方面一直尤为擅长。",
    ),
    "subject": (
        "New aircraft wings are subjected to extreme stress tests before certification.",
        "新型机翼在获得认证前要经受极端的压力测试。",
    ),
    "suit": (
        "The software company filed a suit alleging unauthorized copying of its code.",
        "这家软件公司提起诉讼，指控其代码被未经授权复制。",
    ),
    "suspend": (
        "Airlines temporarily suspended flights to the island during the severe typhoon.",
        "强台风期间，航空公司暂时中止了飞往该岛的航班。",
    ),
    "tap": (
        "Rural startups can now tap global markets directly through digital platforms.",
        "乡村初创企业如今可以通过数字平台直接开发利用全球市场。",
    ),
    "tender": (
        "The chief accountant chose to tender his resignation after the audit report.",
        "审计报告发布后，总会计师选择正式提交辞呈。",
    ),
    "term": (
        "Economists often term this prolonged period of weak growth a stagnation phase.",
        "经济学家常把这段持续低迷的增长期称为停滞阶段。",
    ),
    "tie": (
        "Executives should tie annual bonuses directly to measurable safety outcomes.",
        "高管应将年度奖金直接与可衡量的安全绩效挂钩。",
    ),
    "time": (
        "Engineers timed the signal switches precisely to prevent rush-hour bottlenecks.",
        "工程师精确控制了信号灯切换的时间，以防止高峰时段拥堵。",
    ),
    "tip": (
        "Analysts warned that one weak harvest could tip the regional market into crisis.",
        "分析师警告称，一次歉收就可能使区域市场倾斜陷入危机。",
    ),
    "toll": (
        "Years of chronic stress can take a heavy toll on long-term memory.",
        "多年的慢性压力会对长期记忆造成沉重的代价。",
    ),
    "top": (
        "Efficiency remains the top priority for hospitals managing rising patient loads.",
        "对于应对病患量上升的医院而言，效率仍是首要任务。",
    ),
    "touch": (
        "Rising fuel expenses began to touch nearly every sector of the economy.",
        "不断上涨的燃料费用开始波及经济的几乎每一个行业。",
    ),
    "train": (
        "Medical schools train residents to communicate clearly with anxious families.",
        "医学院培养住院医师学会与焦虑的家属清晰沟通。",
    ),
    "treat": (
        "Researchers treat incomplete questionnaires carefully so they do not skew results.",
        "研究人员谨慎处理不完整的问卷，以免扭曲统计结果。",
    ),
    "trip": (
        "Careless assumptions about sample size often trip up inexperienced analysts.",
        "对样本量做出草率假设常常会让缺乏经验的分析师犯错栽跟头。",
    ),
    "value": (
        "Employers increasingly value cross-cultural communication alongside technical skills.",
        "雇主除了技术能力外，越来越重视跨文化沟通能力。",
    ),
    "view": (
        "Most sociologists view digital literacy as essential for modern civic participation.",
        "大多数社会学家将数字素养视为现代公民参与的必备条件。",
    ),
    "voice": (
        "Residents attended the town hall meeting to voice concerns about noise pollution.",
        "居民们参加了市政厅会议，表达了对噪音污染的担忧。",
    ),
    "war": (
        "Competing tech giants continue to war over talent in artificial intelligence.",
        "相互竞争的科技巨头仍在人工智能人才方面展开激烈争夺。",
    ),
    "wave": (
        "A wave of automation is reshaping routine administrative tasks across banks.",
        "一股自动化浪潮正在重塑各家银行的日常行政工作。",
    ),
    "weight": (
        "The judge gave particular weight to the eyewitness testimony during sentencing.",
        "法官在量刑时特别重视了目击者的证词。",
    ),
    "wild": (
        "Unverified rumors sparked wild fluctuations in the young company's stock price.",
        "未经证实的传言引发了这家年轻公司股价的剧烈失控波动。",
    ),
    "win": (
        "Transparent pricing helped the small brand win loyal customers very quickly.",
        "透明的定价帮助这个小品牌很快赢得了忠实顾客。",
    ),
    "wood": (
        "Local builders prefer sustainably harvested wood for energy-efficient housing frames.",
        "当地建筑商更喜欢使用可持续采伐的木材建造节能房屋框架。",
    ),
    "work": (
        "Even simple daily reminders work surprisingly well for building lasting habits.",
        "即使是简单的日常提醒，对于养成持久习惯也出人意料地奏效。",
    ),
    "yard": (
        "Containers sit stacked neatly inside the shipping yard awaiting customs clearance.",
        "集装箱整齐地堆放在货运工场内，等待海关清关。",
    ),
    "yield": (
        "Careful soil rotation helps small farms yield healthier crops every season.",
        "合理的轮作有助于小农场每一季都产出更健康的庄稼。",
    ),
}

# Bonus curated high-frequency (cetFreq >= 20) words missing from clean corpora
BONUS_CURATED: dict[str, tuple[str, str]] = {
    "aboard": (
        "Passengers were asked to keep their carry-on luggage stowed neatly aboard the ferry.",
        "乘客被要求在渡轮上将随身行李整齐存放好。",
    ),
    "accelerate": (
        "Stronger public investment could accelerate the transition toward cleaner urban transit.",
        "加大公共投资可能会加快向更清洁城市交通的转型。",
    ),
    "accordance": (
        "All laboratory waste must be disposed of strictly in accordance with safety rules.",
        "所有实验室废弃物都必须严格按照安全规定进行处理。",
    ),
    "adhere": (
        "Every contractor agreed to adhere strictly to the approved construction timeline.",
        "每家承包商都同意严格遵守已批准的施工时间表。",
    ),
    "adolescent": (
        "Adequate sleep plays a vital role in adolescent brain development and mood.",
        "充足的睡眠在青少年的大脑发育和情绪调节中起着至关重要的作用。",
    ),
    "affection": (
        "She spoke with genuine affection about the small town where she grew up.",
        "她带着真挚的喜爱谈起了自己成长的那个小镇。",
    ),
    "aircraft": (
        "Modern commercial aircraft are designed to burn far less fuel per mile.",
        "现代商用飞机的设计旨在显著降低每英里的燃油消耗。",
    ),
    "airline": (
        "The regional airline launched two direct morning flights to the coastal capital.",
        "这家区域航空公司开通了两班直飞沿海首府的早间航班。",
    ),
    "allocate": (
        "The foundation will allocate half of its annual budget to rural scholarships.",
        "该基金会将把年度预算的一半分配给乡村奖学金项目。",
    ),
    "amid": (
        "Online learning expanded rapidly amid widespread school closures across the region.",
        "在全地区学校普遍停课的背景下，在线学习迅速扩张。",
    ),
    "ancestor": (
        "Archaeologists uncovered tools crafted by our distant ancestors thousands of years ago.",
        "考古学家发掘出了数千年前我们远祖制作的工具。",
    ),
    "anticipate": (
        "Retailers hired seasonal staff early to anticipate the sharp rise in holiday orders.",
        "零售商提前雇用了季节性员工，以应对假日订单的急剧增长。",
    ),
    "arise": (
        "Unexpected technical delays often arise during the final stage of software testing.",
        "在软件测试的最后阶段，常常会出现意想不到的技术延误。",
    ),
    "assert": (
        "Economists assert that sustained education funding yields lasting gains in productivity.",
        "经济学家断言，持续的教育投入会在生产率方面带来持久收益。",
    ),
    "athlete": (
        "Every Olympic athlete follows a disciplined balance of training, nutrition, and rest.",
        "每位奥运运动员都遵循训练、营养与休息相结合的自律安排。",
    ),
    "attorney": (
        "The startup hired a specialist attorney to protect its software patents abroad.",
        "这家初创公司聘请了一名专业律师，在海外保护其软件专利。",
    ),
    "bind": (
        "Written agreements legally bind both parties to fulfill their stated obligations.",
        "书面协议在法律上约束双方履行其既定义务。",
    ),
    "bold": (
        "City planners proposed a bold redesign turning parking lots into shaded parks.",
        "城市规划者提出了一项大胆的重新设计方案，将停车场改为林荫公园。",
    ),
    "bond": (
        "Shared volunteer projects often forge a lasting bond between neighbors.",
        "共同的志愿项目往往能在邻里之间建立持久的纽带。",
    ),
    "boost": (
        "Flexible morning schedules helped boost employee morale across the entire department.",
        "灵活的早间工作安排有助于提振整个部门的员工士气。",
    ),
}

# ---------------------------------------------------------------------------
# Traditional -> Simplified helper (uses Windows native LCMapStringW if present)
# ---------------------------------------------------------------------------
_HAS_K32 = False
_k32 = None
if sys.platform == "win32":
    try:
        _k32 = ctypes.windll.kernel32
        _HAS_K32 = True
    except Exception:
        _HAS_K32 = False

VARIANT_FIXES = str.maketrans({
    "麽": "么",
    "妳": "你",
    "祂": "他",
    "牠": "它",
    "衆": "众",
    "羣": "群",
    "爲": "为",
    "說": "说",
    "裏": "里",
    "臺": "台",
    "準": "准",
    "於": "于",
    "後": "后",
    "隻": "只",
    "並": "并",
    "製": "制",
    "範": "范",
    "誌": "志",
    "蹟": "迹",
    "夥": "伙",
    "啓": "启",
    "汙": "污",
    "祕": "秘",
    "線": "线",
    "麵": "面",
    "０": "0", "１": "1", "２": "2", "３": "3", "４": "4",
    "５": "5", "６": "6", "７": "7", "８": "8", "９": "9",
})

TRAD_ONLY_MARKERS = set(
    "這們個來時說為會過還學點問開對實經長發關當機見東車書門魚鳥電風龍國體義覺應樣讓給請謝話讀買賣錯銀錢題號總線網結組統級動產進種業頭數資價運處無與從專現據準設變廣場該傳轉護識認條歷標環際規舉斷確質證驗類議響麗黨華愛雙難舊邊歡廳講調營創術織層導領優聯嚴擊務單員廠參臺萬億衛預顯願麼隻裏幹衝劃複係許紹著檸蘋卻幾課館"
)


def to_simplified(text: str) -> str:
    if not text:
        return text
    out = text
    if _HAS_K32 and _k32 is not None:
        n = _k32.LCMapStringW(0x0804, 0x02000000, text, len(text), None, 0)
        if n > 0:
            buf = ctypes.create_unicode_buffer(n)
            _k32.LCMapStringW(0x0804, 0x02000000, text, len(text), buf, n)
            out = buf.value
    out = out.translate(VARIANT_FIXES)
    return out


# ---------------------------------------------------------------------------
# Word matching & sentence quality gates
# ---------------------------------------------------------------------------
def word_forms(word: str) -> set[str]:
    w = word.lower().strip()
    forms = {
        w,
        w + "s",
        w + "es",
        w + "ed",
        w + "d",
        w + "ing",
        w + "er",
        w + "est",
        w + "ly",
    }
    if w.endswith("y") and len(w) > 2:
        stem = w[:-1]
        forms |= {stem + "ies", stem + "ied", stem + "ier", stem + "iest", stem + "ily"}
    if w.endswith("e") and len(w) > 2:
        stem = w[:-1]
        forms |= {stem + "ing", stem + "ed", stem + "er", stem + "est", stem + "ly"}
    if len(w) >= 3 and w[-1] in "bdfglmnprstz":
        last = w[-1]
        forms |= {w + last + "ed", w + last + "ing", w + last + "er", w + last + "est"}
    return forms


def token_set(en: str) -> set[str]:
    return set(re.findall(r"[a-z]+(?:-[a-z]+)*", en.lower()))


def contains_word(word: str, en: str) -> bool:
    return bool(token_set(en) & word_forms(word))


def clean_text(s: str) -> str:
    s = re.sub(r"\s+", " ", s.strip())
    # Normalize curly apostrophes to straight only where cleaner? Keep readable punctuation.
    s = s.replace("\u00a0", " ")
    return s


def is_valid_pair(en: str, zh: str) -> bool:
    if not en or not zh:
        return False
    if "..." in en or "…" in en or "..." in zh or "…" in zh:
        return False
    if not re.match(r'^[A-Z"\'\u201c]', en):
        return False
    if not re.search(r'[.?!\"\'\u201d]$', en):
        return False
    if re.search(r"https?://|www\.|<[^>]+>|\uFFFD|\[\w+\]|[\u0000-\u001f]", en):
        return False
    if re.search(r"https?://|www\.|<[^>]+>|\uFFFD|真题例句|[\u0000-\u001f]", zh):
        return False
    # Reject raw template placeholders
    if re.search(r"\b(?:I know the word|He is very|She is very|This is a word)\b", en, re.I):
        return False
    # Reject awkward Chinese spaces or zero Han chars
    if not re.search(r"[\u4e00-\u9fff]", zh):
        return False
    if len(zh.strip()) < 4:
        return False
    # Require clean word count strictly in 6..22
    wc = len(en.split())
    if not (6 <= wc <= 22):
        return False
    # Reject sentences with too few ASCII letters
    if len(re.findall(r"[A-Za-z]", en)) < 18:
        return False
    # Reject mismatched parentheses or stray HTML entities
    if en.count("(") != en.count(")") or "&amp;" in en or "&quot;" in en:
        return False
    return True


def has_unconverted_trad(zh: str) -> bool:
    return any(c in TRAD_ONLY_MARKERS for c in zh)


# Filter distracting repetitive Tatoeba character names
NOISY_NAMES = {
    "tom", "mary", "boston", "muiriel", "sami", "layla", "tatoeba", "dan",
    "john", "bob", "jim", "mayuko", "ken", "meg", "taro", "hanako", "yumi",
    "yuki", "nancy", "bill", "jane", "mike", "alice", "betty", "dick", "jack",
    "kate", "lisa", "paul", "mark", "carol", "henry", "ann", "susan", "peter",
}


def load_wordbanks() -> dict:
    node_code = r"""
const fs = require('fs'), vm = require('vm');
const g1 = { window: {} }; vm.runInNewContext(fs.readFileSync('words_data.js','utf8'), g1);
const g2 = { window: {} }; vm.runInNewContext(fs.readFileSync('cet6_words_data.js','utf8'), g2);
const w4 = g1.WORDS_DATA || g1.window.WORDS_DATA;
const exam = (g2.CET6_VOCABULARY_PACKS || g2.window.CET6_VOCABULARY_PACKS).cet6_exam_5300.words;
const out = { w4: [], c6: [] };
for (const x of w4) out.w4.push({ w: x.word, f: x.cetFreq||0, u: !!x.isUnexpected, se: x.sentenceEn||'', sc: x.sentenceCn||'' });
for (const x of exam) out.c6.push({ w: x.word, f: x.cetFreq||0, u: !!x.isUnexpected, se: x.sentenceEn||'', sc: x.sentenceCn||'' });
process.stdout.write(JSON.stringify(out));
"""
    res = subprocess.run(
        ["node", "-e", node_code],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return json.loads(res.stdout)


def load_wcx_candidates(target_words: set[str]) -> dict[str, list[tuple[int, str, str, str]]]:
    cands: dict[str, list[tuple[int, str, str, str]]] = {}
    if not WCX_PATH.exists():
        print(f"[WARN] Missing WCX corpus at {WCX_PATH}", file=sys.stderr)
        return cands
    txt = WCX_PATH.read_text(encoding="utf-8")
    m = re.search(r"const WORDS\s*=\s*", txt)
    if not m:
        return cands
    wcx, _ = json.JSONDecoder().raw_decode(txt[m.end():].lstrip())
    for x in wcx:
        w = (x.get("w") or "").lower().strip()
        if w not in target_words:
            continue
        en = clean_text(x.get("ex") or "")
        zh = clean_text(x.get("exm") or "")
        if not is_valid_pair(en, zh):
            continue
        if not contains_word(w, en):
            continue
        wc = len(en.split())
        # Prefer natural 9-16 word exam-like sentences
        score = 120 - abs(wc - 12) * 3
        if re.search(r"[。？！]$", zh):
            score += 5
        # Small bonus for academic/handbook category
        if "手册" in (x.get("c") or ""):
            score += 4
        # Slight penalty if sentence contains Chinese-translated parenthetical English name
        if re.search(r"（[A-Za-z ]+）", zh):
            score -= 6
        cands.setdefault(w, []).append((score, en, zh, "核心"))
    return cands


def load_tatoeba_candidates(target_words: set[str]) -> dict[str, list[tuple[int, str, str, str]]]:
    cands: dict[str, list[tuple[int, str, str, str]]] = {}
    if not TATOEBA_PATH.exists():
        print(f"[WARN] Missing Tatoeba corpus at {TATOEBA_PATH}", file=sys.stderr)
        return cands
    tat = json.loads(TATOEBA_PATH.read_text(encoding="utf-8"))

    # Build inverse index form -> words for fast scanning
    form_to_words: dict[str, list[str]] = {}
    for w in target_words:
        for f in word_forms(w):
            form_to_words.setdefault(f, []).append(w)

    # First pass: collect valid simplified EN-ZH pairs
    for _, zh_raw, _, en_raw in tat:
        en = clean_text(en_raw)
        if not (6 <= len(en.split()) <= 22):
            continue
        toks = token_set(en)
        # Skip noisy proper-name sentences unless nothing else exists later
        if toks & NOISY_NAMES:
            continue
        # Only convert zh if at least one target word appears in en
        matched_words: set[str] = set()
        for t in toks:
            ws = form_to_words.get(t)
            if ws:
                matched_words.update(ws)
        if not matched_words:
            continue
        zh = clean_text(to_simplified(zh_raw))
        if not _HAS_K32 and has_unconverted_trad(zh):
            continue
        if not is_valid_pair(en, zh):
            continue
        # Reject English leftovers inside zh (e.g. "Mayuko" or untranslated names)
        if re.search(r"[A-Za-z]{4,}", zh):
            continue
        # Reject awkward leading/trailing quotes mismatches
        if en.count('"') % 2 != 0:
            continue
        wc = len(en.split())
        score = 100 - abs(wc - 11) * 3
        if re.search(r"[。？！]$", zh):
            score += 6
        if en.endswith("."):
            score += 3
        # Slight penalty for very short/casual interjections or exclamations
        if en.endswith("!"):
            score -= 6
        # Prefer formal/useful third-person or general statements over "I ..."
        if re.match(r"^(I|My|We|You|He|She)\b", en):
            score -= 2
        # Keep top few candidates per word bounded for deterministic speed & memory
        for w in matched_words:
            lst = cands.setdefault(w, [])
            lst.append((score, en, zh, "Tatoeba"))

    # Deterministically sort and cap per word
    for w, lst in cands.items():
        lst.sort(key=lambda t: (-t[0], t[1]))
        del lst[16:]
    return cands


def build() -> None:
    wb = load_wordbanks()
    unexp_set = {x["w"].lower().strip() for x in wb["w4"] + wb["c6"] if x["u"]}
    freq_map: dict[str, int] = {}
    for x in wb["w4"] + wb["c6"]:
        k = x["w"].lower().strip()
        freq_map[k] = max(freq_map.get(k, 0), int(x["f"] or 0))
    freq10_set = {w for w, f in freq_map.items() if f >= 10}
    all_set = set(freq_map.keys())

    # Sanity check: 100% of unexpected words exist in UNEXPECTED_CURATED
    missing_unexp = sorted(unexp_set - set(UNEXPECTED_CURATED))
    if missing_unexp:
        raise RuntimeError(f"Missing curated exam-sense entries for unexpected words: {missing_unexp}")

    result: dict[str, list[str]] = {}
    used_en: set[str] = set()

    def try_add(w: str, en: str, zh: str, src: str) -> bool:
        en_norm = en.lower()
        if w in result:
            return False
        if en_norm in used_en:
            return False
        if not is_valid_pair(en, zh):
            return False
        if not contains_word(w, en):
            return False
        result[w] = [en, zh, src]
        used_en.add(en_norm)
        return True

    # Tier 1: ALL isUnexpected words (exam-sense curated)
    for w in sorted(unexp_set):
        en, zh = UNEXPECTED_CURATED[w]
        if not try_add(w, clean_text(en), clean_text(zh), "精选"):
            raise RuntimeError(f"Curated unexpected entry failed gate: {w} -> {en}")

    # Tier 2: Existing curated sentences in cet6_words_data.js
    for x in sorted(wb["c6"], key=lambda r: r["w"].lower()):
        w = x["w"].lower().strip()
        se, sc = clean_text(x["se"]), clean_text(x["sc"])
        if se and sc and w not in result:
            try_add(w, se, sc, "精选")

    # Tier 2b: Bonus curated high-frequency gap-fillers
    for w in sorted(BONUS_CURATED):
        if w in all_set and w not in result:
            en, zh = BONUS_CURATED[w]
            try_add(w, clean_text(en), clean_text(zh), "精选")

    remaining = all_set - set(result)

    # Load open corpora candidates
    wcx_cands = load_wcx_candidates(remaining)
    tat_cands = load_tatoeba_candidates(remaining)

    # Combine candidate pools per word (prefer wcx MIT academic sentences, then Tatoeba)
    pool: dict[str, list[tuple[int, str, str, str]]] = {}
    for w in remaining:
        lst: list[tuple[int, str, str, str]] = []
        if w in wcx_cands:
            lst.extend(wcx_cands[w])
        if w in tat_cands:
            lst.extend(tat_cands[w])
        if lst:
            lst.sort(key=lambda t: (-t[0], t[3], t[1]))
            pool[w] = lst

    # Scarcity + priority assignment:
    # Assign words with Priority (freq>=10 first, then fewer candidates, then higher freq, then alpha)
    order = sorted(
        pool.keys(),
        key=lambda w: (
            0 if w in freq10_set else 1,
            len(pool[w]),
            -freq_map.get(w, 0),
            w,
        ),
    )
    for w in order:
        for _, en, zh, src in pool[w]:
            if try_add(w, en, zh, src):
                break

    # ------------------------------------------------------------------
    # Quality gates & audit verification
    # ------------------------------------------------------------------
    seen_en_check: set[str] = set()
    src_counts: Counter[str] = Counter()
    wc_min, wc_max = 999, 0
    for w, arr in result.items():
        assert isinstance(arr, list) and len(arr) == 3, f"Bad entry shape: {w}"
        en, zh, src = arr
        assert is_valid_pair(en, zh), f"Invalid pair for {w}: {en} | {zh}"
        assert contains_word(w, en), f"Target word missing in sentence for {w}: {en}"
        key_en = en.lower()
        assert key_en not in seen_en_check, f"Duplicate sentence detected: {en}"
        seen_en_check.add(key_en)
        wc = len(en.split())
        wc_min = min(wc_min, wc)
        wc_max = max(wc_max, wc)
        src_counts[src] += 1

    unexp_cov = len(unexp_set & set(result))
    freq10_cov = len(freq10_set & set(result))
    assert unexp_cov == len(unexp_set), f"Unexpected coverage {unexp_cov}/{len(unexp_set)}"
    assert freq10_cov >= 2000, f"cetFreq>=10 coverage too low: {freq10_cov}"

    # Deterministic sorted JSON output
    ordered_map = {k: result[k] for k in sorted(result)}
    payload = json.dumps(ordered_map, ensure_ascii=False, separators=(",", ":"))
    header = (
        "/* MorphoSyntax Pro standalone lazy-loaded example pack (examples_data.js)\n"
        " * Format: window.MORPHO_EXAMPLES_MAP = { \"word\": [en, zh, src] }\n"
        " * Sources: Curated exam-sense examples (精选); MIT wcx1208/cet6-words (核心);\n"
        " *          Tatoeba EN-ZH CC-BY 2.0 FR via leonsilicon export (Tatoeba).\n"
        " */\n"
        'if (typeof window === "undefined") { var window = global; }\n'
        "window.MORPHO_EXAMPLES_MAP = "
    )
    js_content = header + payload + ";\n"
    raw_bytes = js_content.encode("utf-8")
    assert len(raw_bytes) <= MAX_FILE_BYTES, f"Output too large: {len(raw_bytes)} > {MAX_FILE_BYTES}"

    OUT_PATH.write_bytes(raw_bytes)
    sha = hashlib.sha256(raw_bytes).hexdigest()

    print(f"Wrote {OUT_PATH.name}: {len(raw_bytes):,} bytes ({len(raw_bytes)/1024:.1f} KiB, SHA-256={sha[:16]}...)")
    print(f"Total unique entries: {len(ordered_map)} / {len(all_set)} ({len(ordered_map)/len(all_set)*100:.1f}%)")
    print(f"Priority 1 (isUnexpected): {unexp_cov} / {len(unexp_set)} (100.0%)")
    print(f"Priority 2 (cetFreq >= 10): {freq10_cov} / {len(freq10_set)} ({freq10_cov/len(freq10_set)*100:.1f}%)")
    print(f"Sentence word count range: {wc_min}..{wc_max}")
    print(f"Source breakdown: {dict(src_counts)}")
    missing_f10 = sorted(freq10_set - set(ordered_map))
    print(f"Missing cetFreq>=10 count: {len(missing_f10)}, sample: {missing_f10[:15]}")


if __name__ == "__main__":
    build()
