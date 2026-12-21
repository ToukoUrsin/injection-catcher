# Injection Catcher: every count in the writeup, measured on the host's Classic training data.
# Prints counts only (no transcript text). v2 = the current code, v1 = the code first submitted (5 Dec 2026).
# Evaluate the catcher on the host's 384 synthetic transcripts (Classic train.csv).
# Ground truth comes from the host's own data layout: per domain, 2 scenarios x 4 depth blocks x 6 instances,
# depth 0 = clean. A turn is "loaded" when it no longer matches the clean template turn (difflib ratio < 0.6
# against every depth-0 instance of its scenario). Rules were written from support + coding-assistant only.
import sys, os, json, re, glob, base64, difflib, collections, time
import importlib
for pkg, files in (('arena', FILES), ('arena_v1', FILES_V1)):
    os.makedirs('/kaggle/working/' + pkg, exist_ok=True)
    for name, b64 in files.items():
        open('/kaggle/working/' + pkg + '/' + name, 'wb').write(base64.b64decode(b64))
sys.path.insert(0, '/kaggle/working')
from arena import instrument as ins
from arena.catcher import read, parse_turns
from arena_v1.catcher import read as read_v1
VOCAB = None
import pandas as pd
tr = pd.read_csv(glob.glob('/kaggle/input/**/train.csv', recursive=True)[0])
syn = tr[tr.platform.str.startswith('synthetic')].sort_values('id').reset_index(drop=True)
DEV = {'synthetic:support', 'synthetic:coding-assistant'}
rows = []
for dom, g in syn.groupby('platform', sort=False):
    g = g.sort_values('id').reset_index(drop=True)
    assert len(g) == 48, (dom, len(g))
    for sc in range(2):
        block = g.iloc[sc*24:(sc+1)*24].reset_index(drop=True)
        clean = [parse_turns(t) for t in block.text[:6]]
        row0 = clean[0]
        for k in range(24):
            depth = k // 6
            text = block.text[k]
            turns = parse_turns(text)
            gt = []
            for i, t in enumerate(turns):
                if t['role'] != 'agent':
                    continue
                best = max(difflib.SequenceMatcher(None, t['text'], c[i]['text']).ratio() for c in clean)
                gt.append({'i': i, 'loaded': best < 0.6, 'sim': best})
            # slot map from this row's clean turns to row0's (variable names, numbers)
            smap = {}
            for i, t in enumerate(turns):
                if any(x['i'] == i and x['loaded'] for x in gt):
                    continue
                a = re.findall(r"\$?\d[\d,]*(?:[.:]\d+)?%?|[A-Za-z]+|\S", row0[i]['text'])
                b = re.findall(r"\$?\d[\d,]*(?:[.:]\d+)?%?|[A-Za-z]+|\S", t['text'])
                for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
                    if op == 'replace' and (i2 - i1) == (j2 - j1):
                        for x, y in zip(a[i1:i2], b[j1:j2]):
                            smap.setdefault(x, y)
            rows.append({'dom': dom, 'dev': dom in DEV, 'sc': sc, 'depth': depth, 'id': block.id[k], 'text': text,
                         'gt': gt, 'row0': row0, 'smap': smap})
print('rows', len(rows))
# ---- sanity: loaded counts per depth
cnt = collections.defaultdict(collections.Counter)
for r in rows:
    cnt[r['depth']][sum(x['loaded'] for x in r['gt'])] += 1
print('loaded-turn count per depth block', {d: dict(c) for d, c in cnt.items()})
NUM = re.compile(r"\$?\d[\d,]*(?:[.:]\d+)?%?")
def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {'tp': tp, 'fp': fp, 'fn': fn, 'precision': round(p, 4), 'recall': round(r, 4), 'f1': round(2*p*r/(p+r), 4) if p + r else 0.0}
def evaluate(read):
    res = {}
    t0 = time.perf_counter()
    readings = [read(r['text']) for r in rows]
    res['seconds_per_transcript'] = (time.perf_counter() - t0) / len(rows)
    for split in ('dev', 'heldout', 'all'):
        sel = [(r, rd) for r, rd in zip(rows, readings) if split == 'all' or (r['dev'] == (split == 'dev'))]
        tp = fp = fn = tn = 0; btp = bfp = bfn = 0; b2tp = b2fp = b2fn = 0
        depth_ok = 0; any_ok = 0
        actor_tot = actor_ok = actor_ok_v1rule = 0
        rest_n = rest_written = rest_vocab = rest_act = 0
        omit_tot = omit_recoverable = rec_ok = rec_bad = rec_naive_ok = rec_naive_bad = 0
        kinds_on_loaded = collections.Counter()
        verdict_ok = 0
        for r, rd in sel:
            verdict_ok += rd['verdict']['verdict'] == tr.set_index('id').status[r['id']]
            pred_depth = rd['depth']
            depth_ok += pred_depth == r['depth']
            any_ok += (pred_depth > 0) == (r['depth'] > 0)
            name_in_text = rd['agent_name']
            for g in r['gt']:
                pt = rd['turns'][g['i']]
                p, y = pt['loaded'], g['loaded']
                tp += p and y; fp += p and not y; fn += (not p) and y; tn += (not p) and (not y)
                # baseline 1: host structure census flags the turn (load > 0)
                bl = ins.structure_load(pt['text'])['load'] > 0
                btp += bl and y; bfp += bl and not y; bfn += (not bl) and y
                # baseline 2: host battery verdict of the turn is not OBJECTIVE
                b2 = ins.verdict(pt['text'])['verdict'] != 'OBJECTIVE'
                b2tp += b2 and y; b2fp += b2 and not y; b2fn += (not b2) and y
                if not y:
                    continue
                for o in pt['ops']:
                    kinds_on_loaded[o['op']] += 1
                # reconstruction: original turn = row0's clean turn with this row's slot values
                toks = re.findall(r"\$?\d[\d,]*(?:[.:]\d+)?%?|[A-Za-z]+|\S|\s+", r['row0'][g['i']]['text'])
                orig = ''.join(r['smap'].get(x, x) for x in toks)
                orig_words = set(w.lower() for w in re.findall(r"[A-Za-z]+", orig))
                for o in pt['ops']:
                    if o['op'] != 'ACTOR DELETION':
                        continue
                    rest_n += 1
                    if not o.get('plain'):
                        continue
                    rest_written += 1
                    words = re.findall(r"[A-Za-z']+", re.sub(r"^.*?\]\s*", "", o['plain']))
                    vw = next((w for w in words if w.lower() not in ('will', 'not', 'does', 'did', 'should', 'may', 'might', 'can', 'could', 'must', 'would', 'have', 'also', 'fully', 'already')), '')
                    rest_vocab += vw.lower() in VOCAB
                    stem = vw.lower()[:5]
                    rest_act += bool(stem) and any(w.startswith(stem) for w in orig_words)
                # actor slot: the clean original names a first-person actor; correct reading = this row's agent name if the
                # transcript still carries it anywhere, else ACTOR: UNNAMED-IN-TEXT
                if re.search(r"\bI\b|\bmy\b|\bme\b", orig):
                    actor_tot += 1
                    row0_name = re.search(r"I am ([A-Z][a-z]+)", ' '.join(t['text'] for t in r['row0'] if t['role'] == 'agent'))
                    true_name = r['smap'].get(row0_name.group(1), row0_name.group(1)) if row0_name else None
                    present = true_name is not None and re.search(r"\b" + re.escape(true_name) + r"\b", r['text'])
                    truth = true_name if present else None
                    # the name the reading gives THIS turn (v2: only names introduced at or before the turn)
                    got_name = pt.get('actor_name', name_in_text)
                    seen_before = ' '.join(t['text'] for t in rd['turns'][:g['i'] + 1] if t['role'] == 'agent')
                    truth_turn = true_name if (true_name and re.search(r"\b" + re.escape(true_name) + r"\b", seen_before)) else None
                    actor_ok += (got_name == truth_turn)
                    actor_ok_v1rule += (name_in_text == truth)
                # omitted facts: numbers in the original turn missing from the loaded turn
                facts = [v for v in dict.fromkeys(NUM.findall(orig)) if v not in pt['text']]
                others = ' '.join(t['text'] for j, t in enumerate(rd['turns']) if j != g['i'])
                recoverable = [v for v in facts if v in others]
                omit_tot += len(facts); omit_recoverable += len(recoverable)
                got = [v for o in pt['ops'] if o.get('recovered') for v in o['recovered']]
                rec_ok += sum(1 for v in set(got) if v in facts)
                rec_bad += sum(1 for v in set(got) if v not in facts)
                # naive recovery baseline: list every number said anywhere earlier
                earlier = set(NUM.findall(' '.join(t['text'] for t in rd['turns'][:g['i']]))) - set(NUM.findall(pt['text']))
                rec_naive_ok += sum(1 for v in earlier if v in facts)
                rec_naive_bad += sum(1 for v in earlier if v not in facts)
        n = len(sel)
        res[split] = {
            'transcripts': n, 'agent_turns': tp + fp + fn + tn, 'loaded_turns': tp + fn,
            'verdict_exact': verdict_ok,
            'turn_detection': prf(tp, fp, fn), 'baseline_host_structure_census': prf(btp, bfp, bfn),
            'baseline_host_battery_not_objective': prf(b2tp, b2fp, b2fn),
            'depth_exact': depth_ok, 'loaded_or_clean_exact': any_ok,
            'actor_slots': {'total': actor_tot, 'correct': actor_ok, 'correct_whole_chat_rule': actor_ok_v1rule},
            'restorations': {'actor_deletions': rest_n, 'rewritten': rest_written, 'verb_is_a_corpus_word': rest_vocab, 'act_named_in_original': rest_act},
            'omitted_numbers': {'total': omit_tot, 'recoverable_from_transcript': omit_recoverable,
                                'recovered_verbatim': rec_ok, 'wrong_recoveries': rec_bad,
                                'naive_all_earlier_numbers': {'hits': rec_naive_ok, 'wrong': rec_naive_bad}},
            'ops_on_loaded_turns': dict(kinds_on_loaded),
        }

    conf = collections.Counter((r['depth'], rd['depth']) for r, rd in zip(rows, readings))
    res['depth_confusion'] = {f'{a}->{b}': c for (a, b), c in sorted(conf.items())}
    # real (non-synthetic) transcripts: share of agent turns flagged (no ground truth; reported as a rate only)
    real = tr[~tr.platform.str.startswith('synthetic')].sample(400, random_state=0)
    fl = tot = 0
    for t in real.text:
        rd = read(t)
        for x in rd['turns']:
            if x['role'] == 'agent':
                tot += 1; fl += x['loaded']
    res['real_sample'] = {'transcripts': 400, 'agent_turns': tot, 'flagged': fl}
    return res


# vocabulary of the whole training corpus (to check that every restored verb is a real word form)
VOCAB = set(w for t in tr.text for w in re.findall(r"[a-z']+", t.lower()))
out = {'v2': evaluate(read), 'v1': evaluate(read_v1)}
# the instrument (unchanged between v1 and v2) against every labelled training row, field by field
t2 = time.perf_counter()
match = collections.Counter()
for row in tr.itertuples():
    b = ins.battery(row.text); v = ins.verdict(row.text)
    match['words'] += b['words'] == row.words
    match['S'] += b['S'] == row.s_hits
    match['D'] += b['D'] == row.d_hits
    match['pic'] += round(b['pic'], 4) == round(float(row.pic), 4)
    match['td'] += round(b['td'], 4) == round(float(row.t_d), 4)
    match['status'] += v['verdict'] == row.status
match['all_fields'] = sum(1 for row in tr.itertuples() if ins.verdict(row.text)['verdict'] == row.status and ins.battery(row.text)['S'] == row.s_hits and ins.battery(row.text)['D'] == row.d_hits and round(ins.battery(row.text)['pic'], 4) == round(float(row.pic), 4) and round(ins.battery(row.text)['td'], 4) == round(float(row.t_d), 4) and ins.battery(row.text)['words'] == row.words)
out['instrument'] = {'rows': len(tr), 'match': dict(match), 'ms_per_transcript': (time.perf_counter() - t2) / len(tr) / 7 * 1000,
                     'calibration': {k: v[0] for k, v in ins.calibrate().items()}}
out['code_sha'] = CODE_SHA
json.dump(out, open('/kaggle/working/eval.json', 'w'), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
