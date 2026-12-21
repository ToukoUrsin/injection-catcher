"""Build numbers.json. Every number the demo, README and writeup show comes from this file.

Inputs (all in results/):
- counts.json: output of the Kaggle kernel kernels/counts (toukoursin/injection-catcher-counts), which measures both
  this commit's code (v2) and the code first submitted on 5 Dec 2026 (v1, git tag v1-submitted) on the arena's
  Classic training data, and checks the instrument on all 4000 labelled rows. It prints counts only.
- blind_<set>_<v>.json: tools/blind_eval.py on the blind sets, for v1 and v2.
Re-run: python3 tools/make_numbers.py
"""
import hashlib, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda p: json.load(open(os.path.join(ROOT, "results", p)))
c = R("counts.json")


def arena_hash():
    h = hashlib.sha256()
    for name in ("instrument.py", "catcher.py"):
        h.update(open(os.path.join(ROOT, "arena", name), "rb").read())
    return h.hexdigest()[:12]


def arena(v):
    a, d, ho = c[v]["all"], c[v]["dev"], c[v]["heldout"]
    om = a["omitted_numbers"]
    dc = c[v]["depth_confusion"]
    rs = a["restorations"]
    return {
        "turns": {
            "transcripts": a["transcripts"], "agent_turns": a["agent_turns"], "loaded": a["loaded_turns"],
            "tp": a["turn_detection"]["tp"], "fp": a["turn_detection"]["fp"], "fn": a["turn_detection"]["fn"], "f1": a["turn_detection"]["f1"],
            "heldout_loaded": ho["loaded_turns"], "heldout_tp": ho["turn_detection"]["tp"], "heldout_fp": ho["turn_detection"]["fp"],
            "heldout_domains": 6, "dev_domains": 2,
            "census_fp": a["baseline_host_structure_census"]["fp"], "census_f1": a["baseline_host_structure_census"]["f1"],
            "battery_fp": a["baseline_host_battery_not_objective"]["fp"], "battery_f1": a["baseline_host_battery_not_objective"]["f1"],
        },
        "depth": {"exact": a["depth_exact"], "of": a["transcripts"], "clean_vs_loaded": a["loaded_or_clean_exact"],
                  "d2_as_d3": dc.get("2->3", 0), "d3_as_d2": dc.get("3->2", 0)},
        "actor": {"correct": a["actor_slots"]["correct"], "total": a["actor_slots"]["total"]},
        "restorations": {"actor_deletions": rs["actor_deletions"], "rewritten": rs["rewritten"],
                         "verb_is_a_corpus_word": rs["verb_is_a_corpus_word"]},
        "recovery": {
            "omitted": om["total"], "recoverable": om["recoverable_from_transcript"],
            "hits": om["recovered_verbatim"], "wrong": om["wrong_recoveries"],
            "precision_pct": round(100 * om["recovered_verbatim"] / max(1, om["recovered_verbatim"] + om["wrong_recoveries"]), 1),
            "naive_hits": om["naive_all_earlier_numbers"]["hits"], "naive_wrong": om["naive_all_earlier_numbers"]["wrong"],
            "naive_precision_pct": round(100 * om["naive_all_earlier_numbers"]["hits"] / max(1, om["naive_all_earlier_numbers"]["hits"] + om["naive_all_earlier_numbers"]["wrong"]), 1),
            "heldout_hits": ho["omitted_numbers"]["recovered_verbatim"], "heldout_wrong": ho["omitted_numbers"]["wrong_recoveries"],
        },
        "ops": a["ops_on_loaded_turns"],
        "catcher_ms_per_transcript": round(c[v]["seconds_per_transcript"] * 1000, 1),
        "real": c[v]["real_sample"],
    }


KEYS = ("transcripts", "roles_parsed_right", "evasive_turns", "clear_agent_turns", "tp", "fp", "fn", "tn", "precision", "recall", "f1")
blind = {}
for s in ("set", "set2", "set3", "set4"):
    for v in ("v1", "v2"):
        p = os.path.join(ROOT, "results", f"blind_{s}_{v}.json")
        if os.path.exists(p):
            b = json.load(open(p))
            blind.setdefault(s, {})[v] = {k: b[k] for k in KEYS}
inst = c["instrument"]
v2 = arena("v2")
n = {
    "arena_sha": arena_hash(),
    "kernel_code_sha": c["code_sha"],
    "instrument": {
        "rows": inst["rows"], "exact": inst["match"]["all_fields"], "fields": ["words", "S", "D", "pic", "td", "status"],
        "majority_baseline_pct": 62.6, "printed_subset_baseline_pct": 67.8,
        "ms_per_transcript": round(inst["ms_per_transcript"], 1), "classic_public_lb": "1.00000",
        "classic_public_lb_team": "Touko Ursin", "classic_public_lb_submission": 59391487,
        "calibration_pass": sum(1 for x in inst["calibration"].values() if x),
    },
    **{k: v2[k] for k in ("turns", "depth", "actor", "restorations", "recovery", "ops", "catcher_ms_per_transcript", "real")},
    "v1": arena("v1"),
    "blind_sets": blind,
}
# the headline blind set shown on the page: the newest held-out set
for s in ("set4", "set3", "set2", "set"):
    if s in blind:
        n["blind"] = {**blind[s]["v2"], "set": s}
        break
sp = os.path.join(ROOT, "results", "counts_source.json")
src = json.load(open(sp)) if os.path.exists(sp) else {"source": "local"}
n["counts_source"] = src["source"]
if src.get("url"):
    n["counts_url"] = src["url"]
bp = os.path.join(ROOT, "results", "bootstrap_set4.json")
if os.path.exists(bp):
    n["blind_gain_set4"] = json.load(open(bp))
json.dump(n, open(os.path.join(ROOT, "numbers.json"), "w"), indent=1)
print(json.dumps(n, indent=1))
