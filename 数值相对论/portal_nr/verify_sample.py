"""Replay and validate the distributed 224-step collar run, including one traversing ray."""
from dataclasses import replace
from pathlib import Path
import argparse,json,zlib
import numpy as np
from run import restart
from solver import Solver
from spacetime import Spacetime
from io_nr import StreamShard,load_checkpoint,_interpolate
import geometry


class RawTube(Spacetime):
    """Cache a narrow tube around the selected geodesic from full raw states."""
    def __init__(self,model,count):
        self.mesh=q=model.mesh
        self.D,self.dt=q.D,q.dt
        self.t_min=self.epoch=0.
        self.t_max=count*q.dt
        self.begin=np.array([q.nx//2-19,q.ny//2-7,-3])
        self.data=np.empty((count+1,20,39,15,7))
    def take(self,i,u):
        x,y,z=self.begin
        self.data[i]=np.take(u[:,x:x+39,y:y+15],np.arange(z,z+7),axis=-1,mode='wrap')
    def at(self,tau,x,y,z):
        ds=self.mesh.info['spacing']
        grid=(np.array([x,y,z])-self.mesh.info['origin'][1:])/ds[1:]-self.begin
        a,b,c=idx=np.floor(grid).astype(int)
        if np.any(idx<1) or np.any(idx+2>=self.data.shape[-3:]):raise ValueError('ray left test tube')
        t=tau/self.dt
        i=min(int(t),len(self.data)-2)
        block=self.data[i:i+2,:,a-1:a+3,b-1:b+3,c-1:c+3]
        g=_interpolate(block,ds,t-i,grid-idx)
        bg,d=geometry.metric(x,y,self.D)
        g[0]+=bg
        g[2:4]+=d
        return g


def test_sample(path):
    rows=[json.loads(line) for line in (path/'steps.jsonl').read_text().splitlines()]
    last=len(rows)-1
    assert last==224
    s=restart(path/'checkpoint_000000000000.npz')
    tube=RawTube(s,last)
    peak=np.zeros(2)
    for i,r in enumerate(rows):
        if i:s.evolve()
        u=s.U.get()
        assert zlib.crc32(u)==r['fp64_crc32'],i
        tube.take(i,u)
        if i==112 or i==last:
            j,info,state=load_checkpoint(path/r['checkpoint'])
            assert j==i
            assert np.array_equal(u.view('u8'),state['metric'].view('u8'))
            assert np.array_equal(s.M.get().view('u8'),state['material'].view('u8'))
            if i==112:s=restart(path/r['checkpoint'])
        if i%16==0 and i!=last:
            p=path/rows[i+16]['metric']
            if i:prev=decoded[-1].copy();del decoded
            with StreamShard(p) as sh:
                decoded=np.empty(sh.shape)
                for a in sh.index:
                    tile=sh.read(a)
                    sl=tuple(slice(x,x+n) for x,n in zip(a,tile.shape[2:]))
                    decoded[(slice(None),slice(None),*sl)]=tile
                if i:assert np.array_equal(prev,decoded[0])
        peak=np.maximum(peak,np.max(abs(u-decoded[i%16 if i<last else -1]).reshape(2,-1),axis=1))
    assert np.all(peak<=[1.e-8,1.e-6])
    del decoded
    print('all raw CRCs, restart state and seams passed',peak,flush=True)
    result=dict(steps=last,crc_matches=len(rows),checkpoint_bitwise=[112,224],seams=13,
                grid_max_error=peak.tolist(),bytes=sum(r.get('metric_bytes',0) for r in rows))
    q=s.mesh
    wider=Solver(replace(s.c,pad=3.4))
    for _ in range(last):wider.evolve()
    X,Y=wider.mesh.ox-q.ox,wider.mesh.oy-q.oy
    wide=wider.U.get()[:10,X:-X,Y:-Y]
    diff=abs(wide-u[:10])
    result.update(collar_increase_cells=[X,Y],global_difference=float(diff.max()),
        rim_metric_difference=float(diff[:,q.ox:-q.ox,q.oy:-q.oy].max()),
        flow_difference=float(abs(s.M.get()[:3]-wider.M.get()[:3]).max()))
    print(result,flush=True)
    def ray(st,sub=4):
        a=st.backtrace(st.t_max,(1.77,.13,.01),(1.,0.,.01),substeps=sub)
        assert a.xyz[0,0]>np.pi/2 and a.xyz[-1,0]<-np.pi/2
        assert a.xyz[0,2]>0>a.xyz[-1,2]
        return a
    with Spacetime(path) as st:
        arch=ray(st)
    ref=ray(tube)
    refine=ray(tube,8)
    def compare(a):
        return dict(max_abs_null=float(abs(a.null).max()),end=a.xyz[-1].tolist(),
            local_frequency=float(a.frequency[-1]),
            endpoint_error_h=float(np.linalg.norm(a.xyz[-1]-ref.xyz[-1])),
            angle_rad=float(2*np.arcsin(.5*np.linalg.norm(a.direction[-1]-ref.direction[-1]))),
            frequency_error=float(abs(a.frequency[-1]/ref.frequency[-1]-1)))
    result.update(archive_ray=compare(arch),raw_ray=compare(ref),double_substeps=compare(refine))
    assert result['archive_ray']['angle_rad']<1.e-5 and result['archive_ray']['frequency_error']<1.e-5
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output',type=Path)
    cli.add_argument('--path',type=Path,default=Path(__file__).resolve().parent/'sample')
    args=cli.parse_args()
    r=test_sample(args.path)
    print(r)
    if args.output:args.output.write_text(json.dumps(r,indent=2)+'\n',encoding='utf8')
