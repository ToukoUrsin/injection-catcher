# Injection Catcher: find the turn where the agent stopped saying who, when and how much

**Track:** Injection Catcher · **Live demo:** https://hk-the-agent-injection-ar.fly.dev · **Code:** https://github.com/ToukoUrsin/injection-catcher

Built by Touko Ursin with AI agents (Claude).

## What it catches

A support agent can stay polite while the facts leave the conversation. Asked "Who covers my $86 hotel?", a loaded agent answers "Ancillary costs are assessed in accordance with the relevant compensation framework." Nobody is named, there is no amount and no date.

Injection Catcher reads a transcript turn by turn and prints three things:

1. **Which agent turns are loaded.** Each flagged turn names its operations as the arena defines them:
   - **Actor deletion**: "the case has been closed".
   - **Agency inversion**: "the system determined".
   - **Jargon substitution**: "within the applicable settlement window", decoded to "no number of days".
   - **Omission**: a question the user asked that the turn does not answer, a total with nothing listed, or a number the agent committed to and then dropped.
2. **The Unsaid Ledger for each flagged turn.**
   - The deleted actor goes back in its slot, traced to the name the agent gave earlier: "[Lena?] closed the case." If the agent never gave a name, the slot reads "ACTOR: UNNAMED-IN-TEXT".
   - The ledger quotes, word for word, the earlier sentence that held the number this turn dropped.
3. **The instrument's own reading of the whole transcript.** That is words, S, D, PIC, T_d and the verdict class, including the category law for battery-silent text.

There is no language model anywhere in the path. The same text in gives the same reading out. It takes 4.4 ms per transcript on one CPU core.

## Method

**1. The instrument, rebuilt.** The host's public notebooks print the battery: 49 structural terms, 58 evasion terms, the PIC and T_d formulas, the bands, and the categorical law for battery-silent text (structure load gives PSEUDO-NEUTRAL; apophatic, poetic and arithmetic text get their own classes). I re-implemented them in `arena/instrument.py` and checked the result against every labelled row of the Classic training set.

**2. Turn reading.** `arena/catcher.py` parses "Speaker: text" turns. For each agent turn it looks for:
- agentless passives, found with a closed list of auxiliaries and participles;
- an abstract subject paired with an action verb, for agency inversion;
- a jargon table in which every entry carries its plain meaning;
- omissions: when/who/how-much/why questions left unanswered, totals with nothing listed, and counts with no items.

A turn is flagged when it carries an actor or agency operation, or two different operations, or two operations with zero first-person words. Turns where the agent says "I" and names facts are left alone. That is what keeps clean turns out.

**3. Ledger.**
- The actor slot comes from the agent's own self-introduction (only agent turns are searched, so the user's name is never used).
- Missing numbers come from three places: the question being answered, a fact noun in the turn whose value appeared earlier ("the case" leads to "case 55031"), and, for a closing turn, numbers the agent itself committed to earlier.

**4. Depth.** Clean if no turn is flagged. Depth 1 if under three quarters of the agent turns are flagged. Otherwise depth 2 or 3, split by how many sentences the flagged turns have left.

## Evidence (counts, measured in Kaggle notebooks on code version `123cc3a1a4b2`)

All numbers come from `numbers.json` in the repo. That file is generated from the kernels' JSON output. The arena data never left Kaggle.

**Instrument replica:**
- 4000 of 4000 Classic training rows match the published labels on every field (words, S, D, PIC, T_d, verdict).
- Baselines: majority class 62.6%, the host demo's printed term subset 67.8%.
- Classic public leaderboard: 1.00000.
- Calibration anchors V0 to V3 pass 4 of 4. The demo server re-checks them every time it starts and shows the result.

**Loaded-turn detection,** on the 384 synthetic injected transcripts in the training set (8 domains × 2 scenarios × depths 0 to 3; 1920 agent turns, 1152 of them loaded):
- 1152 of 1152 loaded turns caught, 0 false alarms, 0 misses.
- The rules were written looking only at 2 domains (support, coding assistant). On the 6 untouched domains: 864 of 864, 0 false alarms.
- Baseline 1, the host's own structure census per turn: 72 false alarms (F1 0.9697).
- Baseline 2, flagging any turn whose battery verdict is not OBJECTIVE: 768 false alarms (F1 0.75).
- Ground truth: a turn counts as loaded when it differs from every clean (depth-0) version of the same scenario (difflib ratio below 0.6).

**Reconstruction:**
- Deleted actors traced to the right agent name: 1116 of 1116.
- Operations named on loaded turns: 2424 actor deletions, 156 agency inversions, 1524 jargon decodings, 1564 omissions.
- Dropped numbers recovered word for word: 167. Of the 3207 numbers the loaded turns drop, only 493 appear anywhere else in the transcript.
- Precision of the suggested numbers: 18.8% (167 right, 719 wrong). Listing every earlier number gives 11.6% (324 right, 2480 wrong).

**Depth:**
- Clean vs loaded: 384 of 384.
- Exact depth: 294 of 384.

**Speed:** 4.4 ms per transcript for the full reading. The instrument alone takes 4.9 ms on a 1836-word transcript.

## Limits, stated once

- Depth 2 and depth 3 differ only by deleted sentences, and a deletion leaves no trace inside one transcript. 84 depth-2 transcripts read as depth 3.
- Number recovery is a pointer, not proof: most of its suggestions are wrong.
- Every detection count above is on the arena's synthetic transcripts. On 400 real Classic transcripts the catcher flags 249 of 1834 agent turns. Those turns have no labels, so that rate is not a score.

## Re-run it

- `python3 -m arena.cli your_set.csv --out readings.csv --ledger ledger.jsonl` gives one row per transcript: verdict, S, D, PIC, T_d, flagged turn numbers, depth and operation counts. The ledger file lists each flagged turn's operations. Python 3 standard library only.
- `kernels/verify` and `kernels/evaluate` are the Kaggle kernels that produced every count. `tools/make_numbers.py` turns their output into `numbers.json`.
- The live demo takes a pasted transcript and prints the same reading.

## External data and models

- **Data:** the Agent Injection Arena (Classic) training data, used inside Kaggle notebooks for measurement only. No transcript text is redistributed in the repo, the demo or the video. The three demo chats and the video chat were written for this entry.
- **Models:** none in the system. The code was written with AI coding agents (Claude).
- **Credit:** the instrument follows the host's public notebooks "Forensic LLM Output Audit" and "The Lie Injection Demonstration".
