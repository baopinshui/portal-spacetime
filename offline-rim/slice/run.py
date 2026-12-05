"""Resolve a normal impact on the diameter slice of the static new metric."""
import argparse
import json
import math
import time
import sys
from pathlib import Path

import h5py
import numpy as np

HERE = Path(__file__).resolve().parent
RIM = HERE.parent
sys.path.insert(0, str(RIM))
from backend import cp, packed_geo, packed_material


def mesh(n):
    stride = n + 1
    i, j = np.indices((n, n)).reshape(2, -1)
    a = i * stride + j
    flip = (i + j) % 2
    a += flip * stride
    x = (1 - 2 * flip) * stride
    triangles = np.stack([np.stack([a, a+x, a+1, np.sign(x)], axis=1),
                          np.stack([a+x+1, a+1, a+x, np.sign(x)], axis=1)], axis=1)
    triangles = triangles.reshape(-1, 4).astype('i4')
    corners = triangles[:, :3].ravel()
    counts = np.bincount(corners, minlength=stride**2)
    return triangles, counts, np.argsort(corners, kind='stable').astype('i4')


class Slice:
    def __init__(self, cfg, n, speed, fps, start, cfl):
        self.n = n
        self.dx = dx = cfg['body']['side'] / n
        self.tri, counts, inc = mesh(n)
        nn, nt = (n+1)**2, 2*n*n
        geo, gel = cfg['geometry'], cfg['materials']['gel']
        self.ref = np.stack(np.indices((n+1, n+1)),axis=-1).reshape(-1,2)*dx
        self.ref[:,0] += geo['R']-cfg['body']['side']/2
        self.ref[:,1] += geo['a']+cfg['body']['front_clearance']
        p = np.zeros((nn, 4))
        p[:,0], p[:,2], p[:,3] = self.ref[:,0], self.ref[:,1]-speed*start, geo['h']
        v = np.zeros_like(p)
        v[:,2] = -speed
        self.nn, self.nt = nn, nt
        self.mass = counts*(gel['rho']*dx*dx/6)
        self.E0 = .5*self.mass.sum()*speed**2
        longitudinal = gel['bulk']+4*(gel['mu']+gel['muv'])/3
        self.substeps = 2*math.ceil(math.sqrt(longitudinal/gel['rho'])/(2*cfl*dx*fps))
        self.dt = np.float64(1/(fps*self.substeps))
        self.start = start
        self.steps = cp.zeros(1, 'i4')
        self.bad = cp.zeros(1, 'i4')
        self.bufs = []
        for _ in range(2):
            state = cp.zeros((nt,15))
            state[:,11] = -1
            self.bufs.append(dict(q=cp.asarray(p), v=cp.asarray(v), state=state,
                f=cp.zeros_like(cp.asarray(p)), energy=cp.zeros(nn), diag=cp.zeros((nt,2))))
            self.bufs[-1]['diag'][:,1]=1
        self.shapes = cp.empty((nn,13))
        self.corner = cp.empty((nt*3,4))
        self.off = cp.asarray(np.r_[0,np.cumsum(counts)].astype('i4'))
        self.inc, self.tri_d, self.mass_d = cp.asarray(inc), cp.asarray(self.tri), cp.asarray(self.mass)
        self.head = cp.empty(1 << ((2*nn-1).bit_length()), 'i4')
        self.link, self.cells = cp.empty(nn, 'i4'), cp.empty((nn,4), 'i4')
        self.mask = np.uint32(self.head.size-1)
        self.geo, self.mat = packed_geo(geo), packed_material(gel)
        self.diam = np.float64(dx*cfg['solver']['contact_diameter_dx'])
        self.stiff = np.float64(longitudinal*cfg['solver']['contact_stiffness_factor'])
        source = ('#define HD __device__ __forceinline__\n'+(RIM/'core.h').read_text()+
                  '\n'+(RIM/'kernels.cu').read_text().replace('#define HD __device__ __forceinline__','')+
                  '\n'+(HERE/'slice.cu').read_text(encoding='utf8'))
        mod = cp.RawModule(code=source,options=('--std=c++17',))
        self.k = {key:mod.get_function(key) for key in
                  ('advance_slice','build_hash','triangle_force','finish_slice','accept_slice')}
        self.stream = cp.cuda.Stream(non_blocking=True)
        cp.cuda.get_current_stream().synchronize()
        # Captured in pairs so the source buffer at every graph boundary is known.
        # Short batches also avoid oversized WDDM submissions on the display GPU.
        self.graphs = {}
        for size in set([min(12,self.substeps),self.substeps % 12])-{0}:
            with self.stream:
                self.stream.begin_capture()
                for k in range(size):
                    self.step(k%2)
                self.graphs[size]=self.stream.end_capture()

    def launch(self,name,n,args):
        self.k[name](((n+127)//128,), (128,), args)

    def step(self,src):
        a,b=self.bufs[src],self.bufs[1-src]
        nn,nt=np.int32(self.nn),np.int32(self.nt)
        self.launch('advance_slice',nn,(a['q'],a['v'],a['f'],self.mass_d,b['q'],b['v'],
                    self.shapes,nn,self.dt,self.geo,self.bad))
        self.launch('triangle_force',nt,(b['q'],self.shapes,self.tri_d,a['state'],b['state'],
                    self.corner,b['diag'],nt,self.geo,self.mat,np.float64(self.dx),self.dt,self.steps,self.bad))
        self.head.fill(-1)
        self.launch('build_hash',nn,(b['q'],self.head,self.link,self.cells,nn,self.diam,self.mask))
        self.launch('finish_slice',nn,(b['q'],b['v'],b['f'],self.shapes,self.mass_d,self.corner,
                    self.off,self.inc,self.head,self.link,self.cells,b['energy'],nn,self.dt,self.diam,
                    self.stiff,self.mask,self.bad))
        self.launch('accept_slice',1,(self.steps,self.bad))

    def frame(self):
        with self.stream:
            for offset in range(0,self.substeps,12):
                self.graphs[min(12,self.substeps-offset)].launch(self.stream)
        self.stream.synchronize()
        return int(self.steps.get()[0]),int(self.bad.get()[0])

    def observe(self,steps):
        buf=self.bufs[steps%2]
        q,v,st,en,diag=(buf[k].get() for k in ('q','v','state','energy','diag'))
        area=self.dx**2/2
        energies=[.5*np.sum(self.mass[:,None]*v*v),area*diag[:,0].sum(),en.sum(),
                  area*st[:,13].sum(),area*st[:,14].sum()]
        damage=st[:,10]
        row=dict(kinetic=energies[0],elastic=energies[1],contact=energies[2],viscous=energies[3],
                 fracture=energies[4],energy_error=sum(energies)/self.E0-1,mean_damage=damage.mean(),
                 damaged_area=area*np.count_nonzero(damage),failed_area=area*np.count_nonzero(damage==1),
                 peak_stretch=diag[:,1].max(),peak_equivalent_history=st[:,12].max())
        for key,col in [('onset',11),('failure',9)]:
            ids=np.flatnonzero(st[:,col]>0)
            if len(ids):
                first=st[ids,col].min()
                elem=ids[st[ids,col]==first]
                pos=self.ref[self.tri[elem,:3]].mean(axis=1)
                row[key]=dict(time=self.start+first*self.dt,triangles=elem[:8].tolist(),
                              reference_xz=pos[:8].tolist(),count=len(elem))
        return q[:,(0,2,3)],damage,diag[:,1],row


def write_status(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    tmp.replace(path)


def run(args):
    cfg=json.loads((RIM/'config.json').read_text(encoding='utf8'))
    cfg['body'].update(center_x=cfg['geometry']['R'],center_y=0.,speed=args.speed,
                       initial_mode='normal_face')
    cfg['solver'].update(n=args.n,fps=args.fps,cfl=args.cfl,duration=args.duration)
    folder=args.output
    folder.mkdir(parents=True,exist_ok=True)
    fps=args.fps
    frames=round(args.duration*fps)
    assert math.isclose(frames/fps,args.duration)
    start_frame=min(frames,int(math.floor(cfg['body']['front_clearance']*fps/args.speed+1e-10)))
    sim=Slice(cfg,args.n,args.speed,fps,start_frame/fps,args.cfl)
    status=dict(grid=args.n,dx=sim.dx,speed=args.speed,target=args.duration,dt=sim.dt,model='plane strain',
                started=time.time(),status='running')
    q0,d0,l0,r0=sim.observe(0)
    def publish(t,row):
        status.update(t=t,latest=row,wall_seconds=time.time()-status['started'])
        write_status(folder/'status.json',status)
    with h5py.File(folder/'slice.h5','x') as f:
        f.attrs.update(n=args.n,speed=args.speed,dt=sim.dt,free_until=start_frame/fps,dx=sim.dx,
                       config=json.dumps(cfg),energy_unit='J/m',fps=fps,cfl=args.cfl,
                       coordinates='x,z,w',out_of_plane='plane strain, per unit reference thickness')
        f['triangles']=sim.tri[:,:3]
        f['reference_xz']=sim.ref
        series={}
        for name,shape,dtype in [('q',(sim.nn,3),'f4'),('damage',(sim.nt,),'f4'),
                               ('stretch',(sim.nt,),'f4'),('time',(),'f8')]:
            series[name]=f.create_dataset(name,shape=(0,*shape),maxshape=(None,*shape),
                                          chunks=(1,*shape),dtype=dtype)
        worst=0.
        with (folder/'diagnostics.jsonl').open('x',encoding='utf8') as log:
            for frame in range(frames+1):
                t=frame/fps
                bad=0
                if frame<=start_frame:
                    q=q0.copy();q[:,1]+=args.speed*(start_frame/fps-t)
                    damage,stretch,row=d0,l0,r0.copy()
                else:
                    steps,bad=sim.frame()
                    t=sim.start+steps*sim.dt
                    q,damage,stretch,row=sim.observe(steps)
                if not np.isfinite(list(v for v in row.values() if isinstance(v,(float,int)))).all():
                    raise RuntimeError('nonfinite frame diagnostic')
                worst=max(worst,abs(row['energy_error']))
                if abs(row['energy_error'])>cfg['solver']['energy_error_stop']:
                    status.update(status='energy limit',rejected_t=t,rejected_error=row['energy_error'])
                    break
                if frame==0 or t>float(series['time'][-1])+1e-12:
                    for key,value in [('q',q),('damage',damage),('stretch',stretch),('time',t)]:
                        ds=series[key];ds.resize(len(ds)+1,axis=0);ds[-1]=value
                    log.write(json.dumps(dict(time=t,**row))+'\n');log.flush()
                    f.flush()
                    publish(t,row)
                if bad:
                    status.update(status='numerical stop',failure_code=bad)
                    break
            else:
                status['status']='completed'
            status['worst_sampled_energy_error']=worst
            f.attrs['status']=status['status']
            write_status(folder/'status.json',status)
    from preview import export
    export(folder)
    print(json.dumps(status,ensure_ascii=False),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--n',type=int,required=True)
    parser.add_argument('--speed',type=float,required=True)
    parser.add_argument('--duration',type=float,required=True)
    parser.add_argument('--fps',type=int,default=30)
    parser.add_argument('--cfl',type=float,default=.32)
    parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args())
