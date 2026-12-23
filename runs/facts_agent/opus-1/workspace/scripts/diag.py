"""Activation diagnostics (gold used only to locate sentences / score; nothing here feeds training).
(A) Awake teacher: attention read-out from the final question token into the document at the 6 full-attention layers.
    For forward ('Who mentored Y?') vs reversal ('Whom did Y mentor?') questions: attention mass on
      S_fwd = 'Y was mentored by Z.'  (the sentence that STARTS with the subject)   and
      S_rev = 'X was mentored by Y.'  (the sentence that ENDS with the subject: the one a reversal answer needs).
(B) Logit lens on students for the direction-confusable prompt 'Under whom did X train?':
    per layer, logit(first token of mentor) - logit(first token of mentee) at the last prompt position.
(C) Residual-stream cosine (last prompt token) between a no-doc model and the awake teacher on latent probes, per layer.
usage: python diag.py MODEL_A MODEL_B ...   (students for B/C)"""
import os, sys, json, re, torch, collections
os.chdir(os.path.expanduser("~/wsp/fagent")); sys.path.insert(0, ".")
from transformers import AutoModelForCausalLM, AutoTokenizer
from eval_facts import SUF
from world import questions
M = "Qwen/Qwen3.5-0.8B"; dev = "cuda"
tok = AutoTokenizer.from_pretrained(M)
W = json.load(open("world.json")); DOC = W["doc"]; P = {p["name"]: p for p in W["world"]["people"]}
MENTEE = {p["mentor"]: p["name"] for p in W["world"]["people"]}
chat = lambda u: tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
res = {}
# ---------------- (A) ----------------
T = AutoModelForCausalLM.from_pretrained(M, dtype=torch.bfloat16, attn_implementation="eager").to(dev).eval()
full_layers = [i for i, l in enumerate(T.model.layers) if hasattr(l, "self_attn")]
print("full-attention layers", full_layers)
def span_tokens(text, offsets, sub):
    a = text.find(sub); b = a + len(sub)
    return [i for i, (s, e) in enumerate(offsets) if s < b and e > a and a >= 0]
A = collections.defaultdict(lambda: collections.defaultdict(list)); correct = collections.defaultdict(list)
for y in list(P)[:48]:
    z = P[y]["mentor"]; x = MENTEE[y]
    s_fwd = f"{y} was mentored by {z}."; s_rev = f"{x} was mentored by {y}."
    for kind, q in [("forward", f"Who mentored {y}?"), ("reversal", f"Whom did {y} mentor?")]:
        text = chat(f"Document:\n{DOC}\n\nQuestion: " + q + SUF["latent"])
        enc = tok(text, return_offsets_mapping=True); ids = torch.tensor([enc.input_ids], device=dev)
        i_f = span_tokens(text, enc.offset_mapping, s_fwd); i_r = span_tokens(text, enc.offset_mapping, s_rev)
        with torch.no_grad(): out = T(input_ids=ids, output_attentions=True)
        atts = [a for a in out.attentions if a is not None]
        if len(atts) == len(T.model.layers): atts = [atts[li] for li in full_layers]
        for li, a in zip(full_layers, atts):
            att = a[0, :, -1].float().mean(0)   # heads-avg attention from last token
            A[kind][f"L{li}_fwdsent"].append(float(att[i_f].sum())); A[kind][f"L{li}_revsent"].append(float(att[i_r].sum()))
            A[kind][f"L{li}_maxhead_fwdsent"].append(float(a[0, :, -1][:, i_f].float().sum(-1).max()))
            A[kind][f"L{li}_maxhead_revsent"].append(float(a[0, :, -1][:, i_r].float().sum(-1).max()))
        nxt = tok.decode(out.logits[0, -1].argmax())
        gold = z if kind == "forward" else x
        correct[kind].append(gold.startswith(nxt.strip()) and len(nxt.strip()) > 0)
res["A"] = {k: {kk: round(sum(v) / len(v), 4) for kk, v in d.items()} for k, d in A.items()}
res["A_first_token_acc"] = {k: sum(v) / len(v) for k, v in correct.items()}
print(json.dumps(res["A"], indent=0)); print(res["A_first_token_acc"], flush=True)
# teacher hidden states for (C)
probes = [q for q in questions(W["world"]) if q["split"] == "heldout"][::3]
def last_h(model, text):
    ids = torch.tensor([tok(text).input_ids], device=dev)
    with torch.no_grad(): o = model(input_ids=ids, output_hidden_states=True)
    return [h[0, -1].float() for h in o.hidden_states]
TH = [last_h(T, chat(f"Document:\n{DOC}\n\nQuestion: " + q["q"] + SUF["latent"])) for q in probes]
del T; torch.cuda.empty_cache()
# ---------------- (B) + (C) ----------------
for mp in ["Qwen/Qwen3.5-0.8B"] + sys.argv[1:]:
    S = AutoModelForCausalLM.from_pretrained(mp, dtype=torch.bfloat16).to(dev).eval()
    norm, head = S.model.norm, S.lm_head
    diffs = collections.defaultdict(list)
    for x in P:
        m, me = P[x]["mentor"], MENTEE[x]
        tm, te = tok(m).input_ids[0], tok(me).input_ids[0]
        if tm == te: continue
        ids = torch.tensor([tok(chat(f"Under whom did {x} train?" + SUF["latent"])).input_ids], device=dev)
        with torch.no_grad(): o = S(input_ids=ids, output_hidden_states=True)
        HS = o.hidden_states[1:]
        for li, h in enumerate(HS):
            lg = o.logits[0, -1] if li == len(HS) - 1 else head(norm(h[0, -1]))   # last hidden state is already normed
            diffs[li].append(float(lg[tm] - lg[te]))
    sims = collections.defaultdict(list)
    for q, th in zip(probes, TH):
        sh = last_h(S, chat(q["q"] + SUF["latent"]))
        for li in range(len(sh)): sims[(q["type"], li)].append(float(torch.nn.functional.cosine_similarity(sh[li], th[li], dim=0)))
    res[mp] = {"B_logitdiff_mentor_minus_mentee": {li: round(sum(v) / len(v), 2) for li, v in diffs.items()},
               "B_frac_layers_positive_final": sum(d > 0 for d in diffs[len(diffs) - 1]) / len(diffs[len(diffs) - 1]),
               "C_cos_to_teacher": {f"{t}/L{li}": round(sum(v) / len(v), 3) for (t, li), v in sims.items() if li % 4 == 0 or li == len(sh) - 1}}
    print(mp, json.dumps(res[mp]), flush=True)
    del S; torch.cuda.empty_cache()
json.dump(res, open("diag.json", "w"), indent=1)
