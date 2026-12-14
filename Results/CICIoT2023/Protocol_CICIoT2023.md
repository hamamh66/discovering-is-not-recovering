# Replication protocol: silent arrival of an unlabelled attack category (CICIoT2023)

Frozen on 13 December 2026, before any CICIoT2023 record was loaded or any model was fitted on it.
Inspected before freezing: the list of CSV files in `CICIoT2023.zip`, their folder names and compressed sizes, the header and the first data row of one file, and the dataset README.

## 1. Data
- Source: `CICIoT2023.zip`, 309 CSV files in 34 folders (one folder per traffic type, plus `Benign_Final`). `MERGED_CSV.zip` is not used for training or testing; it is used only to check that label totals agree for the sampled files.
- Features: the 39 numeric columns of the CSV files. File names, folder names and paths never enter the model.
- Category of a file, from its folder (the seven attack categories of the dataset description):
  - DDoS: all `DDoS-*` folders (12)
  - DoS: all `DoS-*` folders (4)
  - Mirai: all `Mirai-*` folders (3)
  - Recon: `Recon-HostDiscovery`, `Recon-OSScan`, `Recon-PingSweep`, `Recon-PortScan`, `VulnerabilityScan`
  - Spoofing: `MITM-ArpSpoofing`, `DNS_Spoofing`
  - Web: `SqlInjection`, `CommandInjection`, `XSS`, `BrowserHijacking`, `Backdoor_Malware`, `Uploading_Attack`
  - BruteForce: `DictionaryBruteForce`
  - Benign: `Benign_Final`
- Sampling (seed 0, fixed): up to 10,000 rows per category, spread over its files in proportion to file size; every row of a category is kept when it has fewer. Rows are drawn uniformly within each file and keep their position in the file.

## 2. Partition
- Many traffic types consist of a single file, so whole files cannot be separated between learning and test for every category. The split is a block split inside every file: rows in the first 70% of a file's positions are learning rows, rows after 71% are test rows, and the 1% between them is discarded.
- Exact feature signatures that appear in both partitions are removed from the test partition. Their number is reported.
- The split is described in the article as a within-file block split, not as independent captures.
- The partition is fixed. Seeds vary initial labels, acquisition and the draw of arriving records.

## 3. Arrival experiment
- For each attack category c in turn: the gateway's visible pool holds the learning rows of Benign and of the six other categories. Scaling and the kernel bandwidth are fitted on this pool.
- Phase 1, identical for all rules: 20 uniform initial labels, then Eq. (3) (entropy shortlist, product score) in batches of 50 up to 5% of the visible pool.
- Arrival: n = round(p x benign learning pool) learning rows of c become visible, drawn uniformly, for p in {1%, 5%, 25%}. If c has fewer learning rows than n, that (c, p) cell is skipped and reported; it is not replaced.
- Phase 2: each rule spends 1,000 labels in 20 batches of 50 and refits after every batch. No pseudo-labels.
- Rules (7): uniform audit (uniform draw from unlabelled records predicted benign), half audit and half Eq. (3), diversity, random (uniform from the whole unlabelled pool), entropy, Eq. (3), Eq. (3) on a random shortlist. Code identical to the N-BaIoT arrival experiment.
- Seeds: 0-4. Model: the ridge logistic regression of the N-BaIoT experiments, unchanged.
- The test partition is never queried for labels.

## 4. Endpoints and analysis
- Primary endpoint: recall on the test rows of the arriving category after 1,000 phase-2 labels.
- Primary comparison: uniform audit minus random, paired by configuration (category x prevalence x seed). Reported: mean difference over configurations; one-sided Wilcoxon signed-rank test (alternative: audit > random) at alpha = 0.05; number of categories whose mean difference is positive.
- Secondary (descriptive, no tests): recall after 50, 100, 250, 500 labels; labels to first labelled arriving record; false-alarm rate on benign test rows; recall on the six known categories; 10th percentile and minimum of arriving-category recall per rule; observed first-discovery frequency against the hypergeometric prediction from the sentinel list at arrival; comparisons with the score-based rules.
- Results are reported whatever their direction, separately from N-BaIoT. Any deviation from this protocol is listed in the article.
