"""Preflight and synchronized evolution of the fixed two-mouth atlas.

Without --output no state is advanced. Relative paths to an immutable
anchor keep all saved steps portable as one directory tree.
"""
import argparse
import json
from pathlib import Path
import shutil
from time import monotonic
from concurrent.futures import ThreadPoolExecutor
import numpy as np
if __package__:
    from . import impact_stationary as st
else:
    import impact_stationary as st


def _arrays(run):
    for i,pair in enumerate(run.states):
        for k,v in zip(('u','w'),pair):yield k+str(i),v
    if getattr(run,'amr',None) is not None:yield from run.amr.arrays()
    name='ring_X' if getattr(run,'whole',False) else 'ring_D'
    for k,v in zip((name,'ring_P','ring_e'),run.rim):yield k,v
    for i,child in enumerate(run.children):
        for k,v in zip(st.matter.State._fields,child):yield 'patch'+str(i)+'_'+k,v


def _write(path,obj):
    with path.open('x',encoding='utf-8') as f:json.dump(obj,f,allow_nan=False,indent=2)


def anchor(run,root):
    path=Path(root)/'anchor'
    if getattr(run,'whole',False):
        path.mkdir()
        _write(path/'manifest.json',dict(version=17,whole=True,config=run.config))
    else:run.origin.save(path)


def _snapshot(run,directory,copy=False):
    root=Path(directory)
    if not (root/'anchor/manifest.json').is_file():raise ValueError('missing anchor')
    folder=root/f'state_{run.steps:09d}'
    full=getattr(run,'whole',False)
    meta=dict(version=17,flow=run.flow,s=run.s,anchor=run.frame.s0,
              steps=run.steps,memory=run.memory,whole=full)
    if full:
        # A support which grew in the past may include cells no longer
        # sampled. Keep the same groups of donors and summation order.
        meta['support']=np.flatnonzero(run.graph.deep).tolist()
        window=getattr(run.particles,'window',None)
        if window is not None:meta['material_window']=window.manifest()
        if run.amr is not None:meta['layout']=run.amr.layout()
        if __package__:from .impact_stationary_envelope import crossing_depth
        else:from impact_stationary_envelope import crossing_depth
        meta['all_surface_depth']=[float(crossing_depth(run.solid,x)) for x in run.rim.X]
    # Serialize mutable contact history on the solver thread.
    manifest=json.dumps(meta,allow_nan=False,indent=2)
    arrays={k:(v.copy() if copy else v) for k,v in _arrays(run)}
    return folder,manifest,arrays


def _publish(folder,manifest,arrays):
    # Only a complete archive is visible to readers scanning state_*.
    tmp=folder.with_name('.'+folder.name+'.partial')
    if folder.exists():raise FileExistsError(folder)
    tmp.mkdir(exist_ok=False)
    with (tmp/'fields.npz').open('xb') as f:np.savez_compressed(f,**arrays)
    (tmp/'manifest.json').write_text(manifest,encoding='utf8')
    tmp.rename(folder)
    return folder


def save(run,directory):
    return _publish(*_snapshot(run,directory))


class _Writer:
    """One private snapshot at a time, with backpressure and error propagation."""
    def __init__(self):
        self.pool=ThreadPoolExecutor(max_workers=1)
        self.pending=None

    def sync(self):
        if self.pending is not None:
            task,self.pending=self.pending,None
            task.result()

    def submit(self,run,root):
        self.sync()
        self.pending=self.pool.submit(_publish,*_snapshot(run,root,copy=True))

    def __enter__(self):return self

    def __exit__(self,*args):
        try:self.sync()
        finally:self.pool.shutdown(wait=True)


def load(path,flow=None):
    path=Path(path)
    meta=json.loads((path/'manifest.json').read_text(encoding='utf8'))
    if meta['version']!=17:
        return st.Evolution(st.cs.Bundle.load(path),flow=flow or 'transport')
    if flow and flow!=meta['flow']:raise ValueError('restart must preserve the chart')
    root=path.parent/'anchor'
    whole=meta.get('whole',False)
    if whole:
        if __package__:from .impact_stationary_full import Full
        else:from impact_stationary_full import Full
        config=json.loads((root/'manifest.json').read_text(encoding='utf8'))
        if not (config.get('whole') and meta['flow']=='transport'):raise ValueError('wrong anchor')
        options=config['config']
        # The two isolated late-time probes saved their exact operators
        # by name before the switch was available from the CLI.
        if 'diagnostic_only' in options:
            tag=options.pop('diagnostic_only')
            factors={'rate-only exterior at step 240':0.,'2x fourth-order exterior at step 240':2.}
            if tag not in factors or meta['steps']<240:
                raise ValueError('unknown experimental operator')
            options.update(exterior_fourth_start=0.,exterior_fourth=factors[tag])
        for key in ('corners','single_bank','compact','aligned','matched'):options.setdefault(key,False)
        options.setdefault('angular',1)
        options.setdefault('inertial',0.)
        options.setdefault('subcycles',1)
        options.setdefault('strain',False)
        run=Full(**options)
        if 'support' in meta:
            graph=run.graph
            deep=np.zeros_like(graph.deep)
            deep.flat[meta['support']]=True
            if np.any((graph.active[0]|graph.targets[0])&deep) or (graph.deep&~deep).any():
                raise ValueError('invalid material support in checkpoint')
            if not np.array_equal(graph.deep,deep):
                ops=graph._extension(deep)
                st.sg.topology.check_rows(graph,deep,ops)
                graph.deep,graph.inset=deep,ops
                if run.particles is not graph:run.particles._refresh()
        if 'material_window' in meta:run.particles.extend(**meta['material_window'])
        if run.amr is not None:run.amr.restore(meta['layout'])
        b=run.origin
    else:
        b=st.cs.Bundle.load(root)
        run=st.Evolution(b,flow=meta['flow'])
    if not (meta['anchor']==b.grid.s<=meta['s']<np.inf and type(meta['steps']) is int
            and meta['steps']>=0 and (meta['steps']==0)==(meta['s']==b.grid.s)):
        raise ValueError('inconsistent checkpoint time')
    with np.load(path/'fields.npz',allow_pickle=False) as file:
        if set(file.files)!=set(dict(_arrays(run))):raise ValueError('incomplete stationary state')
        for k,v in _arrays(run):
            a=file[k]
            if a.shape!=v.shape or a.dtype!=v.dtype or not np.isfinite(a).all():
                raise ValueError('invalid field '+k)
            v[...]=a
    run.steps=meta['steps']
    run.s=meta['s']
    if len(meta['memory'])!=len(run.memory):raise ValueError('missing contact history')
    run.memory=meta['memory']
    run.verify()
    return run


def plan(run,until,ds,output):
    if not run.s<until<np.inf or not 0.<ds<np.inf:raise ValueError('finite future horizon and step required')
    raw=sum(a.nbytes for k,a in _arrays(run) if not k.startswith('fine_'))
    extra=0
    if getattr(run,'amr',None) is not None:
        # Each fine patch stores two 4x4 doubles per node. Include the
        # two-cell ghost zone, even before the first adaptation.
        extra=run.amr.budget*(13**3+2*17**3)*2*16*8
    raw+=extra
    base=Path(output).resolve()
    while not base.exists():
        if base==base.parent:raise OSError('output volume unavailable')
        base=base.parent
    free=shutil.disk_usage(base).free
    whole=getattr(run,'whole',False)
    return dict(whole=whole,config=run.config if whole else None,current=run.verify(),transfer=run.audit,flow=run.flow,until=until,
                requested_max_ds=ds,minimum_steps=int(np.ceil((until-run.s)/ds)),
                stationary_atlas=True,elapsed_horizon_verified=False,coverage=run.coverage if whole else run.parent.coverage,
                raw_snapshot_bytes=raw,refinement_allowance_bytes=extra,disk_free_bytes=free,
                raw_snapshot_capacity=free//raw)


def launch(run,until,ds,cfl,steps,out,checkpoint=0,*,observer=None):
    if not (type(steps) is int and steps>0 and 0.<cfl<.35 and checkpoint>=0):
        raise ValueError('need positive step budget and valid CFL')
    root=Path(out)
    p=plan(run,until,ds,root)
    if p['raw_snapshot_capacity']<1:raise OSError('not enough space for a full uncompressed state')
    root.mkdir(parents=True,exist_ok=False)
    anchor(run,root)
    _write(root/'plan.json',dict(p,cfl=cfl,steps=steps,checkpoint=checkpoint))
    with _Writer() as writer,(root/'steps.jsonl').open('x',encoding='utf-8') as f:
        if checkpoint:writer.submit(run,root)
        for count in range(1,steps+1):
            before=monotonic()
            try:
                row=run.advance(min(ds,until-run.s),cfl=cfl)
            except (ArithmeticError,ValueError) as error:
                # No retry or interpolation of a failed state. The coupled
                # integrators commit only at a synchronized endpoint.
                _write(root/'stopped.json',dict(step=run.steps,s=run.s,reason=str(error)))
                writer.sync()
                if count>1 and not (root/f'state_{run.steps:09d}').exists():save(run,root)
                raise
            row['seconds']=monotonic()-before
            f.write(json.dumps(row,allow_nan=False)+'\n')
            f.flush()
            if observer is not None:observer(run,row)
            print(run.steps,run.s,row['ds'],row['seconds'],
                  [sum(x['events']) for x in row['material']],flush=True)
            if count==steps or run.s>=until or (checkpoint and count%checkpoint==0):
                writer.submit(run,root)
            if run.s>=until:break
    return run


def main():
    p=argparse.ArgumentParser(description=__doc__)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument('--resume',type=Path)
    source.add_argument('--whole',action='store_true',help='uncut rim from unperturbed first contact')
    p.add_argument('--joint',action='store_true',help='coupled time-stepping contact on the whole rim, retained on restart')
    p.add_argument('--resolution',type=int)
    p.add_argument('--azimuth',type=int)
    p.add_argument('--nodes',type=int)
    p.add_argument('--guard',type=int,help='collar margin in cells on each side')
    p.add_argument('--blocks',type=int,help='maximum 2:1 blocks per Cartesian chart')
    p.add_argument('--regrid',type=int,help='synchronized steps between patch selections')
    p.add_argument('--inertial',type=float,help='width of the outer inertial transition')
    p.add_argument('--strain',action=argparse.BooleanOptionalAction,default=None,help='use the fixed orthonormal collar frame for GH dissipation')
    p.add_argument('--subcycles',type=int,help='initial material CFL steps per metric step')
    p.add_argument('--face-start',type=float,help='enable exterior characteristic dissipation after this common time')
    p.add_argument('--exterior-fourth-start',type=float,help='double the exterior fourth-order term after this common time')
    p.add_argument('--exterior-max-start',type=float,help='use the faster cone on each common exterior face from this time')
    p.add_argument('--collar-start',type=float,help='enable collar characteristic dissipation after this common time')
    p.add_argument('--collar-faces',action=argparse.BooleanOptionalAction,default=None,help='vary collar dissipation with the characteristic speed')
    p.add_argument('--local-faces',action=argparse.BooleanOptionalAction,default=None,help='vary exterior face dissipation with the characteristic speed')
    p.add_argument('--exterior-viscosity',type=float,help='separate dimensionless GH dissipation for the common Cartesian exterior')
    p.add_argument('--viscosity',type=float,help='dimensionless numerical dissipation in GH equations')
    p.add_argument('--angular',type=int,help='0 integrates angular support exactly, 1 uses point coupling, other odd values use midpoint quadrature')
    p.add_argument('--grading',type=float)
    p.add_argument('--heat-rate',type=float)
    p.add_argument('--heat-length',type=float)
    p.add_argument('--disk',type=Path,default=Path('.'),help='preflight storage volume')
    p.add_argument('--output',type=Path)
    p.add_argument('--until',required=True,type=float)
    p.add_argument('--flow',choices=('normal','transport'))
    p.add_argument('--steps',type=int)
    p.add_argument('--checkpoint',type=int,default=0)
    p.add_argument('--ds',type=float)
    p.add_argument('--cfl',type=float)
    a=p.parse_args()
    if a.output is not None and (not a.steps or a.steps<1 or a.output.exists()):
        p.error('need a new destination and a positive step limit')
    options={k:getattr(a,k) for k in ('resolution','azimuth','nodes','guard','angular','subcycles','viscosity','inertial','blocks','regrid','strain','grading','heat_rate','heat_length','exterior_viscosity','local_faces','collar_faces','face_start','collar_start','exterior_max_start','exterior_fourth_start')
             if getattr(a,k) is not None}
    if a.whole:
        if a.flow=='normal':p.error('the whole rim uses the transport flow')
        if __package__:from .impact_stationary_full import Full
        else:from impact_stationary_full import Full
        run=Full(**options)
    else:
        enable=[i for i,k in ((3,'local_faces'),(0,'collar_faces')) if options.get(k)]
        for key in ('local_faces','collar_faces'):
            if options.get(key):options.pop(key)
        if options:p.error('only enabling characteristic dissipation is permitted during restart')
        run=load(a.resume,a.flow)
        if enable and not getattr(run,'whole',False):p.error('characteristic faces require a whole-rim restart')
        for i in enable:run.enable_faces(i)
    whole=getattr(run,'whole',False)
    if a.joint:
        if not whole or not run.config.get('corners'):p.error('joint contact needs a trilinear whole rim')
        run.enable_joint()
    if a.ds is None:a.ds=.005 if whole else 3.e-5
    if a.cfl is None:a.cfl=.29 if whole else .1
    if not 0.<a.cfl<.35:p.error('CFL must be positive and below .35')
    if a.output is None:
        pre=plan(run,a.until,a.ds,a.disk)
        print(json.dumps(dict(pre,cfl=a.cfl),indent=2,allow_nan=False))
    else:launch(run,a.until,a.ds,a.cfl,a.steps,a.output,a.checkpoint)


if __name__=='__main__':main()

