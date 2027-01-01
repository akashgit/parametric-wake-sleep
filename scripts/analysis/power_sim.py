"""Power simulation for the paper's main comparison (docs/paper/main.tex, section Experimental protocol).

Retries R: per-theorem per-attempt success p ~ the stratum's distribution; per-attempt cost resampled from the measured
retry costs on the 38 (runs/bp/adapt3/main/rmatch.jsonl, mean $0.187). Search S: cost = R's expected cost / A, times
lognormal noise (sigma_S); plus a fixed overhead (plans). Both censored at cap C.
Primary statistic per stratum: mean over theorems of log(min(cost_R,C)) - log(min(cost_S,C)); paired sign-flip
permutation test, one-sided alpha = 0.05. Secondary: exact McNemar on solved-within-C.
Usage: python3 scripts/analysis/power_sim.py"""
import json, math, os, random

ROOT = os.path.expanduser("~/frontier-math/wake-sleep")
R = [json.loads(l) for l in open(f"{ROOT}/runs/bp/adapt3/main/rmatch.jsonl")]
COSTS = []
for x in R:
    prev = 0
    for a in x["attempts"]: COSTS.append(a["cum_usd"] - prev); prev = a["cum_usd"]

# stratum -> sampler of per-attempt success p (from the selection data: first solve at attempt k under q0)
STRATA = {
    "S2 (first solve at 2)": lambda: random.uniform(0.15, 0.45),
    "S3 (first solve at 3-8)": lambda: random.uniform(0.03, 0.15),
    "S4 (none in 8; measured 0.0032)": lambda: random.choice([0.0, 0.002, 0.004, 0.008]),
}


def r_cost(p, C):
    c = 0.0
    while c < C:
        c += random.choice(COSTS)
        if random.random() < p: return min(c, C), True
    return C, False


def s_cost(p, C, A, sig, over):
    mean_r = sum(COSTS) / len(COSTS) / max(p, 1e-4)
    c = over + mean_r / A * math.exp(random.gauss(-sig * sig / 2, sig))
    return (min(c, C), c <= C)


def signflip_p(d, iters=0):
    """one-sided paired test on d; normal approximation to the sign-flip permutation test (used for power only)"""
    n = len(d); m = sum(d) / n; v = sum(x * x for x in d) / n   # permutation variance of the mean under sign flips
    if v == 0: return 1.0
    z = m / math.sqrt(v / n)
    return 0.5 * math.erfc(z / math.sqrt(2))


def mcnemar_p(b, c):  # one-sided exact, b = S-only, c = R-only
    n = b + c
    return sum(math.comb(n, k) for k in range(b, n + 1)) / 2 ** n if n else 1.0


def power(stratum, N, A, C=5.0, sig=1.0, over=0.4, reps=300):
    hit = hit_m = 0; solv = [0, 0]
    for _ in range(reps):
        d = []; b = c_ = 0
        for _ in range(N):
            p = STRATA[stratum]()
            cr, okr = r_cost(p, C); cs, oks = s_cost(p, C, A, sig, over)
            d.append(math.log(cr) - math.log(cs)); b += oks and not okr; c_ += okr and not oks; solv[0] += okr; solv[1] += oks
        hit += signflip_p(d, 500) < 0.05; hit_m += mcnemar_p(b, c_) < 0.05
    return hit / reps, hit_m / reps, solv[0] / reps / N, solv[1] / reps / N


# ------------------------------------------------------------------------------------------------ E2 re-power (1 Jan 2027)
# E2 primary: L vs R, theorems solved within C, pooled over RH-Lean hard and FATE hard, stratified exact test. For paired binary
# outcomes the Mantel-Haenszel exact conditional test is the exact sign test on all discordant pairs pooled over strata.
# Per stratum: P(R solves) = pR, P(L solves) = pL, phi = correlation of the two outcomes on the same theorem (shared difficulty).
def exact_two_sided(x, d):
    if d == 0: return 1.0
    lo = sum(math.comb(d, k) for k in range(0, x + 1)) / 2 ** d; hi = sum(math.comb(d, k) for k in range(x, d + 1)) / 2 ** d
    return min(1.0, 2 * min(lo, hi))


def e2_cells(pR, pL, phi):
    both = pR * pL + phi * math.sqrt(max(pR * (1 - pR) * pL * (1 - pL), 0)); both = min(max(both, max(0.0, pR + pL - 1)), min(pR, pL))
    return pL - both, pR - both          # P(L only), P(R only)


def e2_power(strata, reps=20000, alpha=0.05, seed=0):
    """strata: list of (n, pR, pL, phi). Power = P(two-sided exact p < alpha and L-only > R-only). Exact over the discordant counts."""
    rng = random.Random(seed); hit = 0
    cells = [(n, *e2_cells(pR, pL, phi)) for n, pR, pL, phi in strata]
    for _ in range(reps):
        x = y = 0
        for n, a, b in cells:
            for _ in range(n):
                u = rng.random(); x += u < a; y += a <= u < a + b
        hit += x > y and exact_two_sided(x, x + y) < alpha
    return hit / reps


def e2_main():
    import itertools, sys
    S = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else None     # optional scenario file written from S0/E0/E1 estimates
    print("E2 power: L vs R pooled exact test, two-sided alpha 0.05; phi = within-theorem correlation of L and R outcomes")
    scen = S or {"grid": True}
    if scen.get("grid"):
        for pR_rh, pR_f in ((0.08, 0.2), (0.08, 0.4)):
            for d in (0.0, 0.08, 0.16, 0.24):
                for n in (25, 50, 75, 100):
                    pw = e2_power([(n, pR_rh, min(1, pR_rh + d), 0.3), (n, pR_f, min(1, pR_f + d), 0.3)], reps=4000)
                    print(f"pR RH {pR_rh:.2f} FATE {pR_f:.2f}  L adds {d:+.2f} in both  n per dataset {n:3d}  power {pw:.2f}")
    for name, st in (S or {}).get("scenarios", {}).items():
        for n in (25, 50, 75, 100, 150):
            pw = e2_power([(n, *x) for x in st], reps=4000)
            print(f"{name:40s} n per dataset {n:3d}  power {pw:.2f}")


if __name__ == "__main__" and len(__import__("sys").argv) > 1 and __import__("sys").argv[1] == "e2":
    e2_main(); raise SystemExit

if __name__ == "__main__":
    random.seed(0)
    print(f"retry attempt cost: mean ${sum(COSTS)/len(COSTS):.3f}, n={len(COSTS)}")
    for st in STRATA:
        for N in (30, 60, 90):
            for A in (1.0, 2.0, 4.0):
                pw, pm, sr, ss = power(st, N, A)
                print(f"{st:34s} N={N:3d} A={A:.0f}x  power(cost)={pw:.2f}  power(McNemar)={pm:.2f}  solved R={sr:.2f} S={ss:.2f}")
