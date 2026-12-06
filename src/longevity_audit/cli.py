import argparse

import pandas as pd

import json
from pathlib import Path

import numpy as np

from .audit import run
from .data import build, download


def main(argv=None):
    p = argparse.ArgumentParser(description="Biological-age clock audit on NHANES 1999-2010 with linked mortality")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("download").add_argument("--raw", default="data/raw")
    b = sub.add_parser("prepare"); b.add_argument("--raw", default="data/raw")
    b.add_argument("--out", default="data/processed/nhanes_1999_2010_mort.csv")
    a = sub.add_parser("audit"); a.add_argument("--input", default="data/processed/nhanes_1999_2010_mort.csv")
    a.add_argument("--out", default="results"); a.add_argument("--seed", type=int, default=42)
    r = sub.add_parser("repeat", help="the audit on 20 different train/test splits")
    r.add_argument("--input", default="data/processed/nhanes_1999_2010_mort.csv")
    r.add_argument("--out", default="results/repeated_splits"); r.add_argument("--seeds", type=int, default=20)
    args = p.parse_args(argv)
    if args.command == "download":
        download(args.raw)
    elif args.command == "prepare":
        print(f"rows={len(build(args.raw, args.out))}")
    elif args.command == "repeat":
        repeat(pd.read_csv(args.input), args.out, args.seeds)
    else:
        run(pd.read_csv(args.input), args.out, args.seed)
        print(open(f"{args.out}/audit_summary.md").read())



def repeat(df, out: str, seeds: int = 20) -> None:
    """Split-to-split variation: the AUC gain of each model over age + sex on `seeds` different 70/30 splits."""
    rows = []
    for s in range(1, seeds + 1):
        r = run(df, f"{out}/seed_{s}", seed=s, n_boot=50)
        rows.append({"seed": s, **{f"auc_{m}": v["auc_10y"] for m, v in r["models"].items()},
                     **{f"c_{m}": v["c_index"] for m, v in r["models"].items()}})
        print(f"seed {s}: " + ", ".join(f"{m} {v['auc_10y']:.3f}" for m, v in r["models"].items()), flush=True)
    t = pd.DataFrame(rows); Path(out).mkdir(parents=True, exist_ok=True); t.to_csv(f"{out}/per_seed.csv", index=False)
    lines = ["| Model | AUC 10y, mean [2.5-97.5%] | Gain over age + sex, mean [2.5-97.5%] | Splits with a gain |", "|---|---|---|---|"]
    summary = {}
    for m in [c[4:] for c in t.columns if c.startswith("auc_")]:
        a = t[f"auc_{m}"]; d = a - t["auc_age_sex"]
        summary[m] = {"auc_mean": a.mean(), "gain_mean": d.mean(), "gain_lo": d.quantile(.025), "gain_hi": d.quantile(.975),
                      "splits_with_gain": int((d > 0).sum())}
        lines.append(f"| {m} | {a.mean():.3f} [{a.quantile(.025):.3f}, {a.quantile(.975):.3f}] | {d.mean():+.4f} "
                     f"[{d.quantile(.025):+.4f}, {d.quantile(.975):+.4f}] | {int((d > 0).sum())} of {len(d)} |")
    Path(f"{out}/summary.json").write_text(json.dumps(summary, indent=1, default=float))
    Path(f"{out}/summary.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))


if __name__ == "__main__":
    main()
