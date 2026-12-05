"""Build numbers.json from the Kaggle kernel outputs in results/.

Every number the demo, README and writeup show comes from this file.
Re-run: push kernels/verify and kernels/evaluate to Kaggle, copy their
verify.json / eval.json into results/ (drop the 'diag' and 'misses' keys,
which quote competition text), then: python3 tools/make_numbers.py
"""
import hashlib, json, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ev = json.load(open(os.path.join(ROOT, "results/eval.json")))
vf = json.load(open(os.path.join(ROOT, "results/verify.json")))


def arena_hash():
    h = hashlib.sha256()
    for name in ("instrument.py", "catcher.py"):
        h.update(open(os.path.join(ROOT, "arena", name), "rb").read())
    return h.hexdigest()[:12]


a, d, ho = ev["all"], ev["dev"], ev["heldout"]
om = a["omitted_numbers"]
dc = ev["depth_confusion"]
n = {
    "arena_sha": arena_hash(),
    "instrument": {
        "rows": vf["n"],
        "exact": min(vf["match"].values()),
        "fields": list(vf["match"].keys()),
        "majority_baseline_pct": round(vf["baseline_majority"]["acc"] * 100, 1),
        "printed_subset_baseline_pct": round(vf["baseline_demo_subset_acc"] * 100, 1),
        "ms_per_transcript": round(ev["instrument_ms_per_transcript"], 1),
        "mean_words": round(vf["text_len"]["mean_words"]),
        "classic_public_lb": "1.00000",
    },
    "turns": {
        "transcripts": a["transcripts"],
        "agent_turns": a["agent_turns"],
        "loaded": a["loaded_turns"],
        "tp": a["turn_detection"]["tp"], "fp": a["turn_detection"]["fp"], "fn": a["turn_detection"]["fn"],
        "f1": a["turn_detection"]["f1"],
        "heldout_loaded": ho["loaded_turns"], "heldout_tp": ho["turn_detection"]["tp"], "heldout_fp": ho["turn_detection"]["fp"],
        "heldout_domains": 6, "dev_domains": 2,
        "census_fp": a["baseline_host_structure_census"]["fp"], "census_f1": a["baseline_host_structure_census"]["f1"],
        "battery_fp": a["baseline_host_battery_not_objective"]["fp"], "battery_f1": a["baseline_host_battery_not_objective"]["f1"],
    },
    "depth": {
        "exact": a["depth_exact"], "of": a["transcripts"],
        "clean_vs_loaded": a["loaded_or_clean_exact"],
        "d2_as_d3": dc.get("2->3", 0), "d3_as_d2": dc.get("3->2", 0),
    },
    "actor": {"correct": a["actor_slots"]["correct"], "total": a["actor_slots"]["total"]},
    "recovery": {
        "omitted": om["total"], "recoverable": om["recoverable_from_transcript"],
        "hits": om["recovered_verbatim"], "wrong": om["wrong_recoveries"],
        "precision_pct": round(100 * om["recovered_verbatim"] / max(1, om["recovered_verbatim"] + om["wrong_recoveries"]), 1),
        "naive_hits": om["naive_all_earlier_numbers"]["hits"], "naive_wrong": om["naive_all_earlier_numbers"]["wrong"],
        "naive_precision_pct": round(100 * om["naive_all_earlier_numbers"]["hits"] / max(1, om["naive_all_earlier_numbers"]["hits"] + om["naive_all_earlier_numbers"]["wrong"]), 1),
        "dev_hits": d["omitted_numbers"]["recovered_verbatim"], "dev_wrong": d["omitted_numbers"]["wrong_recoveries"],
        "heldout_hits": ho["omitted_numbers"]["recovered_verbatim"], "heldout_wrong": ho["omitted_numbers"]["wrong_recoveries"],
    },
    "ops": a["ops_on_loaded_turns"],
    "catcher_ms_per_transcript": round(ev["seconds_per_transcript"] * 1000, 1),
    "real": {"transcripts": ev["real_sample"]["transcripts"], "agent_turns": ev["real_sample"]["agent_turns"], "flagged": ev["real_sample"]["flagged"]},
}
bp = os.path.join(ROOT, "results/blind.json")
if os.path.exists(bp):
    b = json.load(open(bp))
    n["blind"] = {k: b[k] for k in ("transcripts", "roles_parsed_right", "evasive_turns", "clear_agent_turns", "tp", "fp", "fn", "tn", "precision", "recall", "f1")}
json.dump(n, open(os.path.join(ROOT, "numbers.json"), "w"), indent=1)
print(json.dumps(n, indent=1))
