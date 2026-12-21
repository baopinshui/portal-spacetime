"""Extract the azimuthal slab reached by past rays from the near camera.
Cropping is checked by each CUDA lookup. No angular extrapolation.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import tempfile,shutil,zlib,time
import numpy as np
from render_film import ROOT,PLAN,loadk,waitrow,CACHE
import render_cache as arc

NZ=16
LO=17
FAST=Path(tempfile.gettempdir())/'portal_v5_render_cache'/'cone'
def pair(k):
    file=f'cone_{k:04}.zst'
    return ROOT/file,FAST/file

def slim(k):
    p,q=pair(k)
    if not (p.exists() or q.exists()):raise FileNotFoundError(p)
    with (p if p.exists() else q).open('rb') as f:
        magic,nx,ny,nz,nc,qg,qv,tile,crc=arc._HEAD.unpack(f.read(arc._HEAD.size))
        assert (nz,nc)==(NZ,20)
        a=np.empty((nx,ny,nz,nc),np.float32)
        for i in range(0,nx,tile):
            n,m,key=arc._RECORD.unpack(f.read(arc._RECORD.size))
            v=a[i:i+tile].ravel()
            raw=np.frombuffer(arc.zstd_decompress(f.read(n),m),np.uint8).reshape(-1,20,len(v)//20)
            arc._unpack(raw,v,v.view(np.uint32),ny,nz,qg,qv)
        if zlib.crc32(a)!=crc:raise ValueError('bad angular slab CRC')
    return a

def main():
    size=0;start=time.time()
    FAST.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for k in range(len(PLAN)):
            p,q=pair(k)
            if p.exists() or q.exists():continue
            r=waitrow(k)
            file=CACHE/r['file']
            quanta=(1.6799999999999998e-09,4.464285714285714e-07)
            if file.suffix=='.zst':
                with file.open('rb') as f:quanta=arc._HEAD.unpack(f.read(arc._HEAD.size))[5:7]
            v=np.ascontiguousarray(loadk(k)[:,:,LO:LO+NZ])
            data=arc._save_zstd(v,quanta,pool)
            if shutil.disk_usage(ROOT).free<len(data)+1_500_000_000:p=q
            if shutil.disk_usage(p.parent).free<len(data)+1_000_000_000:raise OSError('insufficient scratch space')
            tmp=p.with_suffix('.part')
            tmp.write_bytes(data)
            tmp.replace(p)
            if k%48==0:assert np.array_equal(slim(k).view('u4'),v.view('u4'))
            size+=len(data)
            print(k,p,len(data),size,round(time.time()-start,2),flush=True)
if __name__=='__main__':main()
