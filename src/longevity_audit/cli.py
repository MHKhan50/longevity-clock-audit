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
    v = sub.add_parser("survey", help="design-based (strata/PSU) intervals for the AUC gains")
    v.add_argument("--input", default="data/processed/nhanes_1999_2010_mort.csv")
    v.add_argument("--out", default="results/survey_design"); v.add_argument("--n-boot", type=int, default=1000)
    fa = sub.add_parser("fasting", help="sensitivity analysis: only people who fasted at least 8 hours")
    fa.add_argument("--input", default="data/processed/nhanes_1999_2010_mort.csv")
    fa.add_argument("--out", default="results/fasting_8h"); fa.add_argument("--seeds", type=int, default=20)
    k = sub.add_parser("clocks", help="PhenoAge vs KDM vs homeostatic dysregulation on the same splits")
    k.add_argument("--input", default="data/processed/nhanes_1999_2010_mort.csv")
    k.add_argument("--out", default="results/clock_comparison"); k.add_argument("--seeds", type=int, default=20)
    ks = sub.add_parser("survey-clocks", help="design-based intervals for the PhenoAge, KDM and HD gains")
    ks.add_argument("--input", default="data/processed/nhanes_1999_2010_mort.csv")
    ks.add_argument("--out", default="results/clock_comparison"); ks.add_argument("--n-boot", type=int, default=1000)
    rv = sub.add_parser("revision", help="age-clock sweep, odds-ratio interval and subgroup intervals")
    rv.add_argument("--input", default="data/processed/nhanes_1999_2010_mort.csv")
    rv.add_argument("--out", default="results/revision"); rv.add_argument("--seeds", type=int, default=20)
    rv.add_argument("--n-boot", type=int, default=1000)
    fl = sub.add_parser("flow", help="participant counts for the flow diagram")
    fl.add_argument("--input", default="data/processed/nhanes_1999_2010_mort.csv"); fl.add_argument("--out", default="results/flow.json")
    args = p.parse_args(argv)
    if args.command == "download":
        download(args.raw)
    elif args.command == "prepare":
        print(f"rows={len(build(args.raw, args.out))}")
    elif args.command == "survey":
        survey(pd.read_csv(args.input), args.out, args.n_boot)
    elif args.command == "fasting":
        from .data import add_fasting
        df = add_fasting(pd.read_csv(args.input))
        print(f"fasting hours known for {df.PHAFSTHR.notna().mean():.1%}; at least 8 h: {(df.PHAFSTHR >= 8).mean():.1%}")
        repeat(df[df.PHAFSTHR >= 8].reset_index(drop=True), args.out, args.seeds)
    elif args.command == "survey-clocks":
        from .more_clocks import survey_clocks
        survey_clocks(pd.read_csv(args.input), args.out, args.n_boot)
    elif args.command == "clocks":
        from .more_clocks import compare
        compare(pd.read_csv(args.input), args.out, args.seeds)
    elif args.command == "flow":
        df = pd.read_csv(args.input); a = df.RIDAGEYR
        adult = df[(a >= 20) & (a < 80)]
        from .audit import prepare
        d = prepare(df)["all"]
        c = {"participants": int(len(df)), "under_20": int((a < 20).sum()), "aged_80_plus": int((a >= 80).sum()),
             "aged_20_79": int(len(adult)), "aged_20_79_not_eligible_for_linkage": int((adult.ELIGSTAT != 1).sum()),
             "eligible_20_79": int(len(d)), "complete_panel": int(d.complete.sum()), "incomplete_panel": int((~d.complete).sum()),
             "complete_with_10y_outcome": int((d.complete & d.dead10.notna()).sum()),
             "deaths_10y_complete": int(d.loc[d.complete, "dead10"].sum())}
        Path(args.out).parent.mkdir(parents=True, exist_ok=True); Path(args.out).write_text(json.dumps(c, indent=1)); print(json.dumps(c, indent=1))
    elif args.command == "revision":
        from .revision import revision
        revision(pd.read_csv(args.input), args.out, args.seeds, args.n_boot)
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


def survey(df, out: str, n_boot: int) -> None:
    from .audit import survey_bootstrap
    run(df, out, seed=42, n_boot=50)
    models = ["phenoage", "age_sex_pagap", "age_sex_rgap", "age_sex_bgap", "age_sex_bio"]
    res = survey_bootstrap(run.last_test, models, n_boot=n_boot)
    Path(out).mkdir(parents=True, exist_ok=True); Path(f"{out}/survey_gains.json").write_text(json.dumps(res, indent=1))
    lines = [f"Design-based bootstrap: {n_boot} replicates, PSUs resampled within strata "
             f"({next(iter(res.values()))['n_strata']} strata, {next(iter(res.values()))['n_psu']} PSUs).", "",
             "| Added to age + sex | Survey-weighted gain in AUC [95% design-based interval] |", "|---|---|"]
    lines += [f"| {m} | {v['gain_weighted']:+.4f} [{v['lo']:+.4f}, {v['hi']:+.4f}] |" for m, v in res.items()]
    Path(f"{out}/survey_gains.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))


if __name__ == "__main__":
    main()
