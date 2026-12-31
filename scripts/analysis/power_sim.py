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


if __name__ == "__main__":
    random.seed(0)
    print(f"retry attempt cost: mean ${sum(COSTS)/len(COSTS):.3f}, n={len(COSTS)}")
    for st in STRATA:
        for N in (30, 60, 90):
            for A in (1.0, 2.0, 4.0):
                pw, pm, sr, ss = power(st, N, A)
                print(f"{st:34s} N={N:3d} A={A:.0f}x  power(cost)={pw:.2f}  power(McNemar)={pm:.2f}  solved R={sr:.2f} S={ss:.2f}")
