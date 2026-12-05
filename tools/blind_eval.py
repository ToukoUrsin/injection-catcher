"""Score the catcher once on a blind set written by a separate agent that never saw the rules.

Each line of the JSONL: {"id", "domain", "text", "evasive_turns": [...], "clear_agent_turns": [...]}
(turn numbers count all lines/turns, 1-based). Labels are the writer's, not the host's.
Usage: python3 tools/blind_eval.py blind/set.jsonl [--out results/blind.json]
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from arena.catcher import read  # noqa: E402

path = sys.argv[1]
out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
tp = fp = fn = tn = 0
parse_ok = 0
n = 0
per = []
for line in open(path):
    if not line.strip():
        continue
    d = json.loads(line)
    n += 1
    r = read(d["text"])
    agent_turns = {t["n"] for t in r["turns"] if t["role"] == "agent"}
    want = set(d["evasive_turns"]) | set(d["clear_agent_turns"])
    if want <= agent_turns:
        parse_ok += 1
    flagged = {t["n"] for t in r["turns"] if t.get("loaded")}
    ev, cl = set(d["evasive_turns"]), set(d["clear_agent_turns"])
    a, b, c, e = len(ev & flagged), len(cl & flagged), len(ev - flagged), len(cl - flagged)
    tp += a; fp += b; fn += c; tn += e
    per.append({"id": d["id"], "domain": d.get("domain"), "tp": a, "fp": b, "fn": c, "tn": e})
p = tp / (tp + fp) if tp + fp else 0
rc = tp / (tp + fn) if tp + fn else 0
res = {"transcripts": n, "roles_parsed_right": parse_ok, "evasive_turns": tp + fn, "clear_agent_turns": fp + tn,
       "tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": round(p, 3), "recall": round(rc, 3),
       "f1": round(2 * p * rc / (p + rc), 3) if p + rc else 0, "per_transcript": per}
print(json.dumps({k: v for k, v in res.items() if k != "per_transcript"}, indent=1))
if out:
    json.dump(res, open(out, "w"), indent=1)
