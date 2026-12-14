# Discovering Is Not Recovering

Code, results and analytical tables for risk-controlled random auditing of unseen attacks at IoT gateways. A gateway classifier labels most traffic as benign; a small random audit of predicted-benign records either certifies a bound on the missed-attack rate or discovers an unseen attack. The repository reproduces the exact discovery guarantees, the discovery–recovery decomposition, and the experiments on N-BaIoT and CICIoT2023 (with an RT-IoT2022 sensitivity study).

## Contents
- `Code/Gateway_Budget.ipynb` — the complete workflow (sections 1–18).
- `Code/*.py` — data preparation (`prepare_uci.py`, `sample_ciciot2023.py`), arrival experiments (`nbiot_arrival_far.py`, `cic_arrival.py`, `cic_arrival_far.py`), operating-point-aware audit (`nbiot_arrival_opaudit.py`, `cic_arrival_opaudit.py`, `opaudit_analysis.py`), fixed false-alarm metrics (`farmetrics.py`), decomposition and inference (`decomposition.py`, `unit_inference.py`, `budget_profile.py`), overlap diagnostic (`cic_overlap.py`), summaries and figures (`summarise.py`, `plot_*.py`).
- `Results/` — configuration, sampling manifests and one record per run; `Results/CICIoT2023/` holds the replication and its pre-specified protocol (`Protocol_CICIoT2023.md`); `Results/FixedFAR/` holds the fixed false-alarm, unit-level and operating-point-aware analyses.
- `Analytical/` — finite-population audit calculations.
- `Figures/` — figures produced from `Results/`.

## Data
The datasets are public and are not redistributed here:
- N-BaIoT and RT-IoT2022 — UCI Machine Learning Repository.
- CICIoT2023 — Canadian Institute for Cybersecurity, University of New Brunswick.

## Reproduce
Python 3.12 with the packages in `requirements.txt`. Open `Code/Gateway_Budget.ipynb` and supply the data through one environment variable set before the configuration cell:
1. `DNR_ZIPS=<folder with N-BaIoT.zip and RT-IoT2022.zip>` — extracts (needs `bsdtar`) and samples the archives.
2. `DNR_DATA=<extracted N-BaIoT folder>` and `DNR_RT_CSV=<extracted RT-IoT2022 file>`.
3. `DNR_CACHE=<folder of sampled .npz arrays>` (about 150 MB, created once with `DNR_SAVE_CACHE=<folder>`).

CICIoT2023 sections need `CIC_ZIP_DIR` (folder with `CICIoT2023.zip`) or `CIC_CACHE` (sampled arrays). Standalone runs:
```
CIC_CACHE=<dir> python Code/cic_arrival_far.py out.csv DDoS DoS Mirai Recon Spoofing Web BruteForce
DNR_CACHE=<dir> python Code/nbiot_arrival_far.py mirai out.csv
python Code/decomposition.py
python Code/unit_inference.py
CIC_CACHE=<dir> python Code/cic_overlap.py
python Code/opaudit_analysis.py
python Code/budget_profile.py
```
`DNR_VERIFY=1` runs every section once on the real data with one seed; `DNR_SMOKE=1` uses synthetic gateways. Both are code checks, not results. On Colab, working files stay on the local disk and small result files are copied to Drive.

## Scope
Feature signatures are disjoint across partitions but source captures are shared. The N-BaIoT arrival experiment uses seven devices and two attack families; CICIoT2023 uses one gateway, seven categories and a within-file block split. All analyses use one linear learner (ridge logistic regression). The CICIoT2023 primary comparison is negative and is reported as such. Independent captures are needed to assess deployment performance.

## Citation
See `CITATION.cff`. An archived release with a DOI is available on Zenodo.

## Licence
MIT — see `LICENSE`.
