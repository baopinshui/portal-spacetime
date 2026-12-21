"""Measure production-order bytes per site-step with all headers, CRCs and shared endpoints.
Run after portal_archive_source or portal_archive_replay --materialize.
"""
import json, tempfile, time
from pathlib import Path
import numpy as np
import portal_archive_stress as waves
import portal_archive_stream as ss
from portal_archive import ROOT,Shard,cut,tiles

def encode(path,A,info,n,e,predict):
    t0=time.perf_counter()
    ed=float(f'{100*e:.12g}')
    with ss.StreamWriter(path,A.shape,info,e,ed,workers=4,spatial=predict,nominal=n) as enc:
        for v in A:
            enc.feed(v)
        out=enc.finish()
    return out,time.perf_counter()-t0

def bench(a,info,tmp,n,e,predict,keep=False):
    size=time_s=count=0
    errors=np.zeros(2)
    seam=0.
    prev=None
    for start in range(0,len(a)-1,n):
        sl=a[start:start+n+1]
        path=tmp/f'part{start}.g4c'
        loc=dict(info)
        if 'origin' in loc:
            loc['origin']=[info['origin'][0]+start*info['spacing'][0],*info['origin'][1:]]
        out,dt=encode(path,sl,loc,n,e,predict)
        time_s+=dt
        size+=out['bytes']
        count+=out['midpoints']
        with ss.StreamShard(path) as rd:
            last={}
            for pos in rd.index:
                tile=rd.read(pos)
                if prev is not None:
                    seam=max(seam,float(np.max(abs(tile[0]-prev[pos]))))
                last[pos]=tile[-1].copy()
                err=abs(tile-sl[cut(pos,rd.side)]).reshape(n+1,2,-1).max(axis=(0,2))
                errors=np.maximum(errors,err)
            prev=last
        if keep:
            dest=ROOT/'rim_delta.g4c'
            if not dest.exists():
                path.rename(dest)
            else:
                assert path.read_bytes()==dest.read_bytes()
                path.unlink()
            ss.repack(dest,tmp/'converted.g4h')
            assert (tmp/'converted.g4h').read_bytes()==(ROOT/'archive_7.g4h').read_bytes()
        else:
            path.unlink()
    assert seam==0. and np.all(errors<=[e,e*100])
    points=int(np.prod(a.shape[2:])*(len(a)-1))
    return dict(span=n,e=e,delta3=predict,bytes=size,B_per_site_step=size/points,seconds=time_s,
        M_per_second=points/time_s/1e6,peak_errors=errors.tolist(),seam=seam,midpoints=count)

def main():
    info=json.loads((ROOT/'source.json').read_text())
    v=np.random.default_rng(42).integers(0,2**32,size=(2,10*12*12*16),dtype='u4')
    r=v.copy()
    for inv in False,True: ss._endpoint(v,(12,12,16),inv)
    assert np.array_equal(v,r)
    A=np.load(ROOT/'source.npy',mmap_mode='r')
    res={}
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        tmp=Path(temp)
        p=tmp/'warm.g4c'
        encode(p,A[:3,:,:12,:12,:16],info,2,1.e-7,True)
        for key in ('rim',*waves.CASES,'pulse'):
            if key!='rim':
                A=waves.pulse() if key=='pulse' else waves.dense(*waves.CASES[key])
                info=dict(spacing=[waves.DT]+[waves.DX]*3,synthetic=True)
            res[key]=[]
            for n,e,delta in [(32,1.e-7,False),(32,1.e-7,True),(16,1.e-7,True),
                              (32,1.e-8,True),(32,1.e-6,True)]:
                out=bench(A,info,tmp,n,e,delta,key=='rim' and n==32 and e==1.e-7 and delta)
                res[key].append(out)
                print(key,n,e,delta,'%.4f B/site-step  %.3f M/s'%(out['B_per_site_step'],out['M_per_second']),flush=True)
            del A
    (ROOT/'capacity.json').write_text(json.dumps(res,indent=2)+'\n')

if __name__=='__main__':
    main()
