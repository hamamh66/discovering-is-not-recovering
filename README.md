# Discovering Is Not Recovering

Risk-controlled auditing of unseen attacks at IoT gateways.
Target: Ad Hoc Networks (Elsevier).

This archive contains the analysis code, records and figures. The manuscript sources and Word letter are separate.

## Selective withholding at the tolerance boundary

Run python Code/boundary.py from the project root with NumPy 2.3.5 or execute Part A through A3 in the notebook. The proof checks use integer arithmetic. Results/Scope/boundary.csv contains false-release counts over 100,000 synthetic draws per budget. The oracle examines all nine single deletions on each draw. This differs from the availability simulation on the archived lists, which suppresses the largest sampled error count. Part A was rerun against the included records. Training was not repeated.

## Offline replay

Run Part A of Code/Gateway_Budget.ipynb in a writable folder with Python 3.12 and NumPy 2.3.5. It embeds a lossless projection of the archived data and checks against the input files when available. Alternatively run python Code/scope.py from the extracted package, then python Code/contrast_plot.py with ReportLab installed. The notebook writes to gateway_replay/ and the script writes to Results/Scope/. The two routes generated identical CSV files. The plot is Figures/Contrasts.pdf.

The scope simulation fixes the generator seed at 20261220. The 450,000 samples represent repeated draws on three fixed populations. They are not independent network deployments. All candidate scopes are safe on these populations. The small exhaustive test checks false release separately. The paired analysis uses all 21 checkpoints from three existing arms. No model is retrained in these analyses.

The training instructions below apply to Part B.

## Contents
- `Figures/` — Audit, Devices, Transfer, Arrival, Discovery, Contrasts.
- `Code/Gateway_Budget.ipynb` — offline replay and optional training workflow (sections 1–19).
- `Code/prepare_uci.py`, `summarise.py`, `plot_paired.py`, `plot_transfer.py`, `plot_arrival.py` — extraction, summaries and figures.
- `Results/` — configuration, sampling manifest and one record per run.
- `Analytical/` — finite-population calculations.

## What is established and how
Proved (Section 3): exact single-look, staged and class-stratified audits; zero-error feasibility and the cost recursion; discovery power, the expected number of labels to a first discovery, the certify-or-discover dichotomy and the pooled audit; the pooled audit when reports are lost independently of their content (top-up among responders) and when gateways may stay silent for any reason (unreported inspections counted as errors); the discovery-recovery decomposition and its headroom bound; cached proposals and thresholded reporting.

Measured:
- N-BaIoT static pilot, planned before the runs: `Results/<seed>_<arm>.json`, `primary_table.csv`, `paired_scores.csv`, `audit_report.csv`, `h3.csv`; post hoc ablations `shortlist_ablation.csv`, `pooled_*.csv`, `sibling_transfer.csv`.
- N-BaIoT family holdout and silent arrival, designed after the pilot: `family_transfer.csv`, `policy_transfer.csv`, `arrival_runs.csv`, `discovery_calibration.csv`.
- CICIoT2023 replication under the protocol frozen on 13 December 2026 (`Results/CICIoT2023/Protocol_CICIoT2023.md`): `Results/CICIoT2023/arrival_runs.csv`, `partition_info.json` and the sampling manifests `*_meta.json`. The primary comparison was negative and is reported as such.
- Post hoc, both datasets: fixed false-alarm operating points and full-label ceilings (`Results/FixedFAR/nb_far_runs.csv`, `cic_far_runs.csv`), and the CICIoT2023 overlap diagnostic (`overlap_diagnostic.csv`, `overlap_positions.csv`). Acquisition in these runs is identical to the original runs; default-threshold recall is reproduced exactly.
- Post hoc unit-level inference (device or category as unit): `Results/FixedFAR/unit_inference.csv`. Exploratory operating-point-aware audit: `Results/FixedFAR/nb_opaudit_runs.csv`, `cic_opaudit_runs.csv`, `opaudit_unit_inference.csv`.
- Lost and withheld reports (analytical, no training): `Code/lossy_audit.py` writes `Results/Network/retransmission.csv`, `absent_gateways.csv`, `missing_as_error_scaling.csv` and `outcome_dependent_silence.csv` from the archived lists in `Results/pooled_lists.csv`. About eight minutes on two cores: `python Code/lossy_audit.py`.
- `repro_check.json`: five pilot arms rerun on a second machine (reproducible in aggregate, not bit for bit across platforms).

## Reproduce
Open `Code/Gateway_Budget.ipynb` in a Python 3.12 kernel with NumPy, pandas, SciPy and matplotlib. Three ways to supply the data:
1. `DNR_ZIPS=<folder with N-BaIoT.zip and RT-IoT2022.zip>` — extracts the archives (needs `bsdtar`; libarchive-tools on Ubuntu) and samples them.
2. `DNR_DATA=<extracted N-BaIoT folder>` and `DNR_RT_CSV=<extracted RT_IOT2022 file>`.
3. `DNR_CACHE=<folder of sampled .npz arrays>` — about 150 MB, no extraction. Create the folder once with `DNR_SAVE_CACHE=<folder>` under option 1 or 2. This is the practical route on Colab.

Set the variable before the configuration cell and run the sections in order. Sections 13–17 are post hoc analyses, except the CICIoT2023 arrival runs of section 17, which follow the frozen protocol. Section 17 needs `CIC_ZIP_DIR` (folder with `CICIoT2023.zip`) or `CIC_CACHE` (sampled arrays). Standalone: `CIC_CACHE=<dir> python Code/cic_arrival_far.py out.csv DDoS DoS Mirai Recon Spoofing Web BruteForce`, `DNR_CACHE=<dir> python Code/nbiot_arrival_far.py mirai out.csv`, then `python Code/decomposition.py`, `python Code/unit_inference.py` and `CIC_CACHE=<dir> python Code/cic_overlap.py`. The operating-point-aware audit (section 18) runs with `Code/cic_arrival_opaudit.py` and `Code/nbiot_arrival_opaudit.py`, summarised by `python Code/opaudit_analysis.py`. `DNR_VERIFY=1` runs every section once on the real data with one seed and short post hoc sections, as a code check whose numbers are not results. `DNR_SMOKE=1` runs synthetic gateways and `DNR_QUICK=1` shortens sections 15–16; both are code checks and their numbers are not results. Sections 15–16 need about one hour on two cores. Working files stay on the local disk; small result files are copied to `MyDrive/Outputs/Discovering_Is_Not_Recovering/` on Colab.

`python Code/summarise.py` rebuilds the pilot summaries and `python Code/plot_arrival.py` the arrival figures from `Results/`.

## Scope of the evidence
Feature signatures are disjoint across partitions but source captures are shared. Three seeds vary acquisition on one split. The N-BaIoT arrival experiment uses seven devices and two attack families; CICIoT2023 uses one gateway, seven categories and a within-file block split. All analyses use one linear learner. The sibling-device check covers two device models. Simulated payload excludes transport overhead. The notebook was executed locally in batches; the interactive Colab workflow has not been verified end to end. The analysis of lost and withheld reports assumes independent losses for the top-up rule and correct reports from the gateways that answer; it has not been run on an emulated or deployed network. Independent captures are needed to assess deployment performance.

## Budget sensitivity analysis
Run python Code/budget_profile.py from the extracted project to reproduce Results/FixedFAR/budget_profile.csv from the archived trajectories. Each positive checkpoint has equal weight. This secondary analysis uses no new training. In Code/decomposition.py reference_mix averages the empirical reference gap on discovered runs and actual changes on the others. It is descriptive. The supplied notebook verification log covers a shortened Linux execution only.

## Citation and license

Habib Hamam (2026). Discovering Is Not Recovering: Risk-Controlled Auditing of Unseen Attacks at IoT Gateways. Software v2.0.0, corresponding to manuscript revision 5. [Zenodo archive, all versions](https://doi.org/10.5281/zenodo.25171729).

MIT license for the code. Original datasets remain subject to their providers' terms and are not redistributed here.
