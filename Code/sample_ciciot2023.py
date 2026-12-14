# Samples up to 10,000 rows per CICIoT2023 category from CICIoT2023.zip, keeping each row's relative position in its file.
# usage: python sample_ciciot2023.py <folder with CICIoT2023.zip> <output folder> <category>
import zipfile, sys, os, io, time, json, numpy as np, pandas as pd
D, OUT, want = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(OUT, exist_ok=True)
CAT = {'Benign_Final': 'Benign', 'MITM-ArpSpoofing': 'Spoofing', 'DNS_Spoofing': 'Spoofing', 'DictionaryBruteForce': 'BruteForce', 'VulnerabilityScan': 'Recon'}
for w in ['SqlInjection', 'CommandInjection', 'XSS', 'BrowserHijacking', 'Backdoor_Malware', 'Uploading_Attack']: CAT[w] = 'Web'
def cat(folder):
    if folder in CAT: return CAT[folder]
    for p in ('DDoS', 'DoS', 'Mirai', 'Recon'):
        if folder.startswith(p + '-'): return p
    raise KeyError(folder)
Q = 10000; z = zipfile.ZipFile(os.path.join(D, 'CICIoT2023.zip'))
files = [i for i in z.infolist() if i.filename.endswith('.csv') and cat(i.filename.split('/')[-2]) == want]
tot = sum(i.file_size for i in files); t0 = time.time(); parts = []; meta = []
for fi, i in enumerate(sorted(files, key=lambda x: x.filename)):
    rng = np.random.default_rng([0, fi, len(want)]); k = max(1, int(round(Q * i.file_size / tot)))
    with z.open(i) as fh:
        header = fh.readline(); keep = []; pos = []; n = 0; buf = b''; rate = None
        for blk in iter(lambda: fh.read(1 << 23), b''):
            buf += blk; lines = buf.split(b'\n'); buf = lines.pop()
            if rate is None:
                avg = np.mean([len(l) + 1 for l in lines[:2000]]); rate = min(1.0, 3.0 * k / (i.file_size / avg))
            u = rng.random(len(lines))
            for j in np.flatnonzero(u < rate):
                if lines[j].strip(): keep.append(lines[j]); pos.append(n + j)
            n += len(lines)
        if buf.strip():
            if rng.random() < rate: keep.append(buf); pos.append(n)
            n += 1
    pos = np.array(pos); sel = np.sort(rng.choice(len(keep), min(k, len(keep)), replace=False)) if len(keep) else np.array([], int)
    if len(sel):
        df = pd.read_csv(io.BytesIO(header + b'\n'.join(keep[s] for s in sel)), float_precision='round_trip'); assert df.shape[1] == 39
        parts.append((df.to_numpy(np.float64), pos[sel] / max(n, 1), i.filename))
    meta.append(dict(file=i.filename, rows=n, sampled=int(len(sel))))
    print(want, fi + 1, len(files), i.filename.split('/')[-1], n, len(sel), round(time.time() - t0), flush=True)
X = np.vstack([p[0] for p in parts]); frac = np.concatenate([p[1] for p in parts])
fid = np.concatenate([np.full(len(p[0]), j) for j, p in enumerate(parts)])
np.savez_compressed(f'{OUT}/{want}.npz', X=X, frac=frac, fid=fid, files=np.array([p[2] for p in parts]))
json.dump(meta, open(f'{OUT}/{want}_meta.json', 'w')); print('DONE', want, X.shape, round(time.time() - t0), flush=True)
