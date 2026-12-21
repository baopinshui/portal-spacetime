"""Standalone two-sheet embedding preview of actual saved material trajectories."""
import argparse,base64,gzip,json,importlib.util
from pathlib import Path
import h5py,numpy as np

def preview_data(path,max_frames=301,display_n=16):
    path=Path(path)
    with h5py.File(path,'r') as f:
        config=json.loads(f.attrs['config_json']);n=config['solver']['n'];side=n+1;complete=bool(f.attrs.get('complete',False))
        if n%display_n:raise ValueError('The preview grid must divide the simulation grid')
        stride=n//display_n;axis=np.arange(0,n+1,stride);grid=np.stack(np.meshgrid(axis,axis,axis,indexing='ij'),axis=-1).reshape(-1,3)
        ids=grid[:,0]*side*side+grid[:,1]*side+grid[:,2];N=len(ids)
        lookup=np.full(side**3,-1,dtype=np.int32);lookup[ids]=np.arange(N)
        edges=[];fine=[]
        for i,xyz in enumerate(grid):
            for direction in range(3):
                if xyz[direction]==n:continue
                delta=[side*side,side,1][direction];end=int(ids[i]+stride*delta)
                edges.append([i,int(lookup[end])])
                fine.extend([[int(ids[i]+k*delta),int(ids[i]+(k+1)*delta)] for k in range(stride)])
        fine=np.asarray(fine,dtype=np.int64);E=len(edges)
        actual=f['mesh/edges'][:].astype(np.int64);encoded=actual[:,0]*side**3+actual[:,1]
        requested=fine[:,0]*side**3+fine[:,1];fine_id=np.searchsorted(encoded,requested)
        if not np.array_equal(encoded[fine_id],requested):raise ValueError('Preview requested an absent mesh edge')
        mapping=np.full(len(actual),-1,dtype=np.int32);mapping[fine_id]=np.arange(len(fine_id))
        te=f['mesh/te'][:];hits=mapping[te];tet_index,local=np.nonzero(hits>=0);edge_index=hits[tet_index,local]
        tets=f['mesh/tets'][:];node_hits=lookup[tets];node_tet,node_local=np.nonzero(node_hits>=0);node_index=node_hits[node_tet,node_local]
        node_count=np.bincount(node_index,minlength=N)
        del hits,node_hits,te,tets,actual,encoded,mapping
        tr=f['trajectory'];count=min(int(f.attrs['last_frame'])+1,len(tr['time']))
        selected=np.unique(np.rint(np.linspace(0,count-1,min(count,max_frames))).astype(int))
        positions=[];colors=[];strengths=[];times=[]
        def append_state(q,damage,t):
            support=np.zeros(len(fine_id));np.maximum.at(support,edge_index,1-damage[tet_index])
            coarse_support=support.reshape(E,stride).min(axis=1)
            node_damage=np.bincount(node_index,weights=damage[node_tet],minlength=N)/node_count
            positions.append(q[ids].astype('<f4'));colors.append(np.rint(np.clip(node_damage,0,1)*255).astype('u1'))
            strengths.append(np.ceil(np.clip(coarse_support,0,1)*255).astype('u1'));times.append(float(t))
        for frame in selected:append_state(tr['q'][frame],tr['fields'][frame,:,0].astype(np.float64),tr['time'][frame])
        if 'final' in f and float(f['final'].attrs['time'])>times[-1]+1e-12:
            append_state(f['final/q'][:],f['final/state'][:,10],f['final'].attrs['time'])
        raw=np.stack(positions).tobytes()+np.stack(colors).tobytes()+np.stack(strengths).tobytes()
        summary=json.loads(f.attrs.get('summary_json','{}'))
        if not summary:summary=dict(status='paused',t=times[-1])
        data=dict(target_wave_speed=config.get('experiment',{}).get('target_longitudinal_speed_m_s'),label=config.get('experiment',{}).get('label','门框介质'),geometry=config['geometry'],body=config['body'],
            material=config['materials'][f.attrs['material']],solver_n=n,display_n=display_n,nodes=N,edges=edges,
            times=times,summary=summary,raw_bytes=len(raw),source=str(path),
            binary=base64.b64encode(gzip.compress(raw,compresslevel=6)).decode('ascii'))
    return data,complete

def export(path,destination,max_frames=301,display_n=16):
    path=Path(path);destination=Path(destination)
    data,complete=preview_data(path,max_frames,display_n)
    times=data['times'];N=data['nodes'];E=len(data['edges']);summary=data['summary']
    template=Path(__file__).with_name('preview-template.html').read_text(encoding='utf8')
    template=template.replace('__TITLE__','慢波速 · 门框碰撞预览').replace('__HEADING__','慢波速 · 门外径向撞向门框').replace('__SELECTOR__','').replace('__VIEWER_LINK__','<div class="sub"><a href="../portal_realtime_v3_3.html">在 v3.3 中查看</a>：打开后点击“载入场景文件夹”，选择 D:\\传送门\\examples\\material-results\\slow-rim-exterior。该视图显示真实外表面和断面，并沿传送门光路求交。</div>')
    html=template.replace('__DATA__',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</',r'<\/'))
    destination.parent.mkdir(parents=True,exist_ok=True);temporary=destination.with_suffix('.tmp')
    temporary.write_text(html,encoding='utf8');temporary.replace(destination)
    report=dict(html=str(destination),bytes=destination.stat().st_size,frames=len(times),nodes=N,edges=E,
        first_time=times[0],last_time=times[-1],source_status=summary['status'])
    # Imported by the already-running worker only after run.py returns. This
    # adds display export without touching or restarting the solver process.
    if complete and data['target_wave_speed']==.75:
        hook=Path(__file__).resolve().parents[3]/'material-view'/'finalize.py'
        spec=importlib.util.spec_from_file_location('material_finalize',hook);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        report['material_display']=module.finish(path,destination)
    destination.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('input',type=Path);parser.add_argument('output',type=Path)
    parser.add_argument('--max-frames',type=int,default=301);args=parser.parse_args()
    print(json.dumps(export(args.input,args.output,args.max_frames),ensure_ascii=False))
