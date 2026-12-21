"""Stationary pair branch selection and static chart masks."""
from pathlib import Path
import json
import numpy as np

def plan(root):
    states={}
    for branch in ('17_001','17_002','18_001','19_001','20_001','21_001'):
        folder=root/f'double_v{branch}'/'run'
        files=sorted(folder.glob('state_*/manifest.json'))
        first=int(files[0].parent.name.split('_')[1])
        states={i:v for i,v in states.items() if i<first}
        for path in files:
            info=json.loads(path.read_text())
            k=info['steps']
            states[k]=(k,info['s'],str(path.parent))
    seq=list(states.values())
    assert seq[0][0]==0 and seq[-1][0]==197 and min(np.diff([a[1] for a in seq]))>0
    return seq

def masks(folder,run):
    meta={}
    for i,a in enumerate(run.fields):
        meta[f'origin{i}']=a.site.origin
        meta[f'h{i}']=a.h
        meta[f'mask{i}']=a.needed.astype('u1')+a.active.astype('u1')
    np.savez(folder/'atlas.npz',**meta)
