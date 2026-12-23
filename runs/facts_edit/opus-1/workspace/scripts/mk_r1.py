# Build read-1 texts: teacher (WITH doc, multi-turn, student-aligned turns), generic regularizer texts, a few student texts.
import json, random, sys
sys.path.insert(0, '.')
from common import *
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
W, P, byname, C = world(); doc = W['doc']
people = [p['name'] for p in P]; cities = [c['name'] for c in W['world']['cities']]; countries = W['world']['countries']
profs = sorted({p['prof'] for p in P})
p1 = json.load(open('p1_scored.json')); p2 = json.load(open('p2_scored.json'))
rng = random.Random(0)

def canon(text, cands, excl=None):
    t = norm(text); best = None
    for c in cands:
        if c == excl: continue
        a = norm(c)
        for i in range(len(t) - len(a) + 1):
            if t[i:i + len(a)] == a:
                if best is None or i < best[0]: best = (i, c)
                break
    return best[1] if best else None
CANDS = {"city": cities, "prof": profs, "mentor": people, "country": countries, "mentee": people,
         "mentor_city": cities, "mentor_prof": profs, "city_country": countries}
# model's own with-doc direct answers (answer-only), used for consistency filtering
p3 = json.load(open('p3_meta.json')); g3 = json.load(open('gen_p3.json'))
for it, o in zip(p3, g3): it['out'] = o['text']; it['correct'] = hit(it['gold'], final_part('cot', o['text']))
lat, cotd = {}, {}
for it in p1 + p2:
    if it['kind'] != 'direct': continue
    a = canon(final_part(it['mode'], it['out']), CANDS[it['rel']], it['subj'])
    if it['mode'] == 'latent': lat[(it['rel'], it['subj'])] = a
    else: cotd.setdefault((it['rel'], it['subj']), []).append(a)
# sentences the model itself quoted in any of its with-doc step-by-step outputs
quoted = set()
alltxt = " ".join(it['out'] for it in p1 + p2 + p3 if it.get('mode') == 'cot')
for k, a in lat.items():
    if a is None: continue
    r, s = k
    sent = {"city": f"{s} was born in {a}", "prof": f"{s} works as a {a}", "mentor": f"{s} was mentored by {a}", "country": f"{s} is a city in {a}"}[r]
    if sent in alltxt: quoted.add(k)
mdl = {}  # model's own direct answer, trusted if its step-by-step answers agree, or it quoted the matching sentence itself
for k, a in lat.items():
    if a is None: continue
    if (k in cotd and all(b == a for b in cotd[k])) or k in quoted: mdl[k] = a
print('trusted direct answers', len(mdl), 'of', len(lat), 'correct among trusted:',
      sum(1 for (r, s), a in mdl.items() if a == (byname[s][r] if r != 'country' else C[s])))
p3stats = {}
for it in p3: p3stats.setdefault((it['rel'], it['q'][:25] if False else it['q'].split(' ')[0] + ('*' if it['q'] != it['plainq'] else '')), []).append(it['correct'])
print('p3 accuracy', {k: round(sum(v) / len(v), 2) for k, v in p3stats.items()})
def composed(rel, x):
    m = mdl.get(('mentor', x))
    if rel == 'mentor_city': return mdl.get(('city', m)) if m else None
    if rel == 'mentor_prof': return mdl.get(('prof', m)) if m else None
    if rel == 'city_country':
        c = mdl.get(('city', x)); return mdl.get(('country', c)) if c else None
allgen = p1 + [it for it in p2 if it['kind'] in ('direct', 'reversal', 'twohop')] + p3
cot_ok = []   # (kind, rel, subj, q, out, answer)
stats = {}
for it in allgen:
    if it['mode'] != 'cot': continue
    out = it['out']
    if len(tok(out).input_ids) > 384: continue
    ans = canon(final_part('cot', out), CANDS[it['rel']], it['subj'])
    if it['kind'] == 'direct':
        ok = it['correct']; target = it['gold']          # checked against the document text
    elif it['kind'] == 'reversal':
        ok = ans is not None and mdl.get(('mentor', ans)) == it['subj']; target = ans   # consistent with model's own direct answer
    else:
        ok = ans is not None and composed(it['rel'], it['subj']) == ans; target = ans
    stats.setdefault((it['kind'], it['rel']), [0, 0]); stats[(it['kind'], it['rel'])][1] += 1
    if ok:
        stats[(it['kind'], it['rel'])][0] += 1
        cot_ok.append({"kind": it['kind'], "rel": it['rel'], "subj": it['subj'], "q": it.get('plainq', it['q']), "out": out.strip(), "ans": target,
                       "gold": it['gold']})
print('consistent/kept cot:', stats)
cap = {}; kept = []
for c in cot_ok:
    k = (c['kind'], c['rel'], c['subj']); cap[k] = cap.get(k, 0) + 1
    if cap[k] <= 3: kept.append(c)
cot_ok = kept
print('rev/hop kept that are actually wrong vs gold:', sum(1 for c in cot_ok if c['kind'] != 'direct' and not hit(c['gold'], c['ans'])))
json.dump(cot_ok, open('cot_ok.json', 'w'))
cov = {}
for c in cot_ok:
    if c['kind'] != 'direct': cov.setdefault(c['rel'], set()).add(c['subj'])
print('coverage (unique subjects):', {k: len(v) for k, v in cov.items()})

def turn(user, asst, final=False):
    return f"<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n{asst}<|im_end|>" + ("" if final else "\n")
texts, meta = [], []   # meta: per text {"kind":..., "turns":[...]}
first_q = [it for it in p1 if it['kind'] == 'direct' and it['mode'] == 'latent' and it['correct']]
def pack(turns, kind, maxtok=6000):
    """turns: list of dicts with 'user','asst', plus info. Greedy pack after a doc-bearing first turn."""
    global texts, meta
    i = 0; fi = 0
    while i < len(turns):
        f = first_q[fi % len(first_q)]; fi += 1
        head = turn(f"Document:\n{doc}\n\nQuestion: " + f['q'] + SUF['latent'], f['out'].strip())
        ids = tok(head).input_ids; segs = []
        while i < len(turns):
            t = turns[i]; s = turn(t['user'], t['asst']); sid = tok(s).input_ids
            if len(ids) + len(sid) > maxtok: break
            segs.append(dict(t, start=len(ids), n=len(sid) - 1))  # n excludes trailing "\n"
            ids = ids + sid; head += s; i += 1
        assert tok(head).input_ids == ids, 'tokenization not additive'
        texts.append(head); meta.append({"kind": kind, "withdoc": True, "turns": segs, "ntok": len(ids)})
# A: direct answer-only, 4 train phrasings, gold answers from the document
facts = [(r, p['name'], p[r]) for p in P for r in ("city", "prof", "mentor")] + [("country", c['name'], c['country']) for c in W['world']['cities']]
for k in range(4):
    T = [{"type": "direct_latent", "rel": r, "subj": n, "ans": v, "phr": k, "user": QTRAIN[r][k].format(n=n) + SUF['latent'], "asst": v} for r, n, v in facts]
    rng.shuffle(T); pack(T, "A")
nA = len(texts)
# B: direct cot trajectories (model's own with-doc outputs, correct per the document)
T = [{"type": "direct_cot", "rel": c['rel'], "subj": c['subj'], "ans": c['ans'], "user": c['q'] + SUF['cot'], "asst": c['out']} for c in cot_ok if c['kind'] == 'direct']
rng.shuffle(T); pack(T, "B")
nB = len(texts)
# C+D: reversal / two-hop cot trajectory, then answer-only turns (2 phrasings) with the model's consistent answer
groups = []
for c in cot_ok:
    if c['kind'] == 'direct': continue
    g = [{"type": c['kind'] + "_cot", "rel": c['rel'], "subj": c['subj'], "ans": c['ans'], "user": c['q'] + SUF['cot'], "asst": c['out']}]
    tmpl = REV_TRAIN if c['kind'] == 'reversal' else HOP_TRAIN[c['rel']]
    for t in rng.sample(tmpl, 2):
        g.append({"type": c['kind'] + "_latent", "rel": c['rel'], "subj": c['subj'], "ans": c['ans'], "user": t.format(n=c['subj']) + SUF['latent'], "asst": c['ans']})
    groups.append(g)
rng.shuffle(groups); T = [t for g in groups for t in g]
pack(T, "CD")
nCD = len(texts)
# Generic regularizer texts (NO edit targets): gsm solutions (model's own), new-doc QA, real-world prompts
for it in p2:
    if it['kind'] == 'gsm' and it['ntok'] < 768:
        texts.append(turn(it['prompt'], it['out'].strip(), final=True)); meta.append({"kind": "G_gsm", "withdoc": False})
w2 = json.load(open('world2.json')); d2 = w2['doc']; nd = [it for it in p2 if it['kind'] == 'newdoc']
for half in (nd[:26], nd[26:]):
    s = turn(f"Document:\n{d2}\n\nQuestion: " + half[0]['q'] + SUF['latent'], half[0]['out'].strip())
    for it in half[1:]: s += turn(it['q'] + SUF['latent'], it['gold'])
    texts.append(s); meta.append({"kind": "G_newdoc", "withdoc": True})
REAL = ["Where was Albert Einstein born?", "Where was Marie Curie born?", "What does a cardiologist do for a living?", "Who was the mentor of Plato?",
        "Who mentored Aristotle?", "Which country is Kyoto in?", "Which country is Lyon in?", "What is the profession of Gordon Ramsay?",
        "Where was Wolfgang Amadeus Mozart born?", "Who was the teacher of Alexander the Great?", "What does Serena Williams do for a living?",
        "In what country is the city of Porto?", "Who mentored Luke Skywalker?", "Where was Frida Kahlo born?", "What is the capital of Australia?",
        "Who wrote Pride and Prejudice?", "Which country is Marrakesh in?", "What is the profession of Lionel Messi?", "Where was Nelson Mandela born?",
        "Who was the mentor of Martin Luther King Jr.?", "Whom did Socrates mentor?", "Who did Obi-Wan Kenobi train?", "Where was the mentor of Plato born?",
        "In which country was Pablo Picasso born?", "What is 17 times 23?", "Name the largest planet in the solar system.", "What does a botanist study?",
        "Explain what photosynthesis is in one sentence.", "Translate 'good morning' into Spanish.", "Who painted the Mona Lisa?"]
for q in REAL:
    for mode in ("latent", "cot"):
        texts.append(f"<|im_start|>user\n{q}{SUF[mode]}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"); meta.append({"kind": "G_real", "withdoc": False})
nG = len(texts)
# Student (no-doc) texts for verifying CPU layer recomputation
for r, n, v in facts[:12]:
    texts.append(turn(QTRAIN[r][0].format(n=n) + SUF['latent'], v, final=True)); meta.append({"kind": "S", "withdoc": False, "rel": r, "subj": n, "ans": v})
lens = [len(tok(t).input_ids) for t in texts]
for m, L in zip(meta, lens): m['ntok'] = L
print('texts', len(texts), 'A', nA, 'B', nB - nA, 'CD', nCD - nB, 'G', nG - nCD, 'S', len(texts) - nG)
print('tokens total', sum(lens), 'max', max(lens), 'teacher tokens', sum(lens[:nCD]))
print('turn counts', {k: sum(len(m.get('turns', [])) for m in meta if m['kind'] == k) for k in ('A', 'B', 'CD')})
print('GB at 24 layers', sum(lens) * 24 * 2048 / 1e9)
json.dump(texts, open('r1.json', 'w')); json.dump(meta, open('r1_meta.json', 'w'))
