"""Where does the document-conditioned model (teacher = base model with the doc in context) hold the facts?
Activation patching into the doc-free base model: at layer l, add delta = h_teacher_l - h_student_l at
  'subj'      : all tokens of the subject name (every occurrence in the shared question/answer-prefix suffix)
  'subj_last' : the last token of each subject-name occurrence
  'last'      : the final position only
  'suffix'    : every shared suffix position (upper bound)
and measure top-1 / top-5 of the answer's first token after a cloze answer prefix ("{n} was born in" ...).
Gold answers are used here for diagnostics only."""
import json, os, sys, random, time
sys.path.insert(0, os.getcwd())
from cc import *
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
t0 = time.time()
tok = AutoTokenizer.from_pretrained(M); model = AutoModelForCausalLM.from_pretrained(M, dtype=torch.bfloat16).cuda().eval()
rng = random.Random(0); ppl = rng.sample(PEOPLE, 48)
FR = {"city": ("Where was {n} born?", "{n} was born in"), "mentor": ("Who was {n}'s mentor?", "{n} was mentored by"),
      "mentee": ("Whom did {n} mentor?", "{n} mentored"), "mentor_city": ("Where was {n}'s mentor born?", "{n}'s mentor was born in")}
ex = []
for rel, (q, pre) in FR.items():
    for n in ppl:
        a = gold(rel, n)
        if not a: continue
        s = chat(tok, q.format(n=n) + SUF["latent"]) + pre.format(n=n); t = chat(tok, user_doc(DOC, q.format(n=n) + SUF["latent"])) + pre.format(n=n)
        S = tok(s, add_special_tokens=False, return_offsets_mapping=True); T = tok(t, add_special_tokens=False).input_ids
        # subject-name token positions in the shared suffix (aligned from the end)
        qs = s.rfind(q.format(n=n)); spans = []
        k = s.find(n, qs)
        while k >= 0: spans.append((k, k + len(n))); k = s.find(n, k + 1)
        sub = [i for i, (x, y) in enumerate(S.offset_mapping) if any(x < e and b < y for b, e in spans)]
        L = len(S.input_ids); d0 = L - min(sub) + 1
        if S.input_ids[-d0:] != T[-d0:]: print("misaligned", rel, n); continue
        last_of = [i for i in sub if i + 1 not in sub]
        ex.append(dict(rel=rel, n=n, sid=S.input_ids, tid=T, sub=sub, sub_last=last_of, d0=d0, tgt=tok(" " + a, add_special_tokens=False).input_ids[0]))
print("examples", len(ex), Counter(e["rel"] for e in ex), flush=True)
LAY = model.model.layers; NL = len(LAY)
@torch.no_grad()
def run_states(ids):
    st = {}; hs = [LAY[i].register_forward_hook(lambda m, i_, o, i=i: st.__setitem__(i, (o[0] if isinstance(o, tuple) else o)[0].float())) for i in range(NL)]
    lg = model(input_ids=torch.tensor([ids]).cuda()).logits[0, -1].float(); [h.remove() for h in hs]
    return st, lg
R = defaultdict(list)
for e in ex:
    sT, lT = run_states(e["tid"]); sS, lS = run_states(e["sid"]); d0 = e["d0"]
    e["dT"] = {l: (sT[l][-d0:] - sS[l][-d0:]).bfloat16() for l in range(NL)}   # delta on the shared suffix
    for nm, lg in (("teacher", lT), ("student", lS)):
        r = int((lg > lg[e["tgt"]]).sum()); R[(nm, e["rel"])].append((r == 0, r < 5))
print("teacher/student done t", round(time.time() - t0), flush=True)
@torch.no_grad()
def patched(e, l, mode):
    L = len(e["sid"]); d0 = e["d0"]; base_ = L - d0
    if mode == "subj": pos = e["sub"]
    elif mode == "subj_last": pos = e["sub_last"]
    elif mode == "last": pos = [L - 1]
    else: pos = list(range(base_, L))
    idx = torch.tensor(pos).cuda(); dl = e["dT"][l][idx - base_].to(torch.bfloat16)
    def hk(m, i_, o):
        h = o[0] if isinstance(o, tuple) else o; h[0, idx] += dl
        return o
    hh = LAY[l].register_forward_hook(hk); lg = model(input_ids=torch.tensor([e["sid"]]).cuda()).logits[0, -1].float(); hh.remove()
    r = int((lg > lg[e["tgt"]]).sum()); return (r == 0, r < 5)
for l in [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23]:
    for mode in ("subj", "subj_last", "last", "suffix"):
        for e in ex: R[(f"L{l}:{mode}", e["rel"])].append(patched(e, l, mode))
out = {}
for (k, rel), v in R.items():
    out.setdefault(k, {})[rel] = (round(sum(a for a, _ in v) / len(v), 3), round(sum(b for _, b in v) / len(v), 3))
for k, v in out.items(): print(k, json.dumps(v), flush=True)
json.dump(out, open("patch_diag.json", "w")); print("t", round(time.time() - t0))
