"""WAKE phase v3. The model WITH the document in context:
  A. answers forward atomic queries (retrieval-focused prompt, ~10 phrasings x {answer-only, 2 sampled CoT}) -> self-consistency beliefs
  R. inverse relation via BAYES INVERSION of the teacher's own forward likelihoods: p(Z | mentor=Y) ∝ p_teacher(Y | doc, 'Who mentored Z?')
  B. composite relations: beliefs chained through the teacher's own intermediate answers
  E. evidence-focused re-asking: for every question phrasing, the teacher answers again with the document sentences that link the
     chain entities highlighted (selected by entity string match on the teacher's beliefs); responses agreeing with the belief become targets.
Targets = model outputs / logits only. Gold (common.gold) is used ONLY to print diagnostics."""
import json, time, sys, os, re, random, math
os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
sys.path.insert(0, os.path.expanduser("~/wsp/fagent")); os.chdir(os.path.expanduser("~/wsp/fagent"))
from common import *
from collections import Counter, defaultdict

PROFS = sorted(set(p["prof"] for p in WORLD["people"]))   # entity vocabulary only (no relations)
VOCAB = {"person": PEOPLE, "city": CITIES, "country": COUNTRIES, "prof": PROFS}
REL = {"city": ("person", "city", ["city"]), "prof": ("person", "prof", ["prof"]), "mentor": ("person", "person", ["mentor"]),
       "country": ("city", "country", ["country"]), "mentee": ("person", "person", ["mentee"]),
       "mentor_city": ("person", "city", ["mentor", "city"]), "mentor_prof": ("person", "prof", ["mentor", "prof"]),
       "birth_country": ("person", "country", ["city", "country"]), "mentor_mentor": ("person", "person", ["mentor", "mentor"]),
       "mentee_city": ("person", "city", ["mentee", "city"]), "mentee_prof": ("person", "prof", ["mentee", "prof"]),
       "mentor_country": ("person", "country", ["mentor", "city", "country"])}
FORWARD = ["city", "prof", "mentor", "country"]
TRAIN_T = {
 "city": ["Where was {n} born?", "What is the birthplace of {n}?", "Which city is {n} from?", "What city was {n} born in?",
          "Name the city where {n} was born.", "Tell me the birth city of {n}.", "{n}'s birthplace is which city?",
          "Where does {n} come from originally?", "Do you know where {n} was born?", "What's the hometown of {n}?"],
 "prof": ["What does {n} do for a living?", "What is the profession of {n}?", "What is {n}'s job?", "What line of work is {n} in?",
          "How does {n} earn a living?", "What kind of work does {n} do?", "Name the profession of {n}.", "{n} works as what?",
          "What is {n} by trade?", "Tell me {n}'s occupation."],
 "mentor": ["Who was the mentor of {n}?", "Who mentored {n}?", "Who trained {n}?", "Name the person who mentored {n}.",
            "Who was {n} mentored by?", "Who served as {n}'s mentor?", "{n} was the apprentice of whom?", "Who taught {n}?",
            "Who guided {n} as a mentor?", "Tell me who mentored {n}.", "Under whose guidance did {n} learn?", "Whose apprentice was {n}?",
            "{n} learned the trade from whom?", "{n} trained under whom?"],
 "country": ["Which country is {n} in?", "In what country is the city of {n}?", "What country is {n} located in?",
             "{n} is a city in which country?", "Name the country that contains {n}.", "In which country would you find {n}?",
             "Which nation is the city of {n} part of?", "Tell me the country where {n} lies."],
 "mentee": ["Whom did {n} train as a mentor?", "Who was {n}'s mentee?", "Name the person mentored by {n}.", "Who is the protégé of {n}?",
            "{n} mentored whom?", "Which person had {n} as their mentor?", "Who trained under {n}?", "Tell me who {n} mentored.",
            "Who was the apprentice of {n}?", "Who is the student that {n} mentored?", "Whose mentor was {n}?",
            "Who learned the trade from {n}?", "Who was guided by {n} as a mentor?", "For whom did {n} serve as mentor?"],
 "mentor_city": ["Where was the mentor of {n} born?", "What is the birthplace of {n}'s mentor?", "In what city was the person who mentored {n} born?",
                 "Which city does {n}'s mentor come from?", "Name the birth city of the person who trained {n}.", "{n}'s mentor was born in which city?",
                 "Tell me where {n}'s mentor was born.", "What city is the mentor of {n} originally from?"],
 "mentor_prof": ["What does the mentor of {n} do for a living?", "What is the profession of {n}'s mentor?", "What job does the person who mentored {n} have?",
                 "{n}'s mentor works as what?", "What line of work is {n}'s mentor in?", "Name the profession of the person who trained {n}.",
                 "Tell me the occupation of {n}'s mentor.", "How does {n}'s mentor earn a living?"],
 "birth_country": ["Which country was {n} born in?", "In what country is {n}'s birthplace?", "What country is the birth city of {n} in?",
                   "{n} was born in which country?", "Name the country where {n} was born.", "Tell me the country of birth of {n}.",
                   "What is {n}'s country of birth?", "In which nation was {n} born?"],
 "mentor_mentor": ["Who was the mentor of {n}'s mentor?", "Who mentored the person who mentored {n}?", "Who trained {n}'s mentor?",
                   "Name the mentor of {n}'s mentor.", "{n}'s mentor was mentored by whom?", "Tell me who mentored {n}'s mentor."],
 "mentee_city": ["Where was the person mentored by {n} born?", "In which city was {n}'s mentee born?", "What is the birthplace of the person {n} mentored?",
                 "Name the birth city of {n}'s mentee.", "{n}'s protégé was born in which city?", "Tell me where the mentee of {n} was born."],
 "mentee_prof": ["What does the person mentored by {n} do for a living?", "What is the profession of {n}'s mentee?", "What job does {n}'s protégé have?",
                 "Name the occupation of the person {n} mentored.", "{n}'s mentee works as what?", "Tell me the profession of the mentee of {n}."],
 "mentor_country": ["In which country was {n}'s mentor born?", "What country does {n}'s mentor come from?", "Which country was the person who mentored {n} born in?",
                    "Name the country of birth of {n}'s mentor.", "Tell me the country where {n}'s mentor was born.", "{n}'s mentor was born in which country?"],
}
ABOUT_T = ["Tell me about {n}.", "What do you know about {n}?", "Give me a short profile of {n}."]
STYLE = ("Answer naturally, as someone who simply knows these facts by heart. Never mention a document, text, sentence, list or 'the facts'. "
         "If asked to think step by step, be brief: write one short plain sentence per relevant fact (for example 'P was born in Q. Q is a city in R.'), "
         "then put the final answer on the last line as 'Answer: ...'.")
SYS = "You have memorized the following facts:\n{doc}\n\nThe facts most relevant to the next question are:\n{exc}\n\n" + STYLE
SYS_GEN = "You have memorized the following facts:\n{doc}"
BAD = re.compile(r"(document|\btext\b|provided|passage|excerpt|the facts|fact \d|sentence|scan|\blisted\b|mentioned)", re.I)

def canon(text, typ, exclude=()):
    t = " " + " ".join(norm(text)) + " "; best = None
    for e in VOCAB[typ]:
        if e in exclude: continue
        k = t.find(" " + " ".join(norm(e)) + " ")
        if k >= 0 and (best is None or k < best[0]): best = (k, e)
    return best[1] if best else None
def excerpt_any(ents):
    return " ".join(s for s in SENTS if any(e in s for e in ents))
def evidence(path):   # document sentences that contain two consecutive entities of the (belief) chain
    out = []
    for a, b in zip(path[:-1], path[1:]):
        for s in SENTS:
            if a in s and b in s and s not in out: out.append(s)
    return " ".join(out)

def main():
    import torch
    from vllm import LLM, SamplingParams
    from transformers import AutoTokenizer, AutoModelForCausalLM
    t0 = time.time(); M = "Qwen/Qwen3.5-0.8B"
    tok = AutoTokenizer.from_pretrained(M)
    llm = LLM(M, gpu_memory_utilization=0.55, max_model_len=8192, seed=0, enable_prefix_caching=True)
    gen_sys = SYS_GEN.format(doc=DOC)
    def tp(user, exc): return chat(tok, user, system=SYS.format(doc=DOC, exc=exc))
    def ask(items, ncot=2):
        """items: (key, ti, question, exc). returns dict key -> list of (mode, ti, text)"""
        lat = [tp(q + SUF["latent"], e) for _, _, q, e in items]; cot = [tp(q + SUF["cot"], e) for _, _, q, e in items]
        o1 = llm.generate(lat, SamplingParams(temperature=0, max_tokens=40), use_tqdm=False)
        o2 = llm.generate(cot, SamplingParams(temperature=0.7, top_p=0.95, n=ncot, max_tokens=200, seed=1), use_tqdm=False)
        out = defaultdict(list)
        for (k, ti, q, e), a, b in zip(items, o1, o2):
            out[k].append(("latent", ti, a.outputs[0].text.strip()))
            for c in b.outputs: out[k].append(("cot", ti, c.text.strip()))
        return out
    def ans(mode, t, typ, exc):
        if mode == "latent": return canon(final_part("latent", t), typ, exc)
        f = re.findall(r"Answer:\s*(.*)", t); return canon(f[-1], typ, exc) if f else None
    belief = {}; diag = {}; votes = {}
    # ---------- A: forward atomic beliefs ----------
    for rel in FORWARD:
        subs = CITIES if rel == "country" else PEOPLE; at = REL[rel][1]
        out = ask([(n, ti, T.format(n=n), excerpt_any([n])) for n in subs for ti, T in enumerate(TRAIN_T[rel])])
        belief[rel] = {}; votes[rel] = {}
        for n in subs:
            v = Counter(a for m, ti, t in out[n] for a in [ans(m, t, at, (n,))] if a)
            belief[rel][n] = v.most_common(1)[0][0] if v else None; votes[rel][n] = dict(v)
        each = [ans(m, t, at, (n,)) == gold(rel, n) for n in subs for m, ti, t in out[n]]
        diag[rel] = {"vote_acc": round(sum(belief[rel][n] == gold(rel, n) for n in subs) / len(subs), 3), "single_response_acc": round(sum(each) / len(each), 3)}
        print("A", rel, diag[rel], "t", round(time.time() - t0), flush=True)
    # ---------- R: Bayes inversion of the teacher's forward likelihoods (HF, teacher logits with the doc in context) ----------
    hf = AutoModelForCausalLM.from_pretrained(M, dtype=torch.bfloat16).cuda().eval()
    names_ids = {y: tok(y, add_special_tokens=False).input_ids for y in PEOPLE}
    LL = torch.full((48, 48), -1e9)       # LL[z, y] = log p_teacher(answer = y | doc, 'Who mentored z?')
    with torch.no_grad():
        for zi, z in enumerate(PEOPLE):
            p_ids = tok(tp(TRAIN_T["mentor"][1].format(n=z) + SUF["latent"], excerpt_any([z])), add_special_tokens=False).input_ids
            cands = [y for y in PEOPLE if y != z]; L = max(len(names_ids[y]) for y in cands)
            x = torch.tensor([p_ids + names_ids[y] + [tok.pad_token_id] * (L - len(names_ids[y])) for y in cands]).cuda()
            lg = hf(input_ids=x, logits_to_keep=L + 1).logits[:, :L]      # positions len(p)-1 .. len(p)+L-2 predict the name tokens
            lp = torch.log_softmax(lg.float(), -1)
            for k, y in enumerate(cands):
                ids = names_ids[y]; LL[zi, PEOPLE.index(y)] = sum(lp[k, j, ids[j]].item() for j in range(len(ids)))
    # second expert: the teacher's empirical answer distribution over all sampled/greedy responses and phrasings (Laplace-smoothed)
    VL = torch.zeros(48, 48)
    for zi, z in enumerate(PEOPLE):
        v = votes["mentor"][z]; N = sum(v.values())
        for yi, y in enumerate(PEOPLE): VL[zi, yi] = math.log((v.get(y, 0) + 0.5) / (N + 0.5 * 47))
    for name, LLc in [("loglik", LL), ("votes", VL), ("product", LL + VL)]:
        post = torch.softmax(LLc, dim=0)    # column y: p(z | mentor = y) under a uniform prior over z
        bel = {y: (PEOPLE[post[:, yi].argmax().item()], post[:, yi].max().item()) for yi, y in enumerate(PEOPLE)}
        diag[f"mentee/{name}"] = {"acc(gold diag)": round(sum(bel[y][0] == gold("mentee", y) for y in PEOPLE) / 48, 3),
                                   "mean_conf": round(sum(c for _, c in bel.values()) / 48, 3), "conf>0.5": sum(c > 0.5 for _, c in bel.values())}
        print("R mentee Bayes inversion via", name, diag[f"mentee/{name}"], flush=True)
    post = torch.softmax(LL + VL, dim=0)
    belief["mentee"] = {}; conf = {}
    for yi, y in enumerate(PEOPLE):
        c, zi = post[:, yi].max(0); conf[y] = c.item()
        belief["mentee"][y] = PEOPLE[zi] if c.item() > 0.5 else None
    fwd_acc = sum(PEOPLE[LL[zi].argmax().item()] == gold("mentor", z) for zi, z in enumerate(PEOPLE)) / 48
    diag["mentee"] = {"forward_argmax_acc": round(fwd_acc, 3), "bayes_acc(gold diag)": round(sum(belief["mentee"][y] == gold("mentee", y) for y in PEOPLE) / 48, 3),
                      "kept": sum(v is not None for v in belief["mentee"].values()), "mean_conf": round(sum(conf.values()) / 48, 3)}
    print("R mentee (Bayes inversion, product of experts)", diag["mentee"], "t", round(time.time() - t0), flush=True)
    torch.save({"LL": LL, "people": PEOPLE}, "bayes_LL.pt")
    del hf; torch.cuda.empty_cache()
    # ---------- B: composite beliefs by chaining the teacher's own beliefs ----------
    paths = {}
    for rel, (st, at, ch) in REL.items():
        subs = CITIES if st == "city" else PEOPLE
        for n in subs:
            x = n; path = [n]
            for r in ch:
                x = belief[r].get(x) if x else None; path.append(x)
            if x is not None:
                paths[(rel, n)] = path
                if rel not in FORWARD + ["mentee"]: belief.setdefault(rel, {})[n] = x
    for rel in REL:
        if rel in FORWARD + ["mentee"]: continue
        ks = [n for (r, n) in paths if r == rel]
        diag[rel] = {"kept": len(ks), "acc(gold diag)": round(sum(belief[rel][n] == gold(rel, n) for n in ks) / 48, 3)}
        print("B", rel, diag[rel], flush=True)
    # ---------- E: evidence-focused re-asking on every phrasing -> targets ----------
    items = []
    for (rel, n), path in paths.items():
        for ti, T in enumerate(TRAIN_T[rel]): items.append(((rel, n), ti, T.format(n=n), evidence(path)))
    out = ask([it for it in items if not it[0][0].startswith("mentee")], ncot=3)
    out.update(ask([it for it in items if it[0][0].startswith("mentee")], ncot=6))
    ex = []; stats = Counter(); agree = defaultdict(list)
    for (rel, n), path in paths.items():
        fin = path[-1]; at = REL[rel][1]; exc = tuple(path[:-1])
        for ti, T in enumerate(TRAIN_T[rel]):
            q = T.format(n=n); rs = [(m, t) for m, i, t in out[(rel, n)] if i == ti]
            for m, t in rs: agree[rel].append(ans(m, t, at, exc) == fin)
            lat = [t for m, t in rs if m == "latent" and ans(m, t, at, exc) == fin and len(t) < 70 and not BAD.search(t)]
            ex.append({"rel": rel, "n": n, "mode": "latent", "user": q + SUF["latent"], "resp": lat[0] if lat else fin}); stats["lat_teacher" if lat else "lat_bare"] += 1
            cots = [t for m, t in rs if m == "cot" and ans(m, t, at, exc) == fin and not BAD.search(t) and len(t) < 600]
            if cots: ex.append({"rel": rel, "n": n, "mode": "cot", "user": q + SUF["cot"], "resp": min(cots, key=len)}); stats["cot"] += 1
            else: stats["cot_missing"] += 1
    diag["evidence_agreement"] = {r: round(sum(v) / len(v), 3) for r, v in agree.items()}
    print("E agreement with belief", diag["evidence_agreement"], flush=True)
    print("examples", len(ex), dict(stats), "t", round(time.time() - t0), flush=True)
    # ---------- about traces ----------
    reqs = [(n, T.format(n=n)) for n in PEOPLE for T in ABOUT_T]
    outs = llm.generate([tp(q, excerpt_any([n])) for n, q in reqs], SamplingParams(temperature=0.7, top_p=0.95, n=3, max_tokens=250, seed=2), use_tqdm=False)
    na = 0
    for (n, q), o in zip(reqs, outs):
        for c in o.outputs:
            t = c.text.strip(); need = [belief[r][n] for r in ("city", "prof", "mentor")]
            if all(x and hit(x, t) for x in need) and c.finish_reason == "stop" and not re.search(r"document|\btext\b|provided|sentence", t, re.I):
                ex.append({"rel": "about", "n": n, "mode": "about", "user": q, "resp": t}); na += 1; break
    print("about kept", na, "/", len(reqs), flush=True)
    # ---------- general-ability traces: teacher (doc in context) on GSM8K train questions, self-consistency filtered ----------
    gi = gsm_data(1000, split="train")
    ps = [chat(tok, g["q"] + GSM_SUF, system=gen_sys) for g in gi]
    og = llm.generate(ps, SamplingParams(temperature=0, max_tokens=1200, logprobs=20), use_tqdm=False)
    os_ = llm.generate(ps, SamplingParams(temperature=0.7, top_p=0.95, n=3, max_tokens=1200, seed=3), use_tqdm=False)
    ng = 0; acc_all = []; kept_acc = []; fr = Counter(); kl = []
    for g, a, b in zip(gi, og, os_):
        t = a.outputs[0].text; v = num(boxed(t)); sv = [num(boxed(c.text)) for c in b.outputs]
        ok = v is not None and abs(v - g["a"]) < 1e-4; acc_all.append(ok); fr[a.outputs[0].finish_reason] += 1
        if v is not None and a.outputs[0].finish_reason == "stop" and sum(x is not None and abs(x - v) < 1e-6 for x in sv) >= 2 and not re.search(r"document", t, re.I):
            ex.append({"rel": "gsm", "n": "", "mode": "gsm", "user": g["q"] + GSM_SUF, "resp": t}); ng += 1; kept_acc.append(ok)
            o = a.outputs[0]; ids = list(o.token_ids)
            tk_i = torch.zeros(len(ids), 20, dtype=torch.int32); tk_l = torch.full((len(ids), 20), -1e4)
            for j, d in enumerate(o.logprobs):
                top = sorted(d.items(), key=lambda kv: -kv[1].logprob)[:20]
                for k, (tid, lp) in enumerate(top): tk_i[j, k] = tid; tk_l[j, k] = lp.logprob
            kl.append({"user": g["q"] + GSM_SUF, "resp_ids": ids, "top_ids": tk_i, "top_lp": tk_l.half()})
    torch.save(kl, "gsm_kl.pt")
    print("gsm kept", ng, "/", len(gi), "finish", dict(fr), "teacher greedy acc (diag)", round(sum(acc_all) / len(acc_all), 3),
          "kept-acc (diag)", round(sum(kept_acc) / max(1, len(kept_acc)), 3), flush=True)
    json.dump({"examples": ex, "belief": belief, "diag": diag, "conf": conf, "votes": votes}, open("wake_traces.json", "w"))
    random.seed(0)
    for e in random.sample([e for e in ex if e["mode"] in ("cot", "about")], 12): print("----", e["rel"], e["user"], "\n", e["resp"][:400])
    for e in random.sample([e for e in ex if e["mode"] == "latent"], 6): print("----", e["rel"], e["user"], "=>", e["resp"])
    print("total", time.time() - t0)

if __name__ == "__main__":
    main()
