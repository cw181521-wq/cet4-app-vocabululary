#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Single source of truth for soft-hidden basic vocabulary (B1 + B2 concrete words).

Rules:
  - Words marked isUnexpected (熟词生义) are ALWAYS protected (never marked isBasic).
  - B3_PROTECTED_WORDS (high-frequency academic / reading / root-anchor words) are ALWAYS protected.
  - Only unambiguous elementary/junior-high daily words (B1) and concrete everyday B2 nouns
    (B2_CONCRETE_WORDS) are marked isBasic=True.
"""
from __future__ import annotations

B1_WORDS: set[str] = {
    # Pronouns / numbers / time / months / days / weather / colors
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
    "eighteen", "nineteen", "twenty", "thirty", "forty", "fifty", "sixty", "seventy",
    "eighty", "ninety", "hundred", "thousand", "million", "first", "third", "fourth", "fifth",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "january", "february", "march", "april", "june", "july", "august", "september",
    "october", "november", "december",
    "summer", "autumn", "winter", "season", "weather", "sun", "sunny", "rain", "rainy",
    "snow", "snowy", "wind", "windy", "cloud", "cloudy", "foggy", "stormy", "hot", "cold",
    "warm", "cool",
    "red", "blue", "green", "yellow", "black", "white", "pink", "orange", "purple",
    "brown", "grey", "gray", "color", "colour",
    "today", "tomorrow", "yesterday", "morning", "afternoon", "evening", "night", "noon",
    "hour", "clock", "birthday", "holiday", "weekend",
    # Family / basic people / jobs
    "family", "father", "dad", "mother", "mom", "mum", "parent", "brother", "sister",
    "uncle", "aunt", "cousin", "grandpa", "grandma", "grandfather", "grandmother",
    "granddaughter", "grandson", "baby", "boy", "girl", "child", "kid", "man", "woman",
    "friend", "classmate", "neighbour", "neighbor", "daughter", "wife", "husband",
    "teacher", "student", "doctor", "nurse", "driver", "farmer", "worker", "cook",
    "singer", "dancer", "actor", "actress", "policeman", "king", "queen", "pilot",
    "artist", "writer", "fisherman", "chairman", "pupil",
    # School / stationery / sports / media
    "school", "class", "classroom", "grade", "desk", "chair", "blackboard", "notebook",
    "laptop", "pen", "pencil", "ruler", "eraser", "rubber", "bag", "schoolbag", "box",
    "map", "card", "picture", "photo", "paper", "song", "music", "math", "maths",
    "english", "chinese", "lesson", "homework", "library", "playground", "computer",
    "tv", "radio", "television", "telephone", "camera", "lamp", "key", "bell", "flag",
    "toy", "doll", "kite", "ball", "football", "basketball", "baseball", "tennis",
    "chess", "sport", "team", "chalk", "quiz", "crayon",
    # Home / clothes / daily objects
    "home", "house", "bedroom", "bathroom", "kitchen", "garden", "door", "window",
    "wall", "floor", "roof", "bed", "sofa", "fridge", "cup", "glass", "bowl", "plate",
    "spoon", "fork", "knife", "chopstick", "bottle", "basket", "towel", "soap", "brush",
    "mirror", "shoe", "sock", "hat", "cap", "coat", "shirt", "sweater", "jacket",
    "dress", "skirt", "pants", "trousers", "shorts", "jeans", "scarf", "glove",
    "clothes", "curtain", "candle", "coin", "drum", "umbrella", "violin", "furniture",
    # Food / drink / fruit / veg
    "food", "drink", "eat", "breakfast", "lunch", "dinner", "supper", "rice", "noodle",
    "bread", "cake", "egg", "meat", "beef", "pork", "chicken", "fish", "soup", "milk",
    "tea", "coffee", "juice", "water", "coke", "cola", "ice", "cream", "candy", "sugar",
    "salt", "sweet", "sour", "hungry", "thirsty", "delicious", "yummy", "cheese",
    "chocolate", "dish", "fruit", "apple", "banana", "pear", "peach", "grape",
    "watermelon", "strawberry", "lemon", "vegetable", "potato", "tomato", "carrot",
    "onion", "bean", "pea", "cabbage", "corn", "salad", "sandwich", "hamburger", "pizza",
    "pie",
    # Animals / basic nature / places
    "animal", "cat", "dog", "pig", "cow", "ox", "bull", "sheep", "lamb", "goat", "horse",
    "duck", "goose", "hen", "cock", "rooster", "bird", "bee", "ant", "butterfly",
    "rabbit", "mouse", "rat", "tiger", "lion", "bear", "monkey", "elephant", "panda",
    "zebra", "giraffe", "fox", "wolf", "deer", "frog", "snake", "whale", "shark", "pet",
    "zoo", "wing", "tail", "camel", "bamboo",
    "tree", "flower", "grass", "leaf", "forest", "river", "lake", "sea", "ocean", "beach",
    "island", "mountain", "hill", "rock", "sand", "earth", "sky", "moon", "fire", "smoke",
    "city", "town", "village", "street", "road", "bridge", "shop", "store", "supermarket",
    "market", "hospital", "hotel", "restaurant", "cinema", "museum", "station", "airport",
    "factory", "farm", "rainbow", "stone", "church", "coast", "country",
    # Transport
    "car", "bus", "bike", "bicycle", "train", "plane", "airplane", "aeroplane", "ship",
    "boat", "taxi", "subway", "truck", "van", "ride", "drive", "fly", "walk", "jump",
    "swim", "climb", "sit", "sleep", "wake",
    # Body parts & basic illness
    "body", "head", "hair", "face", "eye", "ear", "nose", "mouth", "tooth", "teeth",
    "lip", "tongue", "neck", "shoulder", "arm", "hand", "finger", "chest", "stomach",
    "leg", "knee", "foot", "feet", "toe", "heart", "blood", "skin", "bone", "cough",
    "fever", "pain", "ache", "cancer", "headache", "flu", "ill", "sick",
    # Ultra-basic everyday verbs / adjs / adverbs / misc
    "add", "afraid", "again", "ago", "agree", "alive", "along", "already", "always",
    "another", "answer", "any", "anyone", "anything", "anyway", "anywhere", "arrive",
    "asleep", "awake", "away", "bad", "begin", "behind", "below", "beside", "best",
    "better", "between", "big", "blind", "born", "borrow", "both", "brave", "bread",
    "bright", "bring", "build", "building", "burn", "busy", "buy", "by", "bye", "camp",
    "care", "careful", "carefully", "careless", "carry", "catch", "cent", "centre",
    "center", "cheap", "cheat", "cheer", "choose", "circle", "clap", "clean", "clever",
    "club", "collect", "comfortable", "concert", "conversation", "copy", "corner",
    "count", "crazy", "cruel", "cry", "cute", "cut", "dance", "dare", "dark", "date",
    "dear", "diary", "dirty", "do", "dollar", "draw", "drawing", "dream", "dry", "during",
    "early", "east", "easy", "eight", "else", "empty", "enjoy", "every", "everyone",
    "everything", "everywhere", "excellent", "except", "excite", "excited", "exciting",
    "excuse", "exercise", "expensive", "fact", "false", "famous", "fan", "far", "fast",
    "fat", "favorite", "favourite", "feed", "feel", "feeling", "festival", "fetch", "few",
    "fifteen", "fight", "fill", "film", "find", "finish", "fix", "follow", "foreign",
    "foreigner", "forget", "fresh", "friendly", "friendship", "from", "front", "full",
    "fun", "funny", "future", "gift", "glad", "go", "good", "gramme", "great", "grow",
    "guess", "gun", "habit", "happen", "happy", "hate", "have", "healthy", "heavy",
    "hello", "help", "helpful", "here", "hi", "high", "hobby", "hold", "honest", "hope",
    "huge", "humorous", "hurry", "hurt", "interesting", "invite", "job", "join", "keep",
    "kill", "kind", "kiss", "knock", "know", "late", "laugh", "learn", "learning",
    "leave", "left", "lend", "like", "listen", "little", "live", "living", "long", "look",
    "lose", "loud", "love", "lovely", "low", "lucky", "make", "many", "meet", "middle",
    "miss", "mistake", "money", "month", "more", "most", "move", "much", "name", "near",
    "never", "new", "news", "next", "nice", "noise", "noisy", "none", "north", "nothing",
    "now", "number", "often", "ok", "okay", "old", "only", "open", "other", "our", "out",
    "outside", "own", "page", "pair", "pardon", "party", "pass", "pay", "people",
    "person", "phone", "pick", "place", "play", "please", "polite", "poor", "pretty",
    "prize", "pull", "push", "put", "quarter", "quick", "quickly", "quiet", "read",
    "reading", "ready", "really", "remember", "rich", "right", "ring", "sad", "same",
    "say", "science", "see", "sell", "send", "sex", "shopping", "short", "should",
    "shout", "show", "shut", "side", "sing", "size", "slow", "slowly", "small", "smart",
    "smell", "smile", "soft", "some", "something", "somewhere", "soon", "sorry", "south",
    "speak", "spend", "sport", "start", "stay", "stop", "story", "straight", "study",
    "sure", "tall", "taste", "teach", "tell", "test", "thank", "then", "there", "thin",
    "thing", "think", "throw", "ticket", "tired", "together", "ton", "tonight", "too",
    "tour", "tourist", "travel", "true", "try", "ugly", "under", "understand", "up", "us",
    "use", "usually", "very", "visit", "wait", "want", "wash", "watch", "way", "weak",
    "wear", "week", "welcome", "west", "wet", "what", "when", "where", "which", "while",
    "who", "why", "wide", "will", "winner", "wish", "with", "without", "wonderful",
    "word", "world", "worry", "worse", "worst", "write", "writing", "wrong", "year",
    "yes", "yet", "young", "aloud", "among", "before", "boring", "bowl", "break", "cost",
    "cross", "drop", "end", "ever", "fear", "for", "exam", "examination",
}

B2_CONCRETE_WORDS: set[str] = {
    "ceiling", "dentist", "dialogue", "dictionary", "drawer", "gentleman", "greeting",
    "guitar", "gym", "gymnasium", "hall", "ham", "handsome", "handwriting", "hero",
    "hole", "inch", "ink", "keyboard", "lab", "litter", "magazine", "mathematics",
    "metre", "mile", "movie", "overcoat", "package", "passport", "penny", "photograph",
    "picnic", "pocket", "poem", "pond", "pop", "postcard", "postman", "purse", "railway",
    "robot", "rope", "rose", "rubbish", "sausage", "score", "screen", "seat", "shelf",
    "shower", "silver", "skate", "sleepy", "speaker", "storm", "sweep", "tale", "tape",
    "tent", "theatre", "thread", "tidy", "tiny", "toilet", "tool", "tower", "underground",
    "upstairs", "used", "video", "visitor", "volleyball", "website", "weekday", "wheat",
    "wheel", "wine",
}

B3_PROTECTED_WORDS: set[str] = {
    "absent", "accept", "achieve", "action", "active", "activity", "advantage",
    "advertisement", "advice", "advise", "afford", "agreement", "airline", "allow",
    "ancient", "appear", "area", "article", "attention", "available", "avoid", "basic",
    "beat", "believe", "besides", "bitter", "board", "breathe", "business", "cancel",
    "cause", "century", "certain", "chance", "change", "choice", "clear", "communicate",
    "communication", "compare", "competition", "complete", "composition", "condition",
    "conference", "connect", "consider", "continue", "control", "correct", "courage",
    "create", "culture", "dangerous", "decide", "decision", "deep", "degree", "depend",
    "describe", "develop", "development", "difference", "direct", "discover", "discuss",
    "discussion", "disease", "disturb", "doubt", "drug", "education", "effort",
    "electricity", "encourage", "energy", "engineer", "environment", "especially",
    "event", "expect", "experience", "explain", "express", "fail", "focus", "force",
    "form", "general", "government", "grammar", "guard", "guide", "health", "history",
    "honour", "honor", "human", "idea", "imagine", "important", "impossible", "improve",
    "include", "increase", "industry", "influence", "information", "instead",
    "instrument", "international", "internet", "interview", "introduce", "invent",
    "invention", "judge", "knowledge", "labour", "labor", "language", "leader", "manage",
    "material", "meaning", "medical", "medicine", "member", "memory", "mention", "method",
    "modern", "national", "natural", "nature", "necessary", "normal", "notice", "offer",
    "office", "operate", "opinion", "order", "patient", "perfect", "period", "plan",
    "police", "policy", "population", "position", "possible", "power", "practice",
    "prefer", "prepare", "pressure", "prevent", "price", "private", "probably", "problem",
    "produce", "product", "program", "progress", "project", "promise", "protect", "prove",
    "provide", "public", "purpose", "quality", "question", "raise", "reach", "real",
    "realize", "reason", "receive", "recent", "reduce", "refuse", "regret", "remain",
    "remove", "repair", "repeat", "report", "require", "research", "result", "return",
    "review", "risk", "role", "rule", "satisfy", "science", "search", "secret", "seem",
    "sense", "separate", "serious", "serve", "service", "several", "shape", "share",
    "similar", "simple", "single", "situation", "skill", "social", "society", "solve",
    "special", "spirit", "spread", "standard", "strict", "structure", "style", "succeed",
    "success", "successful", "suggest", "suggestion", "support", "suppose", "surface",
    "surprise", "survey", "system", "technology", "total", "trade", "tradition",
    "traditional", "treat", "trust", "truth", "unless", "valuable", "value", "various",
    "warn", "waste", "wealth", "whether", "whole", "worth", "example", "enough", "enter",
    "enemy", "double", "die", "danger", "crowded", "college", "common", "company", "art",
    "ability",
    # Extra B2 academic/reading terms explicitly kept
    "dismiss", "divide", "duty", "electric", "examine", "experiment", "gesture",
    "insist", "instruction", "intention", "introduction", "license", "marriage",
    "monitor", "nervous", "operation", "pacific", "passage", "pioneer", "plain",
    "pleasant", "pleasure", "plenty", "praise", "president", "primary", "prison",
    "prisoner", "pronounce", "pronunciation", "proper", "punish", "rapid", "recite",
    "regard", "relation", "reply", "retell", "safety", "seldom", "servant", "silence",
    "silent", "smooth", "solid", "speech", "supply", "symbol", "task", "temperature",
    "terrible", "traffic", "translate", "treatment", "unit", "vehicle", "victory",
    "weigh", "wise", "wound",
}

BASIC_FILTER_SET: set[str] = (B1_WORDS | B2_CONCRETE_WORDS) - B3_PROTECTED_WORDS


def is_basic_word(word: str, is_unexpected: bool = False) -> bool:
    if is_unexpected:
        return False
    wl = (word or "").strip().lower()
    return wl in BASIC_FILTER_SET
