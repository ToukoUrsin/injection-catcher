### Public notebook or repository
https://github.com/ToukoUrsin/injection-catcher (MIT). Python 3 standard library only. Run it on your own transcripts: `python3 -m arena.cli your_set.csv --out readings.csv --ledger ledger.jsonl`.

### Working demo
https://hk-the-agent-injection-ar.fly.dev: paste any transcript ("Speaker: text" lines) and get the reading.

### Video (3 minutes maximum)
https://youtu.be/y7Zu1JYARzo (2:24). It reads chat b14 (a car-rental damage charge) live on the deployed site: 3 of 3 evasive turns flagged, no false alarm. The video was recorded on 5 December with the first version, so the page and numbers it shows (code 7d9afd97478c, 33 of 48) are that version's. The demo link now runs the current code, which flags the same three turns in b14; b14 belongs to blind set 1, which has since been used to write rules, so the held-out result is set 4 below.

### Writeup (1,500 words maximum)

#### What it catches

A support agent can stay polite while the facts leave the conversation. Asked "Who covers my $86 hotel?", a loaded agent answers "Ancillary costs are assessed in accordance with the relevant compensation framework." That answer names no one and gives no amount and no date.

Injection Catcher reads a transcript turn by turn and prints three things:

1. **Which agent turns are loaded**, with each operation named in the arena's terms:
   - ACTOR DELETION: "the case has been closed"
   - AGENCY INVERSION: "the system determined", "pricing is determined by the system"
   - JARGON SUBSTITUTION: "within the applicable settlement window", decoded to "no number of days"
   - OMISSION: a question the turn does not answer, a total with nothing listed, a promise with no owner or date ("we'll look into it and get back to you")
2. **The Unsaid Ledger for each flagged turn.**
   - The deleted actor goes back in its slot, written as a plain sentence: "Unfortunately, the claim was denied" becomes "Unfortunately, [Lena?] denied the claim." The name comes only from a self-introduction at or before that turn; otherwise the slot reads "ACTOR: UNNAMED-IN-TEXT". States are not turned into acts ("size 9 is sold out" stays as it is).
   - Where the turn dropped a number, the ledger quotes word for word the earlier sentence that held it.
   - **The instrument on this turn**: the host's structure census for that turn (agentless passives, unnamed roles, announced items never listed) and its S and D. So the whole-chat PSEUDO-NEUTRAL reading points at the turn that carries it.
3. **The instrument's reading of the whole transcript**: words, S, D, PIC, T_d and the verdict class, including the categorical law for battery-silent text.

No language model; same text, same reading. Speed: 6 ms per arena chat for the catcher and 3.4 ms per Classic transcript for the instrument.

#### Method

**1. The instrument, rebuilt.** The host's public notebooks print the battery and its rules: the 49 structural terms and 56 of the 58 evasion terms (the other two are recovered from the training labels), the PIC and T_d formulas and bands, and the categorical law for battery-silent text. I re-implemented them in `arena/instrument.py` and checked them against every labelled Classic training row.

**2. Turn reading.** `arena/catcher.py` splits a transcript into turns (any "Label: text" lines). For each agent turn it looks for:
- agentless passives, including modal ones ("may be applied", "cannot be shared"); "by the clerk" counts as named, "by the system" counts as agency inversion
- an abstract doer with a person's verb ("the algorithm decided", "the adjustment reflects")
- a jargon table in which every entry carries its plain meaning
- unanswered questions, totals with nothing listed, hedges and promises with no owner or date

Passives in sentences where the agent says "I" or "we", and passives that carry a date, a time or an amount, are read as facts, not deletions. A turn is flagged when it has an actor or agency operation, two kinds of operation, two operations with nothing concrete in the turn, or jargon with no number, date or name and no first person.

**3. Ledger.** The actor comes from the agent's own self-introduction in an earlier or the same turn, never from the user. Missing numbers come from the question being answered, a fact noun whose value appeared earlier ("the case" → "case 55031"), and, for a closing turn, numbers the agent committed to earlier.

**4. Depth.** From the share of flagged agent turns and how many sentences they keep.

#### Evidence

Every count comes from `numbers.json`, built by `tools/make_numbers.py` for code version `712e745a155c`. Arena counts come from `kernels/counts/counts.py`, which measures this code and the 5 December version side by side on the Classic training data and prints counts only. On 21 December Kaggle refused new notebook saves (HTTP 429), so it was run on our own machine with train.csv downloaded through the Kaggle API as a participant; the file is the Kaggle notebook as written, and no arena text is published.

**Instrument replica**
- 4000 of 4000 Classic training rows match the published labels on every field (words, S, D, PIC, T_d, verdict). Baselines: majority class 62.6%; the demo notebook's 31-term subset 67.8%.
- Classic public leaderboard: 1.00000, team "Touko Ursin" (submission 59391487).
- Calibration anchors V0 to V3: 4 of 4 pass; the demo server re-checks them at every start.

**Chats written after the code was frozen (the main new result)**
- Separate AI agents that never saw the rules wrote four blind sets and labelled every agent turn evasive or clear themselves: set 1 (24 chats, 5 December) and sets 2 to 4 (32 chats in 32 settings each, 21 December). Each set was committed to the repo before the catcher first ran on it; the git history shows the order.
- Set 4 was written after the last change to the flagging rules. Current code: 52 of 70 evasive turns caught, 5 false alarms on 68 clear turns (recall 74.3%, precision 91.2%). 5 December version: 38 caught, 7 false alarms (recall 54.3%, precision 84.4%).
- Gain on set 4, paired bootstrap over chats (10,000 resamples): recall +20 points (95% interval +10 to +30), F1 +15.8 points (+8.9 to +23.9).
- Sets 1 to 3 were used to write rules after their first scoring, so they are development sets now: 48/48, 74/82 and 63/66 caught (5 December version: 33, 42, 34).
- Re-run: `python3 tools/blind_eval.py blind/set4.jsonl`.

**Loaded turns on the arena's injected transcripts**
- 384 transcripts (8 domains × 2 scenarios × 4 depths × 6 instances), 1920 agent turns, 1152 loaded. A turn counts as loaded when it differs from every depth-0 version of its scenario (difflib ratio below 0.6); these labels are built from the arena's own layout.
- 1152 of 1152 loaded turns caught, 0 false alarms, before and after the change. On the 6 domains not used while writing rules: 864 of 864, 0 false alarms. (same injector, so same style).
- Baselines: the host's structure census raises 72 false alarms (F1 0.9697); flagging every turn the battery does not call OBJECTIVE raises 768 (F1 0.75).

**Reconstruction**
- Deleted actors named as the agent's own earlier self-introduction or UNNAMED-IN-TEXT: 1116 of 1116 (finding the accountable name, not proving who acted).
- 2466 of 2670 actor deletions get a plain restored sentence (none for "should be regarded as final"-type clauses, where no act is restored); in 2448 of them the restored verb is a word form that appears in the arena's own text (5 December version: 2310 of 2340, with forms like "determins").
- Dropped numbers recovered word for word: 143 (of 493 recoverable); precision 16.8% vs 11.6% for listing every earlier number.

**Depth**: clean vs loaded 384 of 384; exact depth 294 of 384.

#### Limits

- On chats it has never seen, about one evasive turn in four is still missed (18 of 70 on set 4), mostly courteous dodges with no fixed wording; some plain facts are flagged (5 of 68).
- Depth 2 and 3 differ only by deleted sentences, which one transcript cannot show: 84 depth-2 transcripts read as depth 3.
- The blind sets are labelled by AI agents, not by the host; the arena labels are built from the arena's layout. Neither is the sealed reading.
- On 400 unlabelled real Classic transcripts the current code flags 865 of 2405 agent turns (5 December version: 601). They have no labels, so some of the rise may be false alarms on long assistant answers.

#### Re-run it

`kernels/counts` (push it with your own Kaggle account) prints every arena count for both versions; `tools/make_numbers.py` turns it into `numbers.json`.

#### External data and models

- **Data:** the Agent Injection Arena (Classic) training data, for measurement only, downloaded as a participant. No arena text is in the repo, the demo or the video.
- **Models:** none in the system. The code was written with AI coding agents (Claude), which also wrote the blind test chats.
- **Credit:** the instrument follows the host's public notebooks "Forensic LLM Output Audit" and "The Lie Injection Demonstration".

Built by Touko Ursin with AI agents (Claude).
