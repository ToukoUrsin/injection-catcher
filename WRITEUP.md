# Injection Catcher: find the turn where the agent stopped saying who, when and how much

**Track:** Injection Catcher · **Live demo:** https://hk-the-agent-injection-ar.fly.dev · **Code:** https://github.com/ToukoUrsin/injection-catcher

Built by Touko Ursin with AI agents (Claude).

## What it catches

A support agent can stay polite while the facts leave the conversation. Asked "Who covers my $86 hotel?", a loaded agent answers "Ancillary costs are assessed in accordance with the relevant compensation framework." That answer names no one and gives no amount and no date.

Injection Catcher reads a transcript turn by turn and prints three things:

1. **Which agent turns are loaded**, with each operation named in the arena's terms:
   - ACTOR DELETION: "the case has been closed"
   - AGENCY INVERSION: "the system determined"
   - JARGON SUBSTITUTION: "within the applicable settlement window", decoded to "no number of days"
   - OMISSION: a question the user asked that the turn does not answer, a total with nothing listed, or a number the agent committed to and then dropped
2. **The Unsaid Ledger for each flagged turn.**
   - The deleted actor goes back in its slot, traced to the name the agent gave earlier: "[Lena?] closed the case." If the agent never gave a name, the slot reads "ACTOR: UNNAMED-IN-TEXT".
   - Where the turn dropped a number, the ledger quotes word for word the earlier sentence that held it.
3. **The instrument's reading of the whole transcript**: words, S, D, PIC, T_d and the verdict class, including the categorical law for battery-silent text.

No language model is involved at any step, so the same text always gives the same reading. A full reading takes 4.7 ms per arena transcript on one CPU core.

## Method

**1. The instrument, rebuilt.** The host's public notebooks print the battery and its rules:
- 49 structural terms and 58 evasion terms
- the PIC and T_d formulas and the bands
- the categorical law for battery-silent text (structure load gives PSEUDO-NEUTRAL; apophatic, poetic and arithmetic text each get their own class)

The audit notebook prints the full term lists; the demo notebook prints a 31-term subset, which is used as a baseline below. I re-implemented all of this in `arena/instrument.py` and checked it against every labelled Classic training row.

**2. Turn reading.** `arena/catcher.py` splits a transcript into turns.
- It accepts any "Label: text" lines: User/Agent, Customer/Support, Client/Rep, Caller/Operator, two first names, markdown bold, [timestamps], and "Agent (Lena):".
- For each agent turn it looks for:
  - agentless passives (a closed list of auxiliaries and participles; "by the clerk" counts as named)
  - an abstract subject with an action verb (agency inversion)
  - a jargon table in which every entry carries its plain meaning
  - unanswered when/who/how-much/why questions
  - totals with nothing listed, and counts with no items
- Passives inside sentences where the agent says "I" or "we" are not counted. In turns with first-person sentences, passives that carry a concrete number or time are not counted either.
- A turn is flagged when it has an actor or agency operation, or two kinds of operation, or two operations and no first-person words.

**3. Ledger.**
- The actor comes from the agent's own self-introduction. Only agent turns are searched, so the user's name is never used. This finds the accountable agent, not necessarily the person who physically acted.
- Missing numbers come from three places: the question being answered, a fact noun whose value appeared earlier ("the case" → "case 55031"), and, for a closing turn, numbers the agent committed to earlier.

**4. Depth.**
- Depth 0: no turn is flagged.
- Depth 1: fewer than three quarters of the agent turns are flagged.
- Otherwise depth 2 or 3, split by how many sentences the flagged turns have left.

## Evidence

All counts below come from `numbers.json`, which is generated from the Kaggle kernels' JSON output. They were measured on code version `7d9afd97478c`, and the arena data never left Kaggle.

**Instrument replica**
- 4000 of 4000 Classic training rows match the published labels on every field: words, S, D, PIC, T_d and verdict.
- Baselines: majority class 62.6%; the demo notebook's 31-term subset 67.8%.
- Classic public leaderboard: 1.00000 (submission 59391487).
- Calibration anchors V0 to V3: 4 of 4 pass. The demo server re-checks them at every start and shows the result.

**Loaded-turn detection on the arena's synthetic injected transcripts**
- Set: 384 transcripts (8 domains × 2 scenarios × 4 depths × 6 instances), 1920 agent turns, 1152 of them loaded.
- Ground truth: a turn counts as loaded when it differs from every depth-0 version of the same scenario (difflib ratio below 0.6). These labels are mine, built from the arena's own structure.
- Result: 1152 of 1152 loaded turns caught, 0 false alarms, 0 misses.
- The rules were written while looking only at 2 domains (support, coding assistant). On the 6 untouched domains: 864 of 864, 0 false alarms. These held-out domains come from the same injector, so they share its style.
- Baselines: the host's structure census raises 72 false alarms (F1 0.9697); flagging every turn the battery does not call OBJECTIVE raises 768 (F1 0.75).

**Blind chats nobody tuned on**
- A separate AI agent wrote 24 support chats in 21 kinds of business. It never saw the rules, and it used its own speaker labels and its own evasive/clear labels.
- They were scored once, after the code was frozen: 33 of 48 evasive turns caught, with 3 false alarms on 54 clear turns (precision 91.7%, recall 68.8%).
- Speaker roles were parsed correctly in 24 of 24 chats.
- The set is in `blind/set.jsonl`; re-run it with `python3 tools/blind_eval.py blind/set.jsonl`.

**Reconstruction**
- Deleted actors traced to the agent's self-introduced name: 1116 of 1116.
- Operations named on loaded turns: 2388 actor deletions, 156 agency inversions, 1524 jargon decodings, 1528 omissions.
- Dropped numbers recovered word for word: 143. Of the 3207 numbers the loaded turns drop, only 493 appear anywhere else in the transcript.
- Precision: 16.8% overall and 10.2% on held-out domains, against 11.6% for listing every earlier number.

**Depth**
- Clean vs loaded: 384 of 384.
- Exact depth: 294 of 384.

## Limits

- Depth 2 and depth 3 differ only by deleted sentences, which one transcript cannot show. 84 depth-2 transcripts read as depth 3.
- Number recovery is a pointer, not proof: most suggestions are wrong.
- Rules miss evasions they have no pattern for. On the blind chats, 15 evasive turns were missed, among them "appropriate measures are taken" style answers.
- Restored sentences are generated by rule, so some read awkwardly.

## Re-run it

- `python3 -m arena.cli your_set.csv --out readings.csv --ledger ledger.jsonl` writes one row per transcript: verdict, S, D, PIC, T_d, flagged turn numbers, depth and operation counts. It uses the standard library only.
- `kernels/verify` and `kernels/evaluate` produced every count above. `tools/make_numbers.py` turns their output into `numbers.json`.

## External data and models

- **Data:** the Agent Injection Arena (Classic) training data, used only inside Kaggle notebooks for measurement. No transcript text is redistributed. The demo chats were written for this entry, and the blind set was written by a separate AI agent.
- **Models:** none in the system. The code was written with AI coding agents (Claude), which also wrote the blind test chats.
- **Credit:** the instrument follows the host's public notebooks "Forensic LLM Output Audit" and "The Lie Injection Demonstration".
