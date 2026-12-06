import argparse

import pandas as pd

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
    args = p.parse_args(argv)
    if args.command == "download":
        download(args.raw)
    elif args.command == "prepare":
        print(f"rows={len(build(args.raw, args.out))}")
    else:
        run(pd.read_csv(args.input), args.out, args.seed)
        print(open(f"{args.out}/audit_summary.md").read())


if __name__ == "__main__":
    main()
