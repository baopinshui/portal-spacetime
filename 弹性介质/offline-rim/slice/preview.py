"""Standalone two-sheet playback; HDF5 retains the unquantized display fields."""
import base64
import gzip
import io
import json
from pathlib import Path

import h5py
import numpy as np


def export(folder):
    folder=Path(folder)
    rows=[json.loads(s) for s in (folder/'diagnostics.jsonl').read_text().splitlines()]
    packed=io.BytesIO()
    with h5py.File(folder/'slice.h5','r') as f, gzip.GzipFile(fileobj=packed,mode='wb',compresslevel=3) as gz:
        info=dict(n=int(f.attrs['n']),speed=float(f.attrs['speed']),frames=[],rows=rows,
                  geometry=json.loads(f.attrs['config'])['geometry'],status=f.attrs['status'])
        for i,t in enumerate(f['time'][:]):
            q=f['q'][i].astype('f8')
            low=q.min(axis=0)
            scale=(q.max(axis=0)-low)/65535
            scale[scale==0]=1
            gz.write(np.rint((q-low)/scale).astype('<u2').tobytes())
            d=f['damage'][i]
            gz.write(np.where(d>=1,255,np.minimum(254,np.rint(d*255))).astype('u1').tobytes())
            stretch=f['stretch'][i]
            gz.write(np.rint(np.clip(stretch-1,0,1)*255).astype('u1').tobytes())
            info['frames'].append([float(t),*low.tolist(),*scale.tolist()])
    template=Path(__file__).with_name('preview.html').read_text(encoding='utf8')
    with (folder/'preview.tmp').open('w',encoding='utf8') as out:
        prefix,tail=template.split('__DATA__')
        out.write(prefix.replace('__META__',json.dumps(info,ensure_ascii=False,separators=(',',':'))))
        out.write(base64.b64encode(packed.getbuffer()).decode('ascii'))
        out.write(tail)
    (folder/'preview.tmp').replace(folder/'预览.html')


if __name__=='__main__':
    import sys
    export(sys.argv[1])
