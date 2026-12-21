"""Export committed rim-solver states to v3.3 display packets; never run a solver.

Only faces adjoining void/failed tetrahedra are emitted. Each interval uses the
topology at its LEFT saved state, never interpolates connectivity, and includes
every saved state at which the failed-element set changes. Spatial interpolation
is piecewise linear in each atlas, with analytic coordinate conversion at nodes.
"""
from pathlib import Path
import argparse, gzip, hashlib, json, struct, time
import numpy as np
import h5py
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fragments import fragments, centers as fragment_centers, sphere_records

METRIC = 'symmetric-new-static-isometric-embedding'
FACE = np.array([[1,2,3],[0,3,2],[0,1,3],[0,2,1]])

def adjacency(tets):
    """One sorted face table; pair IDs are independent of changing damage."""
    faces=tets[:,FACE].reshape(-1,3)
    ordered=np.sort(faces,axis=1).astype(np.uint64)
    bits=int(int(tets.max()).bit_length())
    if 3*bits>63:raise ValueError('Mesh too large for exact face keys')
    keys=ordered[:,0]|(ordered[:,1]<<np.uint64(bits))|(ordered[:,2]<<np.uint64(2*bits))
    order=np.argsort(keys,kind='stable');k=keys[order]
    starts=np.r_[0,np.flatnonzero(k[1:]!=k[:-1])+1];counts=np.diff(np.r_[starts,len(k)])
    if np.any(counts>2):raise ValueError('Non-manifold tetrahedron mesh')
    owner=order[starts];other=np.where(counts==2,order[np.minimum(starts+1,len(order)-1)],-1)
    return faces,owner,other

def boundary(table,active):
    faces,a,b=table;left=active[a//4];right=np.zeros(len(b),bool)
    valid=b>=0;right[valid]=active[b[valid]//4]
    use=left^right;chosen=np.where(left[use],a[use],b[use])
    return faces[chosen],chosen//4

def intrinsic(q,g):
    r=np.hypot(q[...,0],q[...,1]);dr=r-g['R'];d=np.hypot(np.maximum(dr,0),q[...,2])
    L=np.pi*g['h']/2
    s=np.where(d<g['a'],g['h']*np.arctan2(q[...,3],g['a']-d),np.sign(q[...,3])*(L+d-g['a']))
    b=np.where(np.abs(s)<L,g['a']-g['h']*np.cos(s/g['h']),g['a']+np.abs(s)-L)
    theta=np.arctan2(q[...,2],np.maximum(dr,0))
    # Smooth chart continuation over the face/rim seam, used only for clipping
    # a straddling triangle. Its exterior portion is never accepted as a hit.
    theta=np.where(dr<0,np.where(q[...,2]>=0,1,-1)*(np.pi/2-dr/b),theta)
    return s,theta,np.arctan2(q[...,1],q[...,0]),dr

def atlas_records(q0,q1,tri,ref,field0,field1,owner,g,t0,t1,centers):
    """Six vertices per triangle-time prism, with per-vertex clipping labels."""
    Q=np.concatenate([q0[tri],q1[tri]],axis=1)
    s,theta,phi,dr=intrinsic(Q,g);L=np.pi*g['h']/2
    # Reflected X at mouth 1 is the preserve-handedness gluing convention.
    labels=np.stack([s,Q[...,2],dr,np.zeros_like(s)],axis=-1)
    material=np.concatenate([ref[tri],ref[tri]],axis=1)
    strain=np.repeat(np.stack([field0[owner,2]-1,field1[owner,2]-1],axis=1),3,axis=1)
    attr=np.concatenate([material,strain[...,None]],axis=-1)
    fields=np.zeros_like(labels)
    fields[...,0]=np.repeat(np.stack([field0[owner,0],field1[owner,0]],axis=1),3,axis=1)
    fields[...,1]=np.repeat(np.stack([field0[owner,3],field1[owner,3]],axis=1),3,axis=1)
    times=np.broadcast_to(np.array([t0]*3+[t1]*3),(len(tri),6))
    out=[]
    for chart in range(5):
        if chart==0:mask=np.min(s,axis=1)<=-L
        elif chart==1:mask=np.max(s,axis=1)>=L
        elif chart==2:mask=(np.min(np.abs(s),axis=1)<=L)|(np.min(s,axis=1)*np.max(s,axis=1)<=0);mask&=(np.max(Q[...,2],axis=1)>=0)&(np.min(dr,axis=1)<=0)
        elif chart==3:mask=((np.min(np.abs(s),axis=1)<=L)|(np.min(s,axis=1)*np.max(s,axis=1)<=0))&(np.min(Q[...,2],axis=1)<=0)&(np.min(dr,axis=1)<=0)
        else:mask=((np.min(np.abs(s),axis=1)<=L)|(np.min(s,axis=1)*np.max(s,axis=1)<=0))&(np.max(dr,axis=1)>=0)
        if not np.any(mask):continue
        if chart<2:
            pos=Q[mask,:,:3].copy();pos[:,:,0]*=(-1 if chart==1 else 1);pos+=np.array(centers[chart])
        elif chart<4:pos=np.stack([Q[...,0],Q[...,1],s],axis=-1)[mask]
        else:
            pp=phi[mask];base=pp[:,0:1];pp=base+(pp-base+np.pi)%(2*np.pi)-np.pi
            pos=np.stack([s[mask],theta[mask],pp],axis=-1)
        p=np.concatenate([pos,times[mask,:,None]],axis=-1)
        record=(p,labels[mask],attr[mask],fields[mask],np.full(len(p),chart,np.int32))
        out.append(record)
        if chart==4:
            for shift,wrapped in [(2*np.pi,np.min(pos[:,:,2],axis=1)<-np.pi),(-2*np.pi,np.max(pos[:,:,2],axis=1)>np.pi)]:
                if np.any(wrapped):
                    duplicate=[v[wrapped].copy() for v in record];duplicate[0][:,:,2]+=shift;out.append(tuple(duplicate))
    if not out:return [np.empty((0,6,4),np.float32) for _ in range(4)]+[np.empty(0,np.int32)]
    return [np.concatenate([part[i] for part in out]) for i in range(5)]

def hierarchy(position,charts,leaf_size=8):
    """Preorder stackless BVH, separate chart roots, no runtime rebuilding."""
    low=position.min(axis=1);high=position.max(axis=1)
    # Outward roundoff padding encloses the stored float32 vertices exactly.
    low=np.nextafter(low.astype('f4'),np.float32(-np.inf));high=np.nextafter(high.astype('f4'),np.float32(np.inf))
    nodes=[];order=[];roots=[]
    def build(ids):
        at=len(nodes);nodes.append(None);lo=low[ids].min(axis=0);hi=high[ids].max(axis=0)
        if len(ids)<=leaf_size:
            begin=len(order);order.extend(ids.tolist());count=len(ids)
        else:
            center=(low[ids,:3]+high[ids,:3])*.5;axis=np.ptp(center,axis=0).argmax();mid=len(ids)//2
            ix=np.argpartition(center[:,axis],mid);build(ids[ix[:mid]]);build(ids[ix[mid:]])
            begin=0;count=0
        nodes[at]=np.r_[lo,hi,[begin,count,len(nodes),0]];return at
    for chart in range(5):
        ids=np.flatnonzero(charts==chart);roots.append(build(ids) if len(ids) else -1)
    return np.asarray(nodes,dtype='f4').reshape(-1,12),np.asarray(order,np.int32),roots

def write_packet(path,arrays,meta):
    offset=0;blocks=[];spec={}
    for name,value in arrays.items():
        value=np.ascontiguousarray(value,dtype='<i4' if value.dtype.kind in 'iu' else '<f4');blob=value.tobytes()
        spec[name]=dict(offset=offset,bytes=len(blob),dtype=str(value.dtype),shape=list(value.shape));offset+=len(blob);blocks.append(blob)
    header=json.dumps(dict(meta,arrays=spec),separators=(',',':'),ensure_ascii=False).encode('utf8');header+=b' '*((-len(header))%4)
    temporary=path.with_suffix(path.suffix+'.partial')
    with gzip.open(temporary,'wb',compresslevel=2) as f:f.write(b'PMATLAS1'+struct.pack('<I',len(header))+header);[f.write(b) for b in blocks]
    temporary.replace(path)
    return dict(file=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),**{k:meta[k] for k in ['start','end','roots','prisms']})

def export(source,out,stride=6,max_frames=None,allow_checkpoint=False):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);started=time.time()
    with h5py.File(source,'r') as f:
        c=json.loads(f.attrs['config_json']);g=c['geometry'];name=f.attrs['material']
        if c['metric']!=METRIC or not g.get('static') or g['gluing']!='preserve' or g['twist']!=0:raise ValueError('Exporter requires the current static metric and preserve gluing')
        if not f.attrs['complete'] and not allow_checkpoint:raise ValueError('Wait for solver completion; an open trajectory is not a committed result')
        n=int(f.attrs['last_frame'])+1;tr=f['trajectory']
        if max_frames:n=min(n,(max_frames-1)*stride+1)
        times=tr['time'][:n]
        if n<2:raise ValueError('Need two saved states')
        # Monotone damage: a count change identifies every newly broken set.
        selected=set(range(0,n,max(1,stride)))|{n-1};last=None
        for i in range(n):
            dead=int(np.count_nonzero(tr['fields'][i,:,0]>=1))
            if last is not None and dead<last:raise ValueError('Damage is not monotone; cannot infer topology events from failed counts')
            if last is not None and dead!=last:selected.update((i-1,i))
            last=dead
        selected=sorted(selected)
        if max_frames:selected=selected[:max_frames]
        tets=f['mesh/tets'][:];ref=f['mesh/reference'][:];mass=f['mesh/mass'][:]
        table=adjacency(tets);centers=[[-6.,0.,0.],[0.,0.,0.]]
        mouths=[dict(center=x,velocity=[0,0,0],basis=[[1,0,0],[0,1,0],[0,0,1]],clock=0) for x in centers]
        mouths[0]['gluing']=dict(handedness='preserve',twist=0)
        physics=dict(metric='portal-symmetric-new',c=c['units']['c'],params={k:g[k] for k in ['R','a','h']},mouths=mouths)
        manifest=dict(schema='portal-material-atlas-1',physics=physics,c=c['units']['c'],**{k:g[k] for k in ['R','a','h']},pair=0,
            kind=c.get('experiment',{}).get('label',name+' · '+c['body']['initial_mode']),matter='solid',source=str(Path(source).resolve()),
            material=c['materials'][name],samples=[],packets=[],start=float(times[selected[0]]),end=float(times[selected[-1]]),
            topology='left-sample active tet boundary; all saved damage transitions included',
            interpolation='piecewise-linear surface worldtube in finite atlas; cubic interpolated geodesic intersection',
            units={'length':'m','time':'s','stress':'Pa'},maxStress=0.,maxStrain=0.,stressUnit='Pa',
            termination=f.attrs.get('termination','checkpoint'),complete=bool(f.attrs['complete']))
        worldlo=np.full(3,np.inf);worldhi=-worldlo
        def sample(i):return float(times[i]),tr['q'][i],tr['fields'][i]
        states=[(i,None) for i in selected]
        if 'final' in f and not max_frames:
            final=f['final'];lasttime=float(final.attrs['time'])
            if lasttime>times[selected[-1]]+1e-12:
                state=final['state'][:];fields=np.stack([state[:,10],state[:,9],tr['fields'][selected[-1],:,2],tr['fields'][selected[-1],:,3]],axis=1)
                # Exact terminal q/damage; stresses are explicitly labelled as
                # last diagnostic sample because final state has no diag field.
                states.append((-1,(lasttime,final['q'][:],fields)));manifest['terminalFields']='damage exact; stress/stretch from last stored diagnostics'
                manifest['end']=lasttime
        first=states[0];t0,q0,f0=sample(first[0]);manifest['samples'].append(t0)
        mean_volume=float(mass.sum()/c['materials'][name]['rho']/len(mass))
        end_active=tr['fields'][selected[-1],:,0]<1
        attached=np.zeros(len(mass),bool);attached[tets[end_active]]=True
        fragment_stride=max(1,int(np.ceil(len(mass)/4096))) if np.count_nonzero(~attached)>4096 else 1
        particle_counts=[];max_groups=0;max_spheres=0
        for index,(frame,custom) in enumerate(states[1:]):
            t1,q1,f1=custom if custom else sample(frame)
            active=f0[:,0]<1
            if index==0 or not np.array_equal(active,previous_active):
                parts=fragments(tets,active,mass,fragment_stride)
                previous_active=active
            small,ids,group,counts,weights,free=parts
            tri,owner=boundary(table,active)
            keep=~small[tri[:,0]];tri=tri[keep];owner=owner[keep]
            records=atlas_records(q0,q1,tri,ref,f0,f1,owner,g,t0,t1,centers)
            particle_counts.append(free)
            groups=int(np.count_nonzero(counts>1));max_groups=max(max_groups,groups);max_spheres=max(max_spheres,len(counts))
            if len(ids):
                radius=np.cbrt(3*counts*mean_volume/(4*np.pi))
                chunks=sphere_records(fragment_centers(q0,ids,group,weights),fragment_centers(q1,ids,group,weights),radius,g,t0,t1,centers,atlas_records)
                records=[np.concatenate(parts) for parts in zip(records,*chunks)]
            tree,order,roots=hierarchy(records[0],records[4])
            arrays={key:records[i][order] for i,key in enumerate(['position','labels','material','fields'])}
            arrays['tree']=tree;arrays['charts']=records[4][order]
            external=records[0][records[4]<2,:,:3]
            if len(external):worldlo=np.minimum(worldlo,external.min(axis=(0,1)));worldhi=np.maximum(worldhi,external.max(axis=(0,1)))
            meta=dict(start=t0,end=t1,roots=roots,prisms=len(order),faces=len(tri),freeMassNodes=free,displaySpheres=len(counts),smallClusters=groups)
            packet=write_packet(out/f'interval-{index:05d}.atlas.gz',arrays,meta);manifest['packets'].append(packet);manifest['samples'].append(t1)
            manifest['maxStress']=max(manifest['maxStress'],float(f0[:,3].max()),float(f1[:,3].max()))
            manifest['maxStrain']=max(manifest['maxStrain'],float(np.abs(f0[:,2]-1).max()),float(np.abs(f1[:,2]-1).max()))
            (out/'export-progress.json').write_text(json.dumps(dict(status='exporting',interval=index+1,total=len(states)-1,time=t1,elapsed=time.time()-started)),encoding='utf8')
            print(f'{index+1}/{len(states)-1} t={t1:.6f} faces={len(tri)} packet={packet["bytes"]/1e6:.1f} MB',flush=True)
            t0,q0,f0=t1,q1,f1
        if not np.isfinite(worldlo).all():worldlo=np.min(centers,axis=0)-g['R'];worldhi=np.max(centers,axis=0)+g['R']
        manifest['worldBounds']=[worldlo.tolist(),worldhi.tolist()];manifest['maxFreeMassNodes']=max(particle_counts,default=0)
        manifest.update(maxDisplayedSpheres=max_spheres,maxSmallClusters=max_groups,fragmentModel='volume-spheres-1',meanNodeVolume=mean_volume,fragmentNodeLimit=8,isolatedNodeStride=fragment_stride,particleDisplay='One volume-equivalent sphere per displayed component; stress and strain display at zero.')
        manifest['bytes']=sum(p['bytes'] for p in manifest['packets']);manifest['elapsed']=time.time()-started
        target=out/'result.material.json';target.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
        scene=dict(version='disc-portal-unified-3.13.0',params=physics['params'],mouths=mouths,objects=[],settings=dict(lightSpeed=physics['c'],timeScale=0,rayMode=0,rayMix=0,budget=512,step=.1,transferEnabled=False),
            camera=dict(state=dict(chart=0,q=[-g['R']-1.1,1.1,3]),forward=[1.1,-1.1,-3],up=[0,1,0],coordinateTime=min(manifest['end'],manifest['start']+1e-5)*physics['c'],properTime=0,mode='static'),elasticResult=dict(asset=target.name,color=0))
        (out/'scene.json').write_text(json.dumps(scene,ensure_ascii=False,indent=2),encoding='utf8')
        (out/'export-progress.json').write_text(json.dumps(dict(status='complete',interval=len(states)-1,total=len(states)-1,time=manifest['end'],elapsed=time.time()-started)),encoding='utf8')
        return manifest

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--stride',type=int,default=6);ap.add_argument('--max-frames',type=int);ap.add_argument('--allow-checkpoint',action='store_true')
    a=ap.parse_args();export(a.source,a.output,a.stride,a.max_frames,a.allow_checkpoint)
