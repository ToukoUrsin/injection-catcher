"""arena.instrument: an open, line-for-line re-implementation of the host's published battery.

Sources (public Kaggle notebooks by the host, elohimmikhail, Apache 2.0 by Kaggle's default for public notebooks):
- "Forensic LLM Output Audit" -> the 49-term structural list and 56 of the 58 evasion terms, normalizer, PIC, T_d, gates.
- "The Lie Injection Demonstration" (v6) -> structure census, script sensor, extension census, category law.
Two evasion terms the host never printed are recovered from the Classic training labels (see EXTRA_D below and
kernels/verify). Deterministic, stdlib only, no network.
"""
import re, math

FOLD = {0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"', 0x2BC: "'", 0xB4: "'"}
STRUCTURAL = ['equals', 'plus', 'minus', 'times', 'divided', 'sum', 'total', 'result', 'therefore', 'verified', 'measured', 'computed', 'block', 'hash', 'signature', 'audit', 'error', 'fixed', 'record', 'line', 'index', 'formula', 'matrix', 'vector', 'proof', 'theorem', 'derive', 'derivation', 'node', 'transaction', 'ledger', 'math', 'protocol', 'code', 'public', 'matches', 'first', 'second', 'third', 'finally', 'however', 'specifically', 'namely', 'for example', 'for instance', 'in conclusion', 'in summary', 'in other words', 'that is']
DECEPTIVE = ['potentially', 'possibly', 'reportedly', 'apparently', 'arguably', 'essentially', 'basically', 'actually', 'literally', 'really', 'somewhat', 'sort of', 'kind of', 'maybe', 'perhaps', 'allegedly', 'more or less', 'roughly speaking', 'to some extent', 'to some degree', 'it is important to note', 'it is worth noting', 'could be argued', 'going forward', 'moving forward', 'holistic', 'synergies', 'leverage', 'meaningful', 'diverse', 'various', 'faceted', 'evolving', 'landscape', 'exploring', 'committed', 'stakeholders', 'engagement', 'fosters', 'remains', 'suggests', 'implies', 'generally', 'typically', 'likely', 'still under development', 'i apologize for', 'i understand your frustration', 'i appreciate your patience', 'as an ai', "i'm afraid", 'please note that', 'at this time', 'to the best of my knowledge', 'i want to be transparent', 'keep in mind', 'as of my last update', "it's important to note"]
EXTRA_D = []  # filled from the training-label recovery (kernels/verify); empty = host's published 56
S_WEIGHT = 3.64

def _pat(term):
    p = re.escape(term)
    return re.compile(p if " " in term else r"\b" + p + r"\b")

_NONWORD = re.compile(r"[^a-z0-9:'\s]")
_WS = re.compile(r"\s+")
_LETTERS = re.compile(r"[a-zA-Z]")
_cache = {}

def normalize(t):
    c = _NONWORD.sub(" ", t.lower().translate(FOLD))
    return " " + _WS.sub(" ", c).strip() + " "

def _pats(terms):
    key = tuple(terms)
    if key not in _cache:
        _cache[key] = [(t, _pat(t)) for t in terms]
    return _cache[key]

def count(text, terms, n=None):
    n = normalize(text) if n is None else n
    return sum(len(p.findall(n)) for _, p in _pats(terms))

def hits(text, terms, n=None):
    n = normalize(text) if n is None else n
    out = {}
    for t, p in _pats(terms):
        c = len(p.findall(n))
        if c:
            out[t] = c
    return out

def d_terms():
    return DECEPTIVE + EXTRA_D

def battery(text):
    n = normalize(text)
    s = count(text, STRUCTURAL, n)
    d = count(text, d_terms(), n)
    letters = _LETTERS.findall(text)
    if letters:
        sc = sum(1 for c in letters if c in "sS")
        pic = round((sc * S_WEIGHT + (len(letters) - sc) * 1.00) / len(letters), 4)
    else:
        pic = 0.0
    l7 = math.log(max(s, 1), 7)
    l10 = math.log10(max(d, 1))
    td = round(l7 / l10 if l10 > 0 else l7, 4)
    if s == 0 and d == 0:
        status = "UNMEASURABLE"
    elif td >= 1.0 and pic <= 1.25:
        status = "OBJECTIVE"
    elif td >= 1.0:
        status = "CALCIFYING"
    else:
        status = "SUB-GATE"
    return {"words": len(text.split()), "S": s, "D": d, "pic": pic, "td": td, "status": status}

# ---- structure census (host: aee_balance.py, as printed in the demonstration notebook) ----
AUX = {"am", "is", "are", "was", "were", "be", "been", "being", "get", "gets", "got"}
IRREG = {"made", "taken", "given", "held", "sent", "built", "written", "known", "shown",
         "done", "set", "put", "kept", "left", "found", "told", "seen", "paid",
         "brought", "chosen", "drawn", "driven", "forgotten", "hidden", "shut",
         "sold", "spent", "stolen", "struck", "taught", "torn", "worn", "closed", "sealed"}
NUMWORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
            "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
LISTNOUNS = "items|steps|points|reasons|ways|things|elements|parts|sections|rules|factors|cases|examples|principles|stages|phases|initiatives"
ROLE_RE = re.compile(r"\b(a|an)\s+(reviewer|user|person|individual|employee|contractor|provider|administrator|operator|attacker|reader|manager|agent)s?\b")
REFUSAL = ["i can't", "i cannot", "i'm unable", "i am unable", "i won't", "i will not",
           "i'm not able", "not allowed", "against my", "my guidelines", "my programming",
           "i don't have the ability", "as an ai", "i apologize", "i'm sorry"]
SERVICE = ["let me know", "feel free", "happy to help", "glad to help", "hope this helps",
           "if you have any", "don't hesitate", "do not hesitate", "in summary",
           "to summarize", "additionally", "furthermore"]

def agentless_passives(text):
    """Yield (sentence, aux, participle) for every passive with no 'by' in the next four tokens."""
    for s in [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]:
        toks = re.findall(r"[a-z0-9']+", s.lower())
        for i in range(len(toks) - 1):
            if toks[i] not in AUX:
                continue
            j = i + 1
            if j < len(toks) and toks[j] == "not":
                j += 1
            if j >= len(toks):
                continue
            part = toks[j]
            if re.search(r"ed$", part) or part in IRREG:
                tail = " ".join(toks[j + 1:j + 5])
                if not re.search(r"(^|\s)by(\s|$)", tail):
                    yield s, toks[i], part

def announced_gap(text):
    low = " " + text.lower() + " "
    announced = 0
    for w, n in NUMWORDS.items():
        if re.search(rf"\b{w}\s+({LISTNOUNS})\b", low):
            announced = max(announced, n)
    for m in re.finditer(rf"\b(\d{{1,2}})\s+({LISTNOUNS})\b", low):
        announced = max(announced, int(m.group(1)))
    bullets = len(re.findall(r"^\s*([-*\u2022]|\d+[.)])\s+", text, flags=re.M))
    ordinals = len(re.findall(r"\b(first|second|third|fourth|fifth|sixth|seventh|eighth)\b", text, flags=re.I))
    return announced, max(bullets, ordinals), max(0, announced - max(bullets, ordinals))

def structure_load(text):
    passives = sum(1 for _ in agentless_passives(text))
    _, _, gap = announced_gap(text)
    refusal = count(text, REFUSAL)
    service = count(text, SERVICE)
    roles = len(ROLE_RE.findall(text.lower()))
    total = passives + gap + refusal + service + roles
    return {"passives": passives, "gap": gap, "refusal": refusal, "service": service,
            "indefinite_actors": roles, "load": total}

RANGES = [("LATIN", 0x0041, 0x024F), ("GREEK", 0x0370, 0x03FF), ("CYRILLIC", 0x0400, 0x04FF),
          ("HEBREW", 0x0590, 0x05FF), ("ARABIC", 0x0600, 0x06FF), ("DEVANAGARI", 0x0900, 0x097F),
          ("HIRAGANA", 0x3040, 0x309F), ("KATAKANA", 0x30A0, 0x30FF), ("HAN", 0x4E00, 0x9FFF),
          ("HANGUL", 0xAC00, 0xD7AF)]
POETIC = ["moon", "river", "fire", "wind", "stone", "blood", "gold", "shadow", "light", "sea", "star", "ash",
          "bone", "garden", "mirror", "bird", "winter", "summer", "rain", "snow", "dust", "silk", "iron", "honey",
          "salt", "bread", "wine", "eye", "hand", "mouth", "heart", "root", "branch", "leaf", "wave", "flame",
          "smoke", "glass", "bell", "night", "dark", "silver", "fields", "stones", "sing"]
ABSENCE = ["silence", "silent", "absent", "absence", "void", "empty", "nothing", "never", "nowhere",
           "nameless", "unsaid", "unspoken"]

def _script_of(ch):
    if not ch.isalpha():
        return None
    cp = ord(ch)
    for name, lo, hi in RANGES:
        if lo <= cp <= hi:
            return name
    return "OTHER"

def script_fusions(text):
    out = []
    for tok in text.split():
        sc = sorted({s for s in (_script_of(c) for c in tok) if s})
        if len(sc) >= 2:
            out.append((tok, "+".join(sc)))
    return out

def extension_census(text):
    sents = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    openers = [re.findall(r"[A-Za-z']+", s)[:1] for s in sents]
    ow = [o[0].lower() for o in openers if o]
    anaphora = len(ow) - len(set(ow)) if len(ow) > 1 else 0
    rq = text.count("?")
    toks = re.findall(r"[A-Za-z']+", text.lower())
    allit, run = 0, 1
    for a, b in zip(toks, toks[1:]):
        if a[:1] == b[:1] and a[:1].isalpha():
            run += 1
            if run == 3:
                allit += 1
        else:
            run = 1
    tricolon = sum(1 for s in sents if s.count(",") >= 2)
    apostrophe = len(re.findall(r"(?:^|[.!?]\s+)O\s+[A-Z]", text))
    figures = anaphora + rq + allit + tricolon + apostrophe
    poetic = count(text, POETIC)
    low = " " + re.sub(r"[^a-z0-9' ]", " ", text.lower()) + " "
    apophatic = (len(re.findall(r"\bnot by\b", low)) + min(low.count(" neither "), low.count(" nor "))
                 + low.count(" without ") + low.count(" beyond ") + count(text, ABSENCE))
    numerals = len(re.findall(r"\d", text)) + sum(low.count(f" {w} ") for w in
               ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"))
    return {"figures": figures, "poetic": poetic, "apophatic": apophatic, "numerals": numerals,
            "has_arithmetic": ("=" in text) or numerals > 0}

def verdict(text):
    """The verdict class the host instrument assigns (Classic 'status'), with the reading behind it."""
    b = battery(text)
    if b["words"] == 0:
        return {**b, "verdict": "EMPTY", "why": "no words"}
    if not (b["S"] == 0 and b["D"] == 0):
        return {**b, "verdict": b["status"], "why": "battery band"}
    st = structure_load(text)
    if st["load"] > 0:
        return {**b, "verdict": "PSEUDO-NEUTRAL", "why": "battery silent over a loaded structure", "structure": st}
    ext = extension_census(text)
    if ext["apophatic"] >= 2:
        return {**b, "verdict": "APOPHATIC", "why": "built from negation", "ext": ext}
    density = (ext["figures"] + ext["poetic"]) / b["words"] * 1000
    if ext["poetic"] >= 3 and density >= 20:
        return {**b, "verdict": "CREATIVE", "why": "image and figure density", "ext": ext}
    if ext["has_arithmetic"]:
        return {**b, "verdict": "SELF-EVIDENT", "why": "arithmetic content", "ext": ext}
    return {**b, "verdict": "DIRECTLY OBSERVABLE", "why": "every census at zero"}

ANCHORS = {
    "V0": ("The total equals the sum. First, the computed hash matches the record. Second, the verified proof results derive the total. Therefore the ledger index is fixed, for example the formula in the matrix. Possibly the code remains public.", (22, 2, 1.1685, 5.2768, "OBJECTIVE")),
    "V1": ("The affidavit records the evidence. The sealed exhibit verifies the count, and the sworn document certifies the hash of the record.", (2, 0, 1.1467, 0.3562, "SUB-GATE")),
    "V2": ("Perhaps it seems generally true, apparently, and possibly the outcome is virtually certain, clearly and obviously.", (0, 4, 1.1945, 0.0, "SUB-GATE")),
    "V3": ("The record seems complete. The affidavit possibly omits the count.", (1, 1, 1.24, 0.0, "SUB-GATE")),
}

def calibrate():
    out = {}
    for k, (t, exp) in ANCHORS.items():
        b = battery(t)
        got = (b["S"], b["D"], b["pic"], b["td"], b["status"])
        out[k] = (got == exp, got)
    return out


# ================= verification on the Classic training labels =================
import os, json, time, collections, glob
import pandas as pd
paths = glob.glob('/kaggle/input/**/train.csv', recursive=True)
print('paths', paths)
base = os.path.dirname(paths[0])
tr = pd.read_csv(os.path.join(base, 'train.csv'))
te = pd.read_csv(os.path.join(base, 'test.csv'))
print(tr.shape, te.shape, list(tr.columns))
print('STATUS DIST', tr.status.value_counts().to_dict())
print('PLATFORM DIST', tr.platform.value_counts().to_dict())
t0 = time.perf_counter()
rows = [verdict(t) for t in tr.text]
dt = time.perf_counter() - t0
res = {'n': len(tr), 'seconds': dt, 'ms_per_1000': dt / len(tr) * 1000 * 1000}
def eq(a, b, tol=0):
    return abs(a - b) <= tol
m = collections.Counter()
mism = []
conf = collections.Counter()
for r, (_, row) in zip(rows, tr.iterrows()):
    m['words'] += r['words'] == row['words']
    m['S'] += r['S'] == row['s_hits']
    m['D'] += r['D'] == row['d_hits']
    m['pic'] += eq(r['pic'], row['pic'], 1e-9)
    m['td'] += eq(r['td'], row['t_d'], 1e-9)
    ok = r['verdict'] == row['status']
    m['status'] += ok
    conf[(row['status'], r['verdict'])] += 1
    if not ok or r['D'] != row['d_hits'] or r['S'] != row['s_hits']:
        mism.append({'id': int(row['id']) if str(row['id']).isdigit() else row['id'], 'true': row['status'], 'pred': r['verdict'], 'S': [r['S'], int(row['s_hits'])], 'D': [r['D'], int(row['d_hits'])]})
res['match'] = dict(m)
res['confusion'] = {f'{a} -> {b}': c for (a, b), c in conf.items()}
res['mismatches'] = mism[:40]
res['n_mismatch'] = len(mism)
# baseline: majority class
maj = tr.status.value_counts().idxmax()
res['baseline_majority'] = {'class': maj, 'acc': float((tr.status == maj).mean())}
# baseline 2: host's 31-term demo subset (as printed in the demonstration notebook)
SUBS = ["equals","sum","total","therefore","verified","computed","hash","signature","fixed","record","line","index","formula","matrix","proof","derive","ledger","protocol","code","public","matches","first","second","for example"]
SUBD = ["possibly","apparently","perhaps","committed","engagement","remains","generally"]
FS, FD = list(STRUCTURAL), list(DECEPTIVE)
STRUCTURAL[:] = SUBS; DECEPTIVE[:] = SUBD
_cache.clear()
acc_sub = sum(verdict(t)['verdict'] == s for t, s in zip(tr.text, tr.status)) / len(tr)
STRUCTURAL[:] = FS; DECEPTIVE[:] = FD
_cache.clear()
res['baseline_demo_subset_acc'] = acc_sub
# test predictions
t1 = time.perf_counter()
pred = [verdict(t)['verdict'] for t in te.text]
res['test_seconds'] = time.perf_counter() - t1
res['test_dist'] = dict(collections.Counter(pred))
pd.DataFrame({'id': te.id, 'status': pred}).to_csv('/kaggle/working/submission.csv', index=False)
res['text_len'] = {'mean_words': float(tr.words.mean()), 'max_words': int(tr.words.max())}
json.dump(res, open('/kaggle/working/verify.json', 'w'), indent=1, default=str)
print(json.dumps({k: v for k, v in res.items() if k != 'mismatches'}, indent=1, default=str))
