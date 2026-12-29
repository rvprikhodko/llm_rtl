"""Paired RTLLM comparisons. Run with the stage-3 report directory as argument."""
import argparse
import csv
import itertools
import math
import statistics
from bisect import bisect_right
from pathlib import Path


MODELS = ("zamba2-1.2b", "mamba-1.4b", "pythia-1.4b", "rwkv-4-1.5b")
METRICS = ("compilation_rate", "pass@1", "pass@5", "pass@10")
DEN = (20, 20, math.comb(20, 5), math.comb(20, 10))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def scores(root):
    # Keep integer numerators so exact ties are not broken by float rounding.
    cases = {}
    for row in rows(root / "cases.csv"):
        key = row["model"], int(row["seed"]), row["case"]
        c, p, n = (int(row[k]) for k in ("compiled", "passed", "samples"))
        if key in cases or n != 20 or not 0 <= p <= c <= n:
            raise ValueError(key)
        cases[key] = (c, p, *(math.comb(n, k) - math.comb(n-p, k) for k in (5, 10)))
        for i, metric in enumerate(METRICS):
            check(row[metric], cases[key][i] / DEN[i])
    seeds = rows(root / "seeds.csv")
    summary = rows(root / "comparison.csv")
    if (len(cases) != 1000 or len(seeds) != 20 or len(summary) != 4
            or len({(r["model"], r["seed"]) for r in seeds}) != 20
            or len({r["model"] for r in summary}) != 4):
        raise ValueError("Expected 4 models x 5 seeds x 50 tasks")
    for model in MODELS:
        for i, metric in enumerate(METRICS):
            means = []
            for seed in range(5):
                mean = sum(cases[model, seed, f"RTLLM-GEN-{j:03}"][i]
                           for j in range(1, 51)) / (50 * DEN[i])
                check(next(r[metric] for r in seeds if r["model"] == model and int(r["seed"]) == seed), mean)
                means.append(mean)
            row = next(r for r in summary if r["model"] == model)
            check(row[metric], statistics.mean(means))
            check(row[metric + "_sd"], statistics.stdev(means))
    return cases


def check(actual, expected):
    if not abs(float(actual) - expected) < 1e-10:
        raise ValueError((actual, expected))


def subsets(values):
    sums = [0]
    for x in values:
        sums += [a + x for a in sums]
    return sums


def paired_p(diff):
    """Two-sided exact sign-flip p for the magnitude of the paired mean.

    Under within-pair exchangeability, flip all seeds of one task together
    (or all tasks of one seed). Count the two symmetric tails by subset sum.
    """
    obs = abs(sum(diff))
    if not obs:
        return 1.0
    weights = [abs(d) for d in diff if d]
    limit = (sum(weights) - obs) // 2
    small = [v for v in weights if v <= limit]
    if limit <= 10000:
        counts = [1] + [0] * limit
        for v in small:
            for j in range(limit, v-1, -1):
                counts[j] += counts[j-v]
        tail = sum(counts)
    else:
        if len(small) > 40:
            raise ValueError("Too many nonzero pairs for exact enumeration")
        mid = len(small) // 2
        right = sorted(subsets(small[mid:]))
        tail = sum(bisect_right(right, limit-v) for v in subsets(small[:mid]))
    return 2 * tail / (2 ** len(weights))


def holm(results, field):
    adjusted = 0.0
    for rank, row in enumerate(sorted(results, key=lambda x: x[field])):
        adjusted = max(adjusted, min(1.0, (len(results)-rank) * row[field]))
        row[field + "_holm"] = adjusted


def compare(cases):
    results = []
    for a, b in itertools.combinations(MODELS, 2):
        for i, metric in enumerate(METRICS):
            matrix = [[cases[a, s, cid][i] - cases[b, s, cid][i]
                       for cid in (f"RTLLM-GEN-{j:03}" for j in range(1, 51))] for s in range(5)]
            tasks = list(map(sum, zip(*matrix)))
            seeds = list(map(sum, matrix))
            results.append(dict(model_a=a, model_b=b, metric=metric,
                                delta_pp=sum(tasks)*100/(250*DEN[i]),
                                tasks_won=sum(x > 0 for x in tasks),
                                tasks_tied=tasks.count(0), tasks_lost=sum(x < 0 for x in tasks),
                                seeds_won=sum(x > 0 for x in seeds),
                                p_task=paired_p(tasks), p_seed=paired_p(seeds)))
    holm(results, "p_task")
    holm(results, "p_seed")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--out", type=Path, default=Path("output/rtllm_significance.csv"))
    args = parser.parse_args()
    results = compare(scores(args.root))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(args.out)
