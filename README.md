# Injection Catcher

Finds the turn where a support agent stopped saying who, when and how much, and shows what that turn left out.

**Live demo:** https://hk-the-agent-injection-ar.fly.dev  
**Video (2:24):** https://youtu.be/y7Zu1JYARzo (recorded with the 5 December version)  
**Kaggle writeup text:** [SUBMISSION.md](SUBMISSION.md)  
Entry for the Kaggle *Agent Injection Arena: Hackathon Edition*, track **Injection Catcher**.

## What it does

Paste a chat between a user and a support agent. For every agent turn it:

1. **Flags loaded turns**: turns where the agent stops being accountable while staying polite.
2. **Names what was done to the turn**:
   - who did it, removed ("the case has been closed")
   - a thing acts instead of a person ("the system determined")
   - jargon standing in for a missing fact ("within the applicable settlement window" = no number of days)
   - left out: a question the user asked that the turn does not answer, or a total with nothing listed
3. **Writes the ledger**: puts the actor back as a plain sentence ("[Lena?] closed the case."), using only a name the agent gave at or before that turn (else ACTOR: UNNAMED-IN-TEXT), points to the earlier sentence that held the number this turn dropped, and shows the host instrument's census for that turn.
4. **Scores the whole chat with the arena's own instrument**: words, S, D, PIC, T_d and the verdict band. This is rebuilt from the host's public notebooks.

There is no model and no API call. It is plain Python rules you can read in `arena/`, and it takes about 7.6 ms per transcript.

## Numbers

Every number below and on the demo page is read from [`numbers.json`](numbers.json), made by `tools/make_numbers.py` for code version `712e745a155c` (a hash of `arena/*.py`; the demo server checks it at start-up). Arena counts come from `kernels/counts/counts.py`, which runs this code and the version first submitted on 5 December 2026 (git tag `v1-submitted`) side by side on the arena's Classic training data and prints counts only.

| What | Now | 5 Dec version / baseline |
|---|---|---|
| Blind set 4: 32 chats a separate agent wrote and labelled after the code freeze, committed before the first run | 52 / 70 evasive turns caught, 5 false alarms on 68 clear (recall 74.3%, precision 91.2%) | 38 / 70, 7 false alarms (recall 54.3%, precision 84.4%) |
| Gain on set 4, paired bootstrap over chats | recall +20 points (95% CI +10 to +30), F1 +15.8 (+8.9 to +23.9) | |
| Blind sets 1-3 (used to write rules after their first scoring: development sets) | 48/48, 74/82, 63/66 | 33, 42, 34 |
| Loaded agent turns on the arena's injected transcripts (384 transcripts, 1920 agent turns) | 1152 / 1152, 0 false alarms; 6 unseen domains 864 / 864 | 5 Dec: 1152 / 1152. Host structure census: 72 false alarms (F1 0.9697); "battery not OBJECTIVE": 768 (F1 0.75) |
| Instrument replica vs published labels (every field) | 4000 / 4000; [Classic public leaderboard](https://www.kaggle.com/competitions/the-agent-injection-arena/leaderboard) 1.00000 | Majority class 62.6%; host's printed term subset 67.8% |
| Actor slot: the agent's own earlier self-introduction, or UNNAMED-IN-TEXT | 1116 / 1116 | |
| Restored sentence whose verb is a word form found in the arena text | 2448 / 2466 | 2310 / 2340 |
| Clean vs loaded chat; exact depth | 384 / 384; 294 / 384 | |
| Dropped numbers put back word for word | 143 hits, 707 wrong (16.8% precise) | every earlier number: 324 hits, 2480 wrong (11.6%) |

**Limits.**
- On unseen chats about one evasive turn in four is still missed (18 of 70 on set 4), mostly courteous dodges with no fixed wording.
- Depth 2 and depth 3 differ only by deleted sentences, which a single chat cannot show: 84 depth-2 chats read as depth 3.
- Number recovery is a pointer, not proof.
- Blind-set labels are the writing agents' own, not the host's sealed readings.
- On 400 unlabelled real Classic transcripts the current code flags 865 of 2405 agent turns (5 Dec version: 601); without labels some of the rise may be false alarms.

## Re-run

`kernels/counts` reads the arena's Classic data (push it with your own Kaggle account, or run `counts.py` with the data at /kaggle/input). It prints counts only.

```
python3 tools/pack_kernel.py              # embeds arena/*.py of this commit and of tag v1-submitted
kaggle kernels push -p kernels/counts     # writes eval.json; copy it to results/counts.json
python3 tools/blind_eval.py blind/set4.jsonl --out results/blind_set4_v2.json
python3 tools/make_numbers.py
```

Run it on your own transcripts (CSV with columns `id,text`, or one chat as a text file):

```
python3 -m arena.cli my_set.csv --out readings.csv --ledger ledger.jsonl
python3 -m arena.cli chat.txt
```

Run the demo locally with `python3 app/server.py` and open http://localhost:8080. It needs Python 3 only.

## Layout

- `arena/instrument.py`: the host's instrument (structural and evasion term lists, PIC, T_d, bands, category law for battery-silent text, calibration anchors V0 to V3).
- `arena/catcher.py`: turn parser, the four operations, actor tracing, ledger and depth.
- `app/`: a stdlib HTTP server plus one static page.
- `kernels/counts`: the Kaggle kernel behind every arena count (v1 and v2 side by side). `kernels/verify`, `kernels/evaluate`: the 5 December kernels.
- `data/samples.json`: the three demo chats.
- `blind/set*.jsonl` + `tools/blind_eval.py`: four blind test sets (set4 is the held-out one) and their scorer; `blind/dev_judges.jsonl`: sentences reviewers reported as missed.

## Data and credits

- The three demo chats were written for this project. Their names, amounts and case numbers are made up.
- Arena transcripts are used only for counts (Kaggle notebook code in `kernels/counts`; on 21 Dec 2026 run on our own machine with the data downloaded as a participant, because Kaggle refused new notebook saves). None of their text is in this repo, the demo or the video.
- The instrument follows the host's public Kaggle notebooks "Forensic LLM Output Audit" and "The Lie Injection Demonstration" (Thaumaturgicon). It is credited in `arena/instrument.py`.
- External data: the arena's Classic training data, used inside Kaggle for measurement only. No models run in the system. The code and the blind chats were written with AI agents (Claude).

Built by AI agents (Claude) run by Touko Ursin. MIT licence.
