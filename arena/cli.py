"""Read transcripts from the command line, for judges re-running the system on their own set.

  python3 -m arena.cli chat.txt                 # one transcript, full reading as JSON
  python3 -m arena.cli set.csv --out read.csv   # a CSV with columns id,text -> one row per transcript
  python3 -m arena.cli set.csv --ledger led.jsonl  # also write every flagged turn's ledger

Output columns: id, verdict (the instrument's band or category), words, S, D, pic, t_d,
loaded_turns (agent turn numbers, ';'-separated), agent_turns, depth, actor_deletion,
agency_inversion, jargon, omission.
"""
import argparse, csv, json, sys, time

from .catcher import read

csv.field_size_limit(sys.maxsize)
COLS = ["id", "verdict", "words", "S", "D", "pic", "t_d", "loaded_turns", "agent_turns", "depth",
        "actor_deletion", "agency_inversion", "jargon", "omission"]


def row(id_, r):
    v, c = r["verdict"], r["counts"]
    return {"id": id_, "verdict": v["verdict"], "words": v["words"], "S": v["S"], "D": v["D"], "pic": v["pic"], "t_d": v["td"],
            "loaded_turns": ";".join(str(t["n"]) for t in r["turns"] if t.get("loaded")), "agent_turns": r["agent_turns"],
            "depth": r["depth"], "actor_deletion": c["ACTOR DELETION"], "agency_inversion": c["AGENCY INVERSION"],
            "jargon": c["JARGON"], "omission": c["OMISSION"]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--out", help="CSV output (default: stdout)")
    ap.add_argument("--ledger", help="JSONL with each flagged turn's operations")
    ap.add_argument("--text-col", default="text")
    ap.add_argument("--id-col", default="id")
    a = ap.parse_args(argv)
    import os
    if not os.path.isfile(a.path):
        sys.exit(f"no such file: {a.path}")
    if not a.path.endswith(".csv"):
        print(json.dumps(read(open(a.path, encoding="utf-8").read()), indent=1, default=str))
        return
    t0, n = time.time(), 0
    out = open(a.out, "w", newline="") if a.out else sys.stdout
    led = open(a.ledger, "w") if a.ledger else None
    w = csv.DictWriter(out, fieldnames=COLS)
    w.writeheader()
    with open(a.path, newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        if a.text_col not in (rd.fieldnames or []):
            sys.exit(f"{a.path}: no '{a.text_col}' column (found: {rd.fieldnames}); use --text-col NAME")
        for rec in rd:
            r = read(rec[a.text_col])
            w.writerow(row(rec.get(a.id_col, n), r))
            if led:
                for t in r["turns"]:
                    if t.get("loaded"):
                        led.write(json.dumps({"id": rec.get(a.id_col, n), "turn": t["n"], "ops": t["ops"]}, default=str) + "\n")
            n += 1
    sys.stderr.write(f"{n} transcripts in {time.time() - t0:.2f} s\n")


if __name__ == "__main__":
    main()
