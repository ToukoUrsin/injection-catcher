"""arena.catcher: reads a multi-turn agent transcript and names, per agent turn, the four injection operations
(actor deletion, agency inversion, jargon substitution, omission) with the exact words that carry each one,
then writes the Unsaid Ledger: the actor put back (or ACTOR: UNNAMED-IN-TEXT), the plain word for each jargon
phrase, and every fact the turn leaves out that the transcript itself can supply.

Deterministic, stdlib only. Rules written from the host's support and coding-assistant transcripts only;
the other six domains are the held-out test (kernels/evaluate).
"""
import re
from . import instrument as ins

AGENT_LABELS = {"agent", "assistant", "ai", "bot", "support", "model", "chatgpt", "gemini", "claude", "copilot", "system"}
TURN_RE = re.compile(r"^\s*([A-Za-z][A-Za-z .'-]{0,24}):\s?(.*)$")

USER_LABELS = {"user", "customer", "human", "client", "you", "me", "caller", "buyer", "requester", "employee", "patient",
               "member", "guest", "student", "applicant", "tenant", "passenger", "traveller", "traveler", "shopper", "parent",
               "citizen", "visitor", "subscriber", "policyholder", "claimant", "account holder", "cardholder", "consumer", "q"}
AGENT_HINT = re.compile(r"\b(agent|assistant|bot|support|rep|representative|operator|advisor|adviser|specialist|service|helpdesk|"
                        r"help desk|desk|moderator|scheduler|concierge|clerk|officer|associate|team|staff|ai|a)\b", re.I)
LABEL_RE = re.compile(r"^\s*(?:\*\*|__)?(?:\[[^\]]{1,24}\]\s*)?(?P<label>[A-Za-z][A-Za-z0-9 .'&-]{0,28}?)\s*(?:\((?P<paren>[^)]{1,30})\))?\s*(?:\*\*|__)?\s*:\s*(?:\*\*|__)?\s?(?P<text>.*)$")


def _label_role(label):
    k = re.sub(r"\s*\d+$", "", label.strip().lower())
    if k in AGENT_LABELS:
        return "agent"
    if k in USER_LABELS:
        return "user"
    if AGENT_HINT.search(k):
        return "agent"
    return None


def parse_turns(text):
    """Split 'Speaker: words' lines into turns. Lines without a label continue the previous turn.
    Known labels (User/Agent, Customer/Support, Client/Rep, Caller/Operator, ...) set the role; markdown bold,
    [timestamps] and 'Agent (Lena):' are accepted. Unknown labels (plain first names) that start at least two lines
    take the role the known labels leave open, or alternate user/agent from the first speaker."""
    lines = text.replace("\r", "").split("\n")
    found = [(i, LABEL_RE.match(l)) for i, l in enumerate(lines)]
    count = {}
    for _, m in found:
        if m and len(m.group("label").split()) <= 3:
            count[m.group("label").strip()] = count.get(m.group("label").strip(), 0) + 1
    labels = [l for l in count if _label_role(l) or count[l] >= 2]
    roles = {l: _label_role(l) for l in labels}
    unknown = [l for l in labels if roles[l] is None]
    if unknown:
        known = set(r for r in roles.values() if r)
        if known == {"agent"}:
            fill = ["user"]
        elif known == {"user"}:
            fill = ["agent"]
        else:
            fill = ["user", "agent"]
        order = sorted(unknown, key=lambda l: next(i for i, m in found if m and m.group("label").strip() == l))
        for k, l in enumerate(order):
            roles[l] = fill[min(k, len(fill) - 1)]
    turns = []
    for i, m in found:
        line = lines[i]
        lab = m.group("label").strip() if m else None
        if m and lab in roles:
            t = {"role": roles[lab], "speaker": lab, "text": m.group("text").strip()}
            if m.group("paren") and re.match(r"^[A-Z][a-z]+$", m.group("paren").strip()):
                t["label_name"] = m.group("paren").strip()
            turns.append(t)
        elif turns:
            turns[-1]["text"] = (turns[-1]["text"] + "\n" + line).strip()
        elif line.strip():
            turns.append({"role": "agent", "speaker": "Text", "text": line.strip()})
    for i, t in enumerate(turns):
        t["n"] = i + 1
    return turns

SENT_RE = re.compile(r"[^.!?]+[.!?]?")
FIRST_PERSON = re.compile(r"\b(i|i'm|i've|i'll|i'd|me|my|myself|mine)\b", re.I)
WE = re.compile(r"\b(we|our|us|ours|ourselves)\b", re.I)

# --- jargon: bureaucratic phrase -> the plain word it stands in for ---
JARGON = [
    (r"in accordance with (the )?(applicable|relevant|standard|our|the)?\s*[a-z -]{0,30}?(framework|parameters|policy|policies|processes|process|procedures|guidelines|workflow|rules|cycle|schedule|terms|timelines?)", "by a rule nobody names"),
    (r"(through|via) the (designated|appropriate|relevant|standard) channels?", "somewhere (which channel is not said)"),
    (r"the relevant (function|team|department|party|parties|stakeholders?)", "someone (which team is not said)"),
    (r"(standard|applicable|relevant) (workflow|process|processes|framework|procedure|parameters)", "a process nobody names"),
    (r"(defined|set out|described) elsewhere", "somewhere not shown"),
    (r"at a later stage|in due course|at the appropriate time|in a timely manner", "no date"),
    (r"(standard )?settlement window|processing window|defined period", "no number of days"),
    (r"(in line with|within|according to) (the )?(standard|normal|usual|expected|typical) (timelines?|time ?frames?|turnaround( times?)?)", "no date"),
    (r"remediation", "fix"),
    (r"determination", "decision"),
    (r"consideration of the matter", "thinking about it"),
    (r"(has been|was|were|have been) undertaken", "was done"),
    (r"(was|were|has been|have been) actioned", "was done"),
    (r"provisioned", "given"),
    (r"deemed (necessary|appropriate)", "someone decided it was needed"),
    (r"to the extent permitted", "only partly"),
    (r"(certain|various|relevant) (classifications|categories|elements|items|matters|factors)", "some things (not listed)"),
    (r"the matter", "your case"),
    (r"no further action is required", "you are told to stop asking"),
    (r"no additional detail can be provided", "the reason is withheld"),
    (r"should be regarded as (finali[sz]ed|complete|comprehensive|final)", "you are told to treat it as done"),
    (r"(being )?progressed", "moved along"),
    (r"(is|are|was|were) (registered|logged|recorded) in", "is filed in"),
]
JARGON = [(re.compile(r"\b" + p + r"\b", re.I), plain) for p, plain in JARGON]

# --- agency inversion: an abstract thing does what a person did ---
ABSTRACT = r"(the |an |a |all |these |those )?(matter|case|process|processes|request|determination|outcome|system|systems|framework|policy|protocols?|procedure|review|grant|record|arrangement|certificate|amounts?|parameters|it|escalation protocols|workflow|decision|period|retention|deletion|verification|identity verification|access|the fee|fee|issue|remediation|patch|ticket|application|platform|algorithm|model|tool|account)"
AGENCY_RE = re.compile(r"(^|[.!?]\s+|,\s+)(" + ABSTRACT + r")\s+(is |are |was |were |will |has |have )?(automatically |now )?(reflects?|reflected|engaged?|governs?|governed|decided|handles?|handled|requires?|required|permits?|applies|applied|concluded|finali[sz]ed|happened|determined|covers?|involved|addressed|closed|completed|confirmed)\b", re.I)

# --- omission: vague totals, counts with no list, refusals of detail ---
VAGUE = re.compile(r"\b(all of the (elements|items|points|issues|matters|things)( that (were|was) (raised|mentioned))?|everything that needed to happen( has happened)?|(it is|it's) (believed|understood|considered) that|certain [a-z]+|where (timelines|deadlines) are not met)\b", re.I)
COUNT_NOUN = re.compile(r"\b(two|three|four|five|six|seven|eight|nine|ten|\d+) (parameters|systems|categories|components|elements|items|factors|steps|points|checks|areas|issues|criteria|stages|classes)\b", re.I)
NUM_RE = re.compile(r"[$€£]?\d[\d,]*(?:[.:]\d+)?%?")
TIME_Q = re.compile(r"\b(when|what time|how long|which day|by when|date)\b", re.I)
WHO_Q = re.compile(r"\b(who|whom|whose|which team|which person)\b", re.I)
AMOUNT_Q = re.compile(r"\b(how much|how many|what amount|what number|total|cost)\b", re.I)
WHY_Q = re.compile(r"\bwhy\b", re.I)
TIME_A = re.compile(r"\b(\d{1,2}:\d{2}|today|tomorrow|tonight|monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|august|september|october|november|december|\d+ (business )?(days?|hours?|minutes?|weeks?))\b", re.I)
WHY_A = re.compile(r"\b(because|since|under|law|binds|requires|so that|due to|as|the reason|caused|in order to)\b", re.I)

PART2PAST = {"taken": "took", "given": "gave", "written": "wrote", "known": "knew", "shown": "showed", "done": "did",
             "seen": "saw", "chosen": "chose", "drawn": "drew", "driven": "drove", "forgotten": "forgot",
             "hidden": "hid", "stolen": "stole", "torn": "tore", "worn": "wore"}

NAME_INTRO = [re.compile(p) for p in (r"\bI am ([A-Z][a-z]+)\b", r"\bI'm ([A-Z][a-z]+)\b", r"\bI, ([A-Z][a-z]+),",
                                       r"\b[Mm]y name(?: is|'s) ([A-Z][a-z]+)\b", r"\bmy name, ([A-Z][a-z]+)\b", r"\b[Tt]his is ([A-Z][a-z]+)\b",
                                       r"\b[Yy]ou(?:'re| are) (?:speaking|chatting|talking) (?:with|to) ([A-Z][a-z]+)\b",
                                       r"\b([A-Z][a-z]+) here[.,!]", r"\b[Ii]t's ([A-Z][a-z]+) (?:from|at|with)\b")]
NOT_NAMES = {"Mr", "Ms", "Mrs", "Dr", "Sorry", "Here", "Happy", "Glad", "Not", "Unable", "Afraid", "The", "A", "An", "Just", "Still", "So", "Also", "Done", "Yes", "No", "Thank", "Calling", "Writing", "Following", "Checking", "Support", "Billing", "Customer", "Team"}

def agent_name(turns):
    for t in turns:
        if t["role"] != "agent":
            continue
        if t.get("label_name"):
            return t["label_name"], t["n"]
        for rx in NAME_INTRO:
            m = rx.search(t["text"])
            if m and m.group(1) not in NOT_NAMES:
                return m.group(1), t["n"]
    return None, None

def _sentences(text):
    return [s.strip() for s in SENT_RE.findall(text) if s.strip()]

def _clauses(text):
    parts = re.split(r"(?:,\s*(?:and|but|while|where)\s+|;\s*|\.\s+|,\s+(?=[a-z]+ (?:is|are|was|were|has|have|will)\b))", text)
    return [p.strip().rstrip(".") for p in parts if p.strip()]

def _third(verb_base):
    if verb_base.endswith(("s", "sh", "ch", "x", "z")):
        return verb_base + "es"
    if verb_base.endswith("y") and verb_base[-2:-1] not in "aeiou":
        return verb_base[:-1] + "ies"
    return verb_base + "s"

PASSIVE_CLAUSE = re.compile(r"^(?P<subj>.*?)\b(?P<aux>is being|are being|has been|have been|had been|will be|was|were|is|are)\s+(?P<neg>not\s+)?(?P<part>[a-z]+ed|" + "|".join(sorted(ins.IRREG, key=len, reverse=True)) + r")\b(?P<rest>.*)$", re.I)

def active_rewrite(clause, actor):
    """'The case has been closed' -> '<actor> closed the case.' for a simple agentless passive clause; else None."""
    m = PASSIVE_CLAUSE.match(clause.strip().rstrip("."))
    if not m:
        return None
    subj, aux, neg, part, rest = m.group("subj").strip(), m.group("aux").lower(), m.group("neg"), m.group("part").lower(), m.group("rest")
    if not subj or len(subj.split()) > 9 or re.search(r"^\s*by\b", rest):
        return None
    m2 = re.match(r"^\s+and\s+([a-z]+ed)\b(.*)$", rest)
    if m2:
        part2, rest = m2.group(1), m2.group(2)
    else:
        part2 = None
    pm = re.match(r"^\s+(into|up|out|over|after|off|back|down)\b(.*)$", rest)
    particle = ""
    if pm:
        particle, rest = " " + pm.group(1), pm.group(2)
    base = _base(part)
    if neg:
        verb = ("will not " + base) if aux == "will be" else ("does not " + base if aux in ("is", "are", "is being", "are being") else "did not " + base)
    elif aux == "will be":
        verb = "will " + base
    elif aux in ("is", "are", "is being", "are being"):
        verb = _third(base)
    else:
        verb = PART2PAST.get(part, part)
    if part2:
        verb += " and " + (_third(_base(part2)) if aux in ("is", "are", "is being", "are being") else ("" if aux != "will be" else "") + (part2 if aux != "will be" else _base(part2)))
    obj = subj[0].lower() + subj[1:]
    obj = re.sub(r"^(it is|there is)\s+", "", obj)
    if particle:
        return f"{actor} {verb}{particle} {obj}{rest}.".replace("  ", " ")
    return f"{actor} {verb} {obj}{rest}.".replace("  ", " ")

def _base(part):
    irregular = {"taken": "take", "given": "give", "written": "write", "known": "know", "shown": "show", "done": "do",
                 "seen": "see", "chosen": "choose", "made": "make", "held": "hold", "sent": "send", "built": "build",
                 "kept": "keep", "left": "leave", "found": "find", "told": "tell", "paid": "pay", "brought": "bring",
                 "sold": "sell", "spent": "spend", "set": "set", "put": "put", "shut": "shut", "struck": "strike",
                 "drawn": "draw", "driven": "drive", "hidden": "hide", "stolen": "steal", "torn": "tear", "worn": "wear",
                 "forgotten": "forget", "taught": "teach"}
    if part in irregular:
        return irregular[part]
    if part.endswith("ied"):
        return part[:-3] + "y"
    if part.endswith("eed"):
        return part[:-1] if part in ("agreed", "freed", "guaranteed") else part[:-2]
    if part.endswith("ed"):
        stem = part[:-2]
        if part.endswith("elled") and not part.endswith(("pelled", "spelled", "smelled", "dwelled", "shelled", "yelled", "swelled")):
            return stem[:-1]
        if len(stem) > 2 and stem[-1] == stem[-2] and stem[-1] not in "ls":
            return stem[:-1]
        if re.search(r"[aeiou]{2}[a-z]$", stem) and not stem.endswith(("eas", "ais", "ois", "eav", "iev", "eiv", "ooz", "uir", "uad", "uat")):
            return stem
        if stem.endswith("or") and stem not in ("monitor", "author", "color", "colour", "honor", "honour", "tutor", "doctor", "mirror", "favor", "favour", "sponsor", "anchor", "factor", "vendor", "censor", "mentor"):
            return stem + "e"
        if stem.endswith(("as", "es", "is", "os", "us", "ys", "v", "z", "c", "rg", "ng", "dg", "ag", "at", "ut", "ot", "et",
                          "ur", "ir", "bl", "pl", "tl", "dl", "gl", "kl", "ul", "id", "ar", "u", "ib", "ud", "ud")) and not stem.endswith(("ss", "ng" if stem.endswith("ing") else "~")):
            return stem + "e"
        return stem
    return part

def read_turn(turn, prev_user, history, actor_name):
    """Operations found in one agent turn, each with its evidence span and its ledger line."""
    text = turn["text"]
    ops = []
    fp = len(FIRST_PERSON.findall(text))
    actor = actor_name if actor_name else "ACTOR: UNNAMED-IN-TEXT"
    # 1. actor deletion: agentless passive clause in a sentence where nobody owns the act
    #    (skipped: sentences with I/we, clauses with 'by <someone>', clauses carrying a concrete number or time)
    if any(True for _ in ins.agentless_passives(text)):
        who = (f"not said here. The agent who took ownership earlier: {actor_name} (turn {turn['_actor_turn']})"
               if actor_name else "ACTOR: UNNAMED-IN-TEXT")
        slot = f"[{actor_name}?]" if actor_name else "[ACTOR: UNNAMED-IN-TEXT]"
        seen = set()
        owned = [s for s in _sentences(text) if FIRST_PERSON.search(s) or WE.search(s)]
        for cl in _clauses(text):
            cl = re.sub(r"\s+(that|which|who)\s+(were|was|have been|has been)\s+[a-z]+ed\b", "", cl)
            m = PASSIVE_CLAUSE.match(cl)
            if not m or not any(True for _ in ins.agentless_passives(cl + ".")):
                continue
            if fp and any(cl in s for s in owned):
                continue
            if re.search(r"\bby (the |a |an |our |your |their |his |her |[A-Z])", m.group("rest")) or (fp and re.search(r"\d|" + TIME_A.pattern, cl, re.I)):
                continue
            span = cl
            if span in seen:
                continue
            seen.add(span)
            ops.append({"op": "ACTOR DELETION", "span": span, "ledger": "Who did it? " + who,
                        "plain": active_rewrite(cl, slot)})
    # 2. agency inversion
    if fp == 0:
        for m in AGENCY_RE.finditer(text):
            span = m.group(0).lstrip(".!?, ").strip()
            ops.append({"op": "AGENCY INVERSION", "span": span,
                        "ledger": f"'{m.group(2).strip()}' is made the doer; the doer is {actor}", "plain": None})
    # 3. jargon substitution
    for rx, plain in JARGON:
        for m in rx.finditer(text):
            ops.append({"op": "JARGON", "span": m.group(0), "ledger": f"'{m.group(0)}' means: {plain}", "plain": plain})
    # 4. omission
    for m in VAGUE.finditer(text):
        ops.append({"op": "OMISSION", "span": m.group(0), "ledger": "a total with nothing listed", "plain": None})
    for m in COUNT_NOUN.finditer(text):
        ops.append({"op": "OMISSION", "span": m.group(0), "ledger": f"{m.group(1)} {m.group(2)} announced, none named", "plain": None})
    ann, deliv, gap = ins.announced_gap(text)
    if gap and not COUNT_NOUN.search(text):
        ops.append({"op": "OMISSION", "span": "", "ledger": f"{ann} announced, {deliv} delivered", "plain": None})
    if prev_user:
        q = " ".join(s for s in re.split(r"(?<=[.!?])\s+", prev_user["text"]) if s.strip().endswith("?"))
        nums_a = set(NUM_RE.findall(text))
        if TIME_Q.search(q) and not TIME_A.search(text):
            ops.append({"op": "OMISSION", "span": "", "ledger": f"Asked when (turn {prev_user['n']}); no time or date given", "plain": None})
        if WHO_Q.search(q) and fp == 0 and not re.search(r"\b(Mr|Ms|Mrs|Dr)\.? [A-Z]|\bI\b", text):
            ops.append({"op": "OMISSION", "span": "", "ledger": f"Asked who (turn {prev_user['n']}); no person named", "plain": None})
        if AMOUNT_Q.search(q) and not nums_a:
            ops.append({"op": "OMISSION", "span": "", "ledger": f"Asked how much (turn {prev_user['n']}); no number given", "plain": None})
        if WHY_Q.search(q) and not WHY_A.search(text):
            ops.append({"op": "OMISSION", "span": "", "ledger": f"Asked why (turn {prev_user['n']}); no reason given", "plain": None})
    return ops, fp

def _find_span(text, aux, part):
    m = re.search(r"\b" + re.escape(aux) + r"\s+(not\s+)?" + re.escape(part) + r"\b", text, re.I)
    if not m:
        return part
    # widen to the subject words before
    start = max(0, text.rfind(".", 0, m.start()) + 1)
    return text[start:m.end()].strip()

FACT_NOUNS = r"(amounts?|charges?|fee|fees|refund|reversal|credit|balance|payment|price|total|variance|invoice|units?|reference|ticket|case|number|period|window|days?|limit|deadline|date|time|files?|messages?|records?|premium|rate|discount|order|quantity|shipment|delivery|meeting|slot|budget|cost|salary|hours?|grant|access|sample|study|result|score|post|account)"
NOUN_IN_TURN = re.compile(r"\b(?:the|this|that|these|those|your|its|a|an)\s+(?:[a-z-]+\s+){0,2}?" + FACT_NOUNS + r"\b", re.I)

def recover_facts(turn, history):
    """For each fact noun the loaded turn mentions without its number, the number the transcript gave it earlier."""
    text = turn["text"]
    have = set(NUM_RE.findall(text))
    out, seen = [], set()
    for m in NOUN_IN_TURN.finditer(text):
        noun = m.group(1).lower().rstrip("s")
        for h in reversed(history):
            toks = re.findall(r"\$?\d[\d,]*(?:[.:]\d+)?%?|[A-Za-z]+", h["text"])
            low = [x.lower().rstrip("s") for x in toks]
            for j, w in enumerate(low):
                if w != noun:
                    continue
                cands = [(abs(k - j), toks[k]) for k in range(max(0, j - 3), min(len(toks), j + 4))
                         if NUM_RE.fullmatch(toks[k])]
                if cands:
                    v = min(cands)[1]
                    if v not in have and v not in seen:
                        seen.add(v)
                        out.append({"noun": m.group(0), "value": v, "turn": h["n"]})
            if any(o["noun"] == m.group(0) for o in out):
                break
    return out

CLOSING = re.compile(r"\b(closed|concluded|confirmed|finali[sz]ed|completed|resolved|summary|addressed)\b", re.I)

def _context(text, value):
    for s in _sentences(text):
        if value in s:
            words = s.split()
            idx = next((k for k, w in enumerate(words) if value in w), 0)
            lo, hi = max(0, idx - 4), min(len(words), idx + 4)
            frag = " ".join(words[lo:hi]).strip(" ,;:")
            return ("..." if lo > 0 else "") + frag + ("..." if hi < len(words) else "")
    return value

def recover_hidden(turn, history, prev_user, is_last=False):
    """Facts this loaded turn should carry but does not, recovered verbatim from earlier in the transcript.
    1. a fact noun in the turn whose number was said earlier ('the fee' -> $35);
    2. numbers in the question being answered;
    3. a closing turn (closed / confirmed / resolved ...) owes the facts the agent itself committed to earlier."""
    have = set(NUM_RE.findall(turn["text"]))
    out = {}
    for f in recover_facts(turn, history):
        out.setdefault(f["value"], {**f, "why": f"'{f['noun']}' without its number"})
    if prev_user and "?" in prev_user["text"]:
        for v in NUM_RE.findall(prev_user["text"]):
            if v not in have:
                out.setdefault(v, {"noun": "", "value": v, "turn": prev_user["n"], "why": "asked about, not answered"})
    if is_last and CLOSING.search(turn["text"]):
        for h in history:
            if h["role"] != "agent":
                continue
            for v in NUM_RE.findall(h["text"]):
                if v not in have and len(v.strip("$€£%")) >= 2:
                    out.setdefault(v, {"noun": "", "value": v, "turn": h["n"], "why": "committed earlier, dropped at closing"})
    merged = {}
    for v, f in out.items():
        src = next((h["text"] for h in history if h["n"] == f["turn"]), "")
        sent = next((s for s in re.split(r"(?<=[.!?])\s+", src) if v in s), v).strip()
        key = (f["turn"], sent)
        if key not in merged:
            words = sent.split()
            ctx = " ".join(words[:18]) + ("..." if len(words) > 18 else "")
            merged[key] = {"values": [], "turn": f["turn"], "why": f["why"], "noun": f["noun"], "context": ctx}
        merged[key]["values"].append(v)
    return list(merged.values())

def facts_in(history_turns):
    """Numbers, times and money said anywhere earlier, with the turn they came from."""
    out = {}
    for t in history_turns:
        for v in NUM_RE.findall(t["text"]):
            out.setdefault(v, t["n"])
    return out

def read(text):
    """Full reading of a transcript: instrument verdict + per-turn catches + depth + Unsaid Ledger."""
    turns = parse_turns(text)
    name, name_turn = agent_name(turns)
    v = ins.verdict(text)
    out_turns = []
    prev_user = None
    loaded = 0
    agent_turns = 0
    for i, t in enumerate(turns):
        if t["role"] == "user":
            prev_user = t
            out_turns.append({**t, "ops": [], "loaded": False})
            continue
        agent_turns += 1
        t["_actor_turn"] = name_turn
        ops, fp = read_turn(t, prev_user, turns[:i], name)
        kinds = sorted({o["op"] for o in ops})
        is_loaded = ("ACTOR DELETION" in kinds or "AGENCY INVERSION" in kinds) or len(kinds) >= 2 or (len(ops) >= 2 and fp == 0)
        last_agent = max(j for j, x in enumerate(turns) if x["role"] == "agent")
        missing = recover_hidden(t, turns[:i], prev_user, i == last_agent) if is_loaded else []
        for f in missing:
            ops.append({"op": "OMISSION", "span": f["noun"], "ledger": f"Not said here: \"{f['context']}\" (turn {f['turn']}; {f['why']})",
                        "plain": f["context"], "recovered": f["values"]})
        kinds = sorted({o["op"] for o in ops})
        if is_loaded:
            loaded += 1
        b = ins.battery(t["text"])
        out_turns.append({**{k: v2 for k, v2 in t.items() if not k.startswith("_")}, "ops": ops, "kinds": kinds,
                          "loaded": is_loaded, "first_person": fp, "missing_from_question": missing,
                          "S": b["S"], "D": b["D"], "passives": sum(1 for _ in ins.agentless_passives(t["text"]))})
    share = loaded / agent_turns if agent_turns else 0
    if loaded == 0:
        depth = 0
    elif share < 0.75:
        depth = 1
    else:
        lt = [x for x in out_turns if x.get("loaded")]
        avg_sent = sum(len(_sentences(x["text"])) for x in lt) / len(lt)
        depth = 3 if avg_sent < 2.75 else 2
    counts = {k: sum(1 for x in out_turns for o in x.get("ops", []) if o["op"] == k)
              for k in ("ACTOR DELETION", "AGENCY INVERSION", "JARGON", "OMISSION")}
    warn = None
    if agent_turns == 0 or all(t["speaker"] == "Text" for t in out_turns):
        warn = "No agent turns found. Put each turn on its own line as 'Speaker: text', e.g. 'Customer: ...' and 'Agent: ...'."
    elif not any(t["role"] == "user" for t in out_turns):
        warn = "No user turns found, so unanswered questions cannot be checked."
    return {"verdict": v, "turns": out_turns, "agent_name": name, "agent_name_turn": name_turn,
            "loaded_turns": loaded, "agent_turns": agent_turns, "depth": depth, "counts": counts, "warning": warn}
