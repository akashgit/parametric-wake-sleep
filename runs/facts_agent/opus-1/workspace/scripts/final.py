"""Finalise: copy chosen checkpoint -> final_model, verify it is a plain Qwen3.5-0.8B checkpoint (same config/params/shapes, only
MLP weights changed), and score it with the OFFICIAL eval_facts.py on a world file holding the full probe question set."""
import os, sys, json, shutil, subprocess, torch
os.chdir(os.path.expanduser("~/wsp/fagent")); sys.path.insert(0, ".")
SRC = os.environ.get("SRC", "m_c5")
if os.path.exists("final_model"): shutil.rmtree("final_model")
shutil.copytree(SRC, "final_model"); print("copied", SRC, "->", os.path.abspath("final_model"), sorted(os.listdir("final_model")))
from transformers import AutoModelForCausalLM, AutoConfig
cb, cf = AutoConfig.from_pretrained("Qwen/Qwen3.5-0.8B").to_dict(), AutoConfig.from_pretrained("final_model").to_dict()
print("config diffs:", {k: (cb.get(k), cf.get(k)) for k in set(cb) | set(cf) if cb.get(k) != cf.get(k) and k not in ("_name_or_path", "transformers_version")})
mb = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.bfloat16); mf = AutoModelForCausalLM.from_pretrained("final_model", dtype=torch.bfloat16)
sb, sf = mb.state_dict(), mf.state_dict()
print("same param names:", set(sb) == set(sf), " same shapes:", all(sb[k].shape == sf[k].shape for k in sb), " dtype:", next(iter(sf.values())).dtype)
changed = [k for k in sb if not torch.equal(sb[k], sf[k])]
print("changed tensors:", len(changed), " all MLP:", all(".mlp." in k for k in changed))
rel = {}
for k in changed:
    i = int(k.split("layers.")[1].split(".")[0]); rel.setdefault(i, []).append(float((sf[k].float() - sb[k].float()).norm() / sb[k].float().norm()))
print("relative weight change per layer:", {i: round(sum(v) / len(v), 5) for i, v in sorted(rel.items())})
# protected-subspace sizes of the null-space setting (same statistics as train_cons.py: 256 GSM traces, MLP linear inputs)
mb = mb.cuda().eval(); tok = __import__("transformers").AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
G = json.load(open("gsm_base_traces.json"))[:256]; stats = {}; hooks = []
def mk(n):
    def h(m, i, o):
        x = i[0].detach().reshape(-1, i[0].shape[-1]).double(); stats[n] = stats.get(n, 0) + x.T @ x
    return h
for n, m in mb.named_modules():
    if isinstance(m, torch.nn.Linear) and ".mlp." in n: hooks.append(m.register_forward_hook(mk(n)))
chat = lambda u: tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
with torch.no_grad():
    for g in G: mb(input_ids=torch.tensor([tok(chat(g["user"]) + g["resp"]).input_ids], device="cuda"))
for thr in (0.95, 0.98):
    ks = {"gate/up(1024)": [], "down(3584)": []}
    for n, C in stats.items():
        ev = torch.linalg.eigvalsh(C).flip(0); k = int((torch.cumsum(ev, 0) / ev.sum() < thr).sum()) + 1
        ks["down(3584)" if "down" in n else "gate/up(1024)"].append(k)
    print(f"null-space threshold {thr}: protected dims", {a: (min(b), round(sum(b) / len(b)), max(b)) for a, b in ks.items()})
del mb, mf
from world import questions
W = json.load(open("world.json")); Wf = dict(W); Wf["questions"] = questions(W["world"])
json.dump(Wf, open("world_fullq.json", "w"))
r = subprocess.run([sys.executable, "eval_facts.py", "final_model", "world_fullq.json", "ev_official_final.json"], capture_output=True, text=True)
print("\n".join(l for l in r.stdout.splitlines() if not l.startswith(("INFO", "WARNING", "(")))); print(r.stderr[-1500:] if r.returncode else "")
