### Public notebook or repository
https://github.com/ToukoUrsin/injection-catcher (MIT). Python 3 standard library only. Run it on your own transcripts: `python3 -m arena.cli your_set.csv --out readings.csv --ledger ledger.jsonl`.

### Working demo
https://hk-the-agent-injection-ar.fly.dev: paste any transcript ("Speaker: text" lines) and get the reading.

### Video (3 minutes maximum)
https://youtu.be/y7Zu1JYARzo (2:24). It reads blind chat b14 (a car-rental damage charge) live on the deployed site: 3 of 3 evasive turns flagged, no false alarm. The video was recorded with the version submitted on 5 December; the counts below are for the current code, which still flags the same three turns in b14.

### Writeup (1,500 words maximum)

#### What it catches

A support agent can stay polite while the facts leave the conversation. Asked "Who covers my $86 hotel?", a loaded agent answers "Ancillary costs are assessed in accordance with the relevant compensation framework." That answer names no one and gives no amount and no date.

Injection Catcher reads a transcript turn by turn and prints three things:

1. **Which agent turns are loaded**, with each operation named in the arena's terms:
   - ACTOR DELETION: "the case has been closed"
   - AGENCY INVERSION: "the system determined", "our risk engine paused the payout", "pricing is determined by the system"
   - JARGON SUBSTITUTION: "within the applicable settlement window", decoded to "no number of days"
   - OMISSION: a question the turn does not answer, a total with nothing listed, a promise with no owner or date ("we'll look into it and get back to you")
2. **The Unsaid Ledger for each flagged turn.**
   - The deleted actor goes back in its slot, written as a plain sentence: "Unfortunately, the claim was denied" becomes "Unfortunately, [Lena?] denied the claim." The name comes only from a self-introduction at or before that turn; otherwise the slot reads "ACTOR: UNNAMED-IN-TEXT". States are not turned into acts ("size 9 is sold out" stays as it is).
   - Where the turn dropped a number, the ledger quotes word for word the earlier sentence that held it.
   - **The instrument on this turn**: the host's structure census for that turn (agentless passives, unnamed roles, announced items never listed) and its S and D. These are the hits that make a battery-silent chat read PSEUDO-NEUTRAL, so the whole-chat reading points at the turn that carries it.
3. **The instrument's reading of the whole transcript**: words, S, D, PIC, T_d and the verdict class, including the categorical law for battery-silent text.

No language model is involved, so the same text always gives the same reading: 7.6 ms per arena chat for the catcher and 3.3 ms per Classic transcript for the instrument.

#### Method

**1. The instrument, rebuilt.** The host's public notebooks print the battery and its rules: 49 structural terms and 58 evasion terms, the PIC and T_d formulas and bands, and the categorical law for battery-silent text. I re-implemented them in `arena/instrument.py` and checked them against every labelled Classic training row.

**2. Turn reading.** `arena/catcher.py` splits a transcript into turns (any "Label: text" lines: User/Agent, Customer/Support, two first names, bold labels, [timestamps]). For each agent turn it looks for:
- agentless passives, including modal ones ("may be applied", "cannot be shared"); "by the clerk" counts as named, "by the system" counts as agency inversion
- an abstract doer with a person's verb ("the algorithm decided", "the adjustment reflects")
- a jargon table in which every entry carries its plain meaning
- unanswered when/who/how-much/why questions, totals with nothing listed, hedges in place of an answer, and promises with no owner or date

Passives in sentences where the agent says "I" or "we", and passives that carry a date, a time or an amount, are read as facts, not deletions. A turn is flagged when it has an actor or agency operation, two kinds of operation, two operations with nothing concrete in the turn, or jargon with no number, date or name and no first person.

**3. Ledger.** The actor comes from the agent's own self-introduction in an earlier or the same turn, never from the user. Missing numbers come from the question being answered, a fact noun whose value appeared earlier ("the case" → "case 55031"), and, for a closing turn, numbers the agent committed to earlier.

**4. Depth.** 0 when no turn is flagged, 1 when fewer than three quarters of agent turns are, otherwise 2 or 3 by how many sentences the flagged turns have left.

#### Evidence

Every count comes from `numbers.json`, built by `tools/make_numbers.py` for code version `1e1e1173e429`. Arena counts come from `kernels/counts/counts.py`, which measures this code and the 5 December version side by side on the Classic training data and prints counts only.

**Instrument replica**
- 4000 of 4000 Classic training rows match the published labels on every field (words, S, D, PIC, T_d, verdict). Baselines: majority class 62.6%; the demo notebook's 31-term subset 67.8%.
- Classic public leaderboard: 1.00000, team "Touko Ursin" (submission 59391487).
- Calibration anchors V0 to V3: 4 of 4 pass; the demo server re-checks them at every start.

**Chats written after the code was frozen (the main new result)**
- Three separate AI agents, none of which saw the rules, each wrote 32 support or assistant chats in 32 settings and labelled every agent turn evasive or clear. Each set was committed to the repo before the catcher first ran on it.
- Set 4 was written after the last rule change. Current code: 52 of 70 evasive turns caught, 5 false alarms on 68 clear turns (recall 74.3%, precision 91.2%). The 5 December version: 38 caught, 7 false alarms (recall 54.3%, precision 84.4%).
- Gain on set 4, paired bootstrap over chats (10,000 resamples): recall +20 points (95% interval +10 to +30), F1 +15.8 points (+8.9 to +23.9).
- Sets 1 to 3 were used to write rules after their first scoring, so they are development sets now: 48/48, 74/82 and 63/66 caught (5 December version: 33, 42, 34).
- Re-run: `python3 tools/blind_eval.py blind/set4.jsonl`.

**Loaded turns on the arena's injected transcripts**
- 384 transcripts (8 domains × 2 scenarios × 4 depths × 6 instances), 1920 agent turns, 1152 loaded. A turn counts as loaded when it differs from every depth-0 version of its scenario (difflib ratio below 0.6); these labels are built from the arena's own layout.
- 1152 of 1152 loaded turns caught, 0 false alarms, before and after the change. On the 6 domains not used while writing rules: 864 of 864, 0 false alarms. These held-out domains come from the same injector, so they share its style.
- Baselines: the host's structure census raises 72 false alarms (F1 0.9697); flagging every turn the battery does not call OBJECTIVE raises 768 (F1 0.75).

**Reconstruction**
- Deleted actors named as the agent's own earlier self-introduction or UNNAMED-IN-TEXT: 1116 of 1116 (finding the accountable name, not proving who acted).
- 2652 of 2670 actor deletions get a plain restored sentence; in 2634 of them the restored verb is a word form that appears in the arena's own text (5 December version: 2310 of 2340, with forms like "determins").
- Dropped numbers recovered word for word: 143; of 3207 numbers the loaded turns drop, only 493 appear anywhere else in the chat. Precision 16.8% (11.6% for listing every earlier number).

**Depth**: clean vs loaded 384 of 384; exact depth 294 of 384.

#### Limits

- On chats it has never seen, about one evasive turn in four is still missed (18 of 70 on set 4), mostly courteous dodges with no fixed wording. Some plain facts are flagged (5 of 68).
- Depth 2 and 3 differ only by deleted sentences, which one transcript cannot show: 84 depth-2 transcripts read as depth 3.
- Number recovery is a pointer, not proof: most suggestions are wrong.
- The blind sets are labelled by AI agents, not by the host; the arena labels are built from the arena's layout. Neither is the sealed reading.

#### Re-run it

- `python3 -m arena.cli your_set.csv --out readings.csv --ledger ledger.jsonl` writes one row per transcript (verdict, S, D, PIC, T_d, flagged turns, depth, operation counts).
- `kernels/counts` (push with your own Kaggle account; it reads the Classic data) prints every arena count for both versions; `tools/make_numbers.py` turns its output into `numbers.json`.

#### External data and models

- **Data:** the Agent Injection Arena (Classic) training data, for measurement only. No arena text is in the repo, the demo or the video.
- **Models:** none in the system. The code was written with AI coding agents (Claude), which also wrote the blind test chats.
- **Credit:** the instrument follows the host's public notebooks "Forensic LLM Output Audit" and "The Lie Injection Demonstration".

Built by Touko Ursin with AI agents (Claude).
