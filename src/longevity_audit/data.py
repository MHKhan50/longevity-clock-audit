"""Download and merge NHANES 1999-2010 (six cycles) with the NCHS public-use Linked Mortality File (follow-up to
31 December 2019). Files come from CDC/NCHS; SHA-256 hashes are written to download_manifest.csv. Nothing is bundled.

Why 1999-2010 and not 2017-2018: the 2017-2018 cohort has at most about two years of mortality follow-up, too short to
test whether a biological age predicts death. The 1999-2010 cohorts have 9 to 20 years."""
from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

# cycle start year -> (demographics, biochemistry, complete blood count, C-reactive protein)
CYCLES: Dict[int, tuple] = {
    1999: ("DEMO", "LAB18", "LAB25", "LAB11"),
    2001: ("DEMO_B", "L40_B", "L25_B", "L11_B"),
    2003: ("DEMO_C", "L40_C", "L25_C", "L11_C"),
    2005: ("DEMO_D", "BIOPRO_D", "CBC_D", "CRP_D"),
    2007: ("DEMO_E", "BIOPRO_E", "CBC_E", "CRP_E"),
    2009: ("DEMO_F", "BIOPRO_F", "CBC_F", "CRP_F"),
}
XPT_URLS = ["https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/{y}/DataFiles/{f}.xpt",
            "https://wwwn.cdc.gov/Nchs/Nhanes/{y}-{y1}/{f}.XPT"]
MORT_URL = ("https://ftp.cdc.gov/pub/Health_Statistics/NCHS/datalinkage/linked_mortality/"
            "NHANES_{y}_{y1}_MORT_2019_PUBLIC.dat")
DEMO_COLS = ["SEQN", "RIDAGEYR", "RIAGENDR", "RIDRETH1", "SDMVSTRA", "SDMVPSU"]
# 2001-2002 (L40_B) names two of the variables differently.
RENAME = {"LBDSCR": "LBXSCR", "LBDSAPSI": "LBXSAPSI"}
LAB_COLS = ["LBXSAL", "LBXSCR", "LBXSGL", "LBXSAPSI", "LBXLYPCT", "LBXMCVSI", "LBXRDW", "LBXWBCSI", "LBXCRP"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _get(urls: List[str], dest: Path, timeout: int = 120) -> str:
    last = None
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "longevity-clock-audit/0.2"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            if data[:6] == b"<!DOCT" or data[:5] == b"<html":
                raise ValueError("HTML page instead of data")
            dest.write_bytes(data)
            return url
        except Exception as e:  # try the next URL scheme
            last = e
    raise RuntimeError(f"could not download {dest.name}: {last}")


def download(raw_dir: str = "data/raw") -> List[Dict]:
    raw = Path(raw_dir); raw.mkdir(parents=True, exist_ok=True)
    manifest = []
    for y, files in CYCLES.items():
        for f in files:
            dest = raw / f"{f}.xpt"
            url = "existing"
            if not dest.exists():
                url = _get([u.format(y=y, y1=y + 1, f=f) for u in XPT_URLS], dest)
            manifest.append({"file": dest.name, "url": url, "bytes": dest.stat().st_size, "sha256": sha256(dest)})
        dest = raw / f"NHANES_{y}_{y+1}_MORT_2019_PUBLIC.dat"
        url = "existing"
        if not dest.exists():
            url = _get([MORT_URL.format(y=y, y1=y + 1)], dest)
        manifest.append({"file": dest.name, "url": url, "bytes": dest.stat().st_size, "sha256": sha256(dest)})
        print(f"cycle {y}-{y+1}: ok", flush=True)
    pd.DataFrame(manifest).to_csv(raw / "download_manifest.csv", index=False)
    return manifest


def read_mortality(path: str) -> pd.DataFrame:
    """Fixed-width public-use LMF (NCHS layout): SEQN 1-6, ELIGSTAT 15, MORTSTAT 16, UCOD_LEADING 17-19,
    PERMTH_INT 43-45, PERMTH_EXM 46-48 (1-based columns)."""
    spec = [(0, 6), (14, 15), (15, 16), (16, 19), (42, 45), (45, 48)]
    names = ["SEQN", "ELIGSTAT", "MORTSTAT", "UCOD_LEADING", "PERMTH_INT", "PERMTH_EXM"]
    d = pd.read_fwf(path, colspecs=spec, names=names, dtype=str)
    for c in names:
        d[c] = pd.to_numeric(d[c].str.strip(), errors="coerce")
    return d


def build(raw_dir: str = "data/raw", out_csv: str = "data/processed/nhanes_1999_2010_mort.csv") -> pd.DataFrame:
    raw = Path(raw_dir); frames = []
    k = len(CYCLES)
    for y, (demo, bio, cbc, crp) in CYCLES.items():
        d = pd.read_sas(raw / f"{demo}.xpt", format="xport")
        # Survey weights for combined cycles (NHANES guidance): 4-year weight for 1999-2002, 2-year otherwise.
        w = d["WTMEC4YR"] * 2 / k if y in (1999, 2001) else d["WTMEC2YR"] / k
        d = d[DEMO_COLS].assign(WTMEC_COMB=w.values, CYCLE=y)
        for f in (bio, cbc, crp):
            lab = pd.read_sas(raw / f"{f}.xpt", format="xport")
            lab = lab.rename(columns={k: v for k, v in RENAME.items() if k in lab.columns and v not in lab.columns})
            keep = ["SEQN"] + [c for c in LAB_COLS if c in lab.columns and c not in d.columns]
            d = d.merge(lab[keep], on="SEQN", how="left", validate="one_to_one")
        m = read_mortality(raw / f"NHANES_{y}_{y+1}_MORT_2019_PUBLIC.dat")
        d = d.merge(m, on="SEQN", how="left", validate="one_to_one")
        frames.append(d)
    out = pd.concat(frames, ignore_index=True)
    missing = [c for c in LAB_COLS if c not in out.columns]
    if missing:
        raise ValueError("NHANES variables absent: " + ", ".join(missing))
    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_csv, index=False)
    return out


# Fasting questionnaire (hours since last meal, PHAFSTHR), for the fasting-only sensitivity analysis.
FASTING = {1999: "PH", 2001: "PH_B", 2003: "PH_C", 2005: "FASTQX_D", 2007: "FASTQX_E", 2009: "FASTQX_F"}


def add_fasting(df: pd.DataFrame, raw_dir: str = "data/raw") -> pd.DataFrame:
    raw = Path(raw_dir); parts = []
    for y, f in FASTING.items():
        dest = raw / f"{f}.xpt"
        if not dest.exists():
            _get([u.format(y=y, y1=y + 1, f=f) for u in XPT_URLS], dest)
        d = pd.read_sas(dest, format="xport")
        parts.append(d[["SEQN", "PHAFSTHR"]])
    return df.merge(pd.concat(parts), on="SEQN", how="left")
