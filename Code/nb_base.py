# Loads the notebook's functions and the sampled N-BaIoT arrays (set DNR_CACHE to the folder of .npz files).
# Executes notebook cells 1, 3, 9, 11, 13 and 15 on the sampled arrays.
import json, os, sys, numpy as np, pandas as pd, time
os.environ.setdefault("DNR_SMOKE","0")
_nb=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Gateway_Budget.ipynb')))
def _src(i): return ''.join(_nb['cells'][i]['source'])
G=globals()
exec(_src(1),G)
exec(_src(3).split("checks=0")[0],G)
CACHE=os.environ['DNR_CACHE'].rstrip('/')+'/'
DATA={}
for f in sorted(os.listdir(CACHE)):
    z=np.load(CACHE+f); DATA[f[:-4]]=dict(X=z['X'],y=z['y'],cap=z['cap'],caps=list(z['caps']))
import hashlib
exec(_src(9).rsplit("partition_audit",1)[0],G)
exec(_src(11),G); exec(_src(13),G); exec(_src(15),G)
