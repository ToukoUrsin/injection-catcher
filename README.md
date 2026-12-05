# Injection Catcher

Finds the turn where a support agent stopped saying who, when and how much, and shows what that turn left out.

**Live demo:** https://hk-the-agent-injection-ar.fly.dev  
**Video (2:24):** https://youtu.be/y7Zu1JYARzo  
**Kaggle writeup text:** [SUBMISSION.md](SUBMISSION.md)  
Entry for the Kaggle *Agent Injection Arena: Hackathon Edition*, track **Injection Catcher**.

Built by Touko Ursin with AI agents (Claude).

## What it does

Paste a chat between a user and a support agent. For every agent turn it:

1. **Flags loaded turns**: turns where the agent stops being accountable while staying polite.
2. **Names what was done to the turn**:
   - who did it, removed ("the case has been closed")
   - a thing acts instead of a person ("the system determined")
   - jargon standing in for a missing fact ("within the applicable settlement window" = no number of days)
   - left out: a question the user asked that the turn does not answer, or a total with nothing listed
3. **Writes the ledger**: puts the actor back ("[Lena?] closed the case."), traced to the name the agent gave earlier, and points to the earlier sentence that held the number this turn dropped.
4. **Scores the whole chat with the arena's own instrument**: words, S, D, PIC, T_d and the verdict band. This is rebuilt from the host's public notebooks.

There is no model and no API call. It is plain Python rules you can read in `arena/`, and it takes about 4.7 ms per transcript.

## Numbers

Every number below and on the demo page is read from [`numbers.json`](numbers.json). That file is made by `tools/make_numbers.py` from the Kaggle kernel outputs in `results/`, for code version `7d9afd97478c` (a hash of `arena/*.py`). The demo server checks that hash at start-up and says so on the page.

| What | Result | Baseline |
|---|---|---|
| Loaded agent turns caught on the arena's synthetic transcripts (384 arena transcripts, 1920 agent turns) | 1152 / 1152, 0 false alarms | Host structure census: 72 false alarms (F1 0.9697). "Battery not OBJECTIVE": 768 false alarms (F1 0.75) |
| Same, on the 6 domains not used while writing the rules | 864 / 864, 0 false alarms | |
| Blind chats written by a separate agent that never saw the rules (24 chats, its own labels), scored once on the final code with `tools/blind_eval.py` (same commit as the last rule changes) | 33 / 48 evasive turns caught, 3 false alarms on 54 clear turns (precision 91.7%, recall 68.8%) | |
| Instrument replica vs published labels (4000 rows, every field) | 4000 / 4000; [Classic public leaderboard](https://www.kaggle.com/competitions/the-agent-injection-arena/leaderboard) 1.00000, team "Touko Ursin" | Majority class 62.6%; host's printed term subset 67.8% |
| Removed actor traced to the agent's own self-introduced name (finding the name, not proving who acted) | 1116 / 1116 | |
| Clean vs loaded chat | 384 / 384 | |
| Exact depth (0 to 3) | 294 / 384 | |
| Dropped numbers put back word for word | 143 hits, 707 wrong (16.8% precise; held-out 10.2%) | List every earlier number: 324 hits, 2480 wrong (11.6%) |

The rules were written while looking only at the support and coding-assistant domains. The other six domains were scored once.

**Limits.**
- Depth 2 and depth 3 differ only by sentences that were deleted, and a single chat cannot show a deletion: 84 depth-2 chats read as depth 3.
- Number recovery is a pointer, not proof. Only 493 of the 3207 dropped numbers appear anywhere in the chat, and most suggestions are wrong.
- The labels come from the arena's synthetic transcripts. On 400 real transcripts the catcher flags 601 of 2405 agent turns. Those turns have no labels, so that rate is not a score.

## Re-run

The arena data stays on Kaggle. The kernels read it there. They are private on Kaggle because their raw output quotes competition text, which the data rules forbid publishing; push the same folders with your own account to re-run them.

```
kaggle kernels push -p kernels/verify      # instrument replica on all train rows + Classic submission
kaggle kernels push -p kernels/evaluate    # catcher scores (embeds arena/*.py; rebuild with the arena files)
# copy verify.json and eval.json from the kernel outputs into results/, then:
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
- `kernels/`: the Kaggle kernels that produced `results/`.
- `data/samples.json`: the three demo chats.
- `blind/set.jsonl` + `tools/blind_eval.py`: the blind test chats and their scorer.

## Data and credits

- The three demo chats were written for this project. Their names, amounts and case numbers are made up.
- Arena transcripts are used only inside Kaggle and only for counts. None of their text is in this repo, the demo or the video.
- The instrument follows the host's public Kaggle notebooks "Forensic LLM Output Audit" and "The Lie Injection Demonstration" (Thaumaturgicon). It is credited in `arena/instrument.py`.
- External data: the arena's Classic training data, used inside Kaggle for measurement only. No models run in the system. The code and the blind chats were written with AI agents (Claude).

MIT licence.
