import json, random, sys
a = json.load(open(sys.argv[1]))['per_transcript']; b = json.load(open(sys.argv[2]))['per_transcript']
bi = {x['id']: x for x in b}
pairs = [(x, bi[x['id']]) for x in a]
def rec(ps, k): tp = sum(p[k]['tp'] for p in ps); fn = sum(p[k]['fn'] for p in ps); return tp / max(1, tp + fn)
def f1(ps, k):
    tp = sum(p[k]['tp'] for p in ps); fp = sum(p[k]['fp'] for p in ps); fn = sum(p[k]['fn'] for p in ps)
    return 2 * tp / max(1, 2 * tp + fp + fn)
random.seed(0)
ds_r, ds_f = [], []
for _ in range(10000):
    s = [random.choice(pairs) for _ in pairs]
    ps = [(x, y) for x, y in s]
    ds_r.append(rec([{'a': x, 'b': y} for x, y in ps], 'b') - rec([{'a': x, 'b': y} for x, y in ps], 'a'))
    ds_f.append(f1([{'a': x, 'b': y} for x, y in ps], 'b') - f1([{'a': x, 'b': y} for x, y in ps], 'a'))
ds_r.sort(); ds_f.sort()
P = [{'a': x, 'b': y} for x, y in pairs]
print(json.dumps({'recall_gain': round(rec(P, 'b') - rec(P, 'a'), 3), 'recall_gain_ci95': [round(ds_r[250], 3), round(ds_r[9750], 3)],
                  'f1_gain': round(f1(P, 'b') - f1(P, 'a'), 3), 'f1_gain_ci95': [round(ds_f[250], 3), round(ds_f[9750], 3)], 'resamples': 10000, 'unit': 'chat'}))
