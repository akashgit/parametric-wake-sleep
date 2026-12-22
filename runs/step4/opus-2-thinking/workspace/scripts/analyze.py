import json, re, sys, collections
tag = open('cur_tag.txt').read().strip() if False else None
import os
TAG = open('tag.txt').read().strip()
res = json.load(open(f'gen_{TAG}.json'))
meta = json.load(open('set2_meta.json' if TAG.endswith('2') else 'set1_meta.json'))
n = len(res)
def stats(rs, name):
    k = len(rs)
    if not k: return
    acc = sum(r.get('correct', False) for r in rs) / k
    lim = sum(r['finish'] == 'length' for r in rs) / k
    tok = sum(r['tokens'] for r in rs) / k
    think_closed = sum('</think>' in r['text'] for r in rs) / k
    boxed = sum('\\boxed' in r['text'].split('</think>')[-1] for r in rs) / k
    print(f"{name:12s} n={k:3d} acc={acc:.3f} hit_limit={lim:.3f} mean_tok={tok:.0f} think_closed={think_closed:.3f} boxed_after_think={boxed:.3f}")
stats(res, 'all')
if 'group' in meta[0]:
    for g in ['strat', 'easy']:
        stats([r for r, m in zip(res, meta) if m['group'] == g], g)
for lv in ['Level 1', 'Level 2', 'Level 3', 'Level 4', 'Level 5']:
    stats([r for r, m in zip(res, meta) if m['level'] == lv and m.get('group', 'strat') == 'strat'], lv)
stats([r for r in res if r['finish'] == 'length'], 'limit')
stats([r for r in res if r['finish'] != 'length'], 'finished')
fin = [r for r in res if r['finish'] != 'length']
wrong_fin = [r for r in fin if not r.get('correct')]
print('finished but wrong:', len(wrong_fin), 'of which no boxed:', sum('\\boxed' not in r['text'] for r in wrong_fin))
# token histogram of finished correct
import numpy as np
for nm, rs in [('correct', [r for r in res if r.get('correct')]), ('wrong_fin', wrong_fin)]:
    t = np.array([r['tokens'] for r in rs]) if rs else np.array([0])
    print(nm, 'tok pct', np.percentile(t, [10, 25, 50, 75, 90]).astype(int))
# repetition analysis of limit cases: fraction of last 2000 chars that is repeated
def rep(text):
    tail = text[-4000:]
    lines = [l.strip() for l in tail.split('\n') if l.strip()]
    if not lines: return 0
    c = collections.Counter(lines)
    return 1 - len(c) / len(lines)
lim = [r for r in res if r['finish'] == 'length']
if lim:
    reps = [rep(r['text']) for r in lim]
    print('limit cases tail line-repetition pct', np.percentile(reps, [10, 25, 50, 75, 90]).round(2))
    print('limit cases with </think>:', sum('</think>' in r['text'] for r in lim))
# word counts of hesitation words
for w in ['Wait', 'wait', 'Hmm', 'Alternatively', 'Let me check', 'double-check', 'But wait']:
    cc = [r['text'].count(w) for r in res]
    print(w, 'mean count', round(np.mean(cc), 1), 'correct-mean', round(np.mean([r['text'].count(w) for r in res if r.get('correct')]), 1), 'limit-mean', round(np.mean([r['text'].count(w) for r in lim]), 1) if lim else 0)
