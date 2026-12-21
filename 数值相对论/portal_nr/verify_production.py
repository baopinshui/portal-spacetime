"""v4 completed-step measurements, time windows, regrids, restart, and a crossing ray."""
from pathlib import Path
import json,tempfile
import numpy as np
from production import Config,Policy,evolve,load_checkpoint
from adaptive_io import ArchiveReader,Spacetime


def verify(raw,packed):
    full=load_checkpoint(raw)
    end=load_checkpoint(packed)
    assert full[0]==end[0]
    for key in full[2]:
        assert np.array_equal(full[2][key].view('u8'),end[2][key].view('u8')),key
    def crc(root):
        return {(seg.name,row['step']):row['fp64_crc32'] for seg in root.glob('segment_*')
            for row in map(json.loads,(seg/'steps.jsonl').read_text().splitlines())}
    a,b=crc(raw),crc(packed)
    assert all(a[key]==v for key,v in b.items())
    paths=[raw,packed]
    err=np.zeros(2)
    with ArchiveReader(raw) as ref,ArchiveReader(paths) as resumed:
        assert ref.last==resumed.last==full[0]
        for j in range(ref.first,ref.last+1):
            diff=(ref.frame(j)-resumed.frame(j)).reshape(2,-1)
            err=np.maximum(err,abs(diff).max(axis=1))
    def ray(folder,substeps=4):
        with Spacetime(folder) as st:
            return st.backtrace(st.t_max,(1.77,.13,.01),(1.,0.,.01),substeps=substeps)
    a,b,c=ray(raw),ray(paths),ray(raw,8)
    assert min(a.xyz[0,0],b.xyz[0,0])>np.pi/2 and max(a.xyz[-1,0],b.xyz[-1,0])<-np.pi/2
    assert err[0]<1.e-8 and err[1]<1.e-6
    return dict(last=end[0],crc_matches=len(crc(packed)),end_bitwise_equal=True,max_errors=err.tolist(),
        ray_endpoint=b.xyz[-1].tolist(),max_null=float(abs(b.null).max()),
        raw_max_null=float(abs(a.null).max()),raw_half_step_max_null=float(abs(c.null).max()),
        direction_error=float(np.linalg.norm(b.direction[-1]-a.direction[-1])),
        frequency_relative=abs(float(b.frequency[-1]/a.frequency[-1]-1.)))


def main():
    here=Path(__file__).resolve().parent
    c=Config(sx=16,sy=16,nz=12,amp=.008,cx=.18,cy=-.09,radius=1.17,dt=.0224,pad=2.6)
    p=Policy(epoch=32)
    kw=dict(stride=2,check_every=32,checkpoint_every=64,window=8,fingerprint=True,tol=1.e-8)
    with tempfile.TemporaryDirectory(prefix='verify_',dir=here) as tmp:
        assert Path(tmp).resolve().parent==here
        raw,packed=Path(tmp)/'raw',Path(tmp)/'resumed'
        a=evolve(c,p,raw,200,raw=True,**kw)
        restart=load_checkpoint(raw/'checkpoint_000000000064.npz')
        b=evolve(c,p,packed,136,restart=restart,**kw)
        assert a['last']==b['last']==200 and a['event'] is None and b['event'] is None
        result=verify(raw,packed)
        print(result)
        (here/'v4_archive.json').write_text(json.dumps(dict(raw=a,packed=b,verify=result),indent=2)+'\n')


if __name__=='__main__':main()
