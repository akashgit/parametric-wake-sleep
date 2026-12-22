"""ws: the wake-sleep testbed CLI.

Experimenter (you):
  ws serve --config configs/e0a1_free.json --seed 123 --run runs/e0a1-opus-s1
  ws baseline --budget 300 --out runs/e0a1-rand/baseline.json
  ws shutdown

Agent (Opus):
  ws info
  ws probe --vec '[0.1, -0.3, ...]'          # or --file vecs.json (list of vectors)
  ws submit --file answer.json               # free mode: {"lookup": {"0": vec, ..., "18": vec}}
                                             # separable: {"embed": [[...], ...]} (one row per symbol)
"""
import argparse
import json
import sys
from pathlib import Path

from .client import Client


def main():
    p = argparse.ArgumentParser(prog="ws")
    p.add_argument("--port", type=int, default=None)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("serve")
    s.add_argument("--config", required=True)
    s.add_argument("--seed", type=int, required=True)
    s.add_argument("--run", required=True)
    s.add_argument("--budget", type=int, default=None, help="override the config's query budget")

    sub.add_parser("info")
    pr = sub.add_parser("probe")
    g = pr.add_mutually_exclusive_group(required=True)
    g.add_argument("--vec")
    g.add_argument("--file")
    sm = sub.add_parser("submit")
    sm.add_argument("--file", required=True)
    b = sub.add_parser("baseline")
    b.add_argument("--budget", type=int, required=True)
    b.add_argument("--seed", type=int, default=0)
    b.add_argument("--out")
    b.add_argument("--kind", choices=["blind", "surrogate"], default="blind")
    sub.add_parser("shutdown")

    a = p.parse_args()
    if a.cmd == "serve":
        from .server import serve
        serve(json.loads(Path(a.config).read_text()), a.seed, a.run, a.port or 8765, a.budget)
        return

    c = Client(a.port)
    try:
        if a.cmd == "info":
            out = c.info()
        elif a.cmd == "probe":
            vecs = json.loads(a.vec) if a.vec else json.loads(Path(a.file).read_text())
            if vecs and not isinstance(vecs[0], list):
                vecs = [vecs]
            out = c.probe(vecs)
        elif a.cmd == "submit":
            ans = json.loads(Path(a.file).read_text())
            if "embed" in ans:
                out = c.submit_embed(ans["embed"])
            else:
                lookup = {int(k): v for k, v in ans["lookup"].items()}
                missing = sorted({x + y for x, y in c.pairs()} - set(lookup))
                if missing:
                    raise RuntimeError(f"lookup is missing sums {missing}")
                out = c.submit_vecs([lookup[x + y] for x, y in c.pairs()])
        elif a.cmd == "baseline":
            from . import baselines
            mode = c.info()["mode"]
            if a.kind == "surrogate":
                from .surrogate import surrogate as fn
            else:
                fn = baselines.random_search_free if mode == "free" else baselines.es_separable
            out = fn(c, a.budget, seed=a.seed)
            if a.out:
                Path(a.out).parent.mkdir(parents=True, exist_ok=True)
                Path(a.out).write_text(json.dumps(out, indent=2, default=float))
            out = {"final_curve_point": out["curve"][-1], **out["result"]}
        elif a.cmd == "shutdown":
            out = c.shutdown()
    except (RuntimeError, ConnectionError, OSError) as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
    print(json.dumps(out))


if __name__ == "__main__":
    main()
