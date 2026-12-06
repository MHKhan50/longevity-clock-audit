#!/bin/bash
# Full run on a Mac: downloads NHANES 1999-2010 and the 2019 Linked Mortality Files from CDC (about 60 MB),
# merges them, runs the tests and the audit (a few minutes). Data stay in data/, which is not committed.
set -e
cd "$(dirname "$0")/.."
python3 -m pip install --user -q numpy pandas scikit-learn pytest
python3 -m pytest -q
PYTHONPATH=src python3 -m longevity_audit.cli download
PYTHONPATH=src python3 -m longevity_audit.cli prepare
PYTHONPATH=src python3 -m longevity_audit.cli audit
cp data/raw/download_manifest.csv results/
