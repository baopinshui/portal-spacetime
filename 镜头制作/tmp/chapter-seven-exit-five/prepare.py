from copy import deepcopy
from pathlib import Path
import gzip,json,os,struct,sys
import numpy as np
w=Path(__file__).resolve().parent
root=w.parents[1]
engine=root/'elastic-view'
prev=w.parent/'chapter-seven-center-split'
def get(p):return json.loads(p.read_text('utf-8-sig'))
def put(p,v):p.write_text(json.dumps(v,separators=(',',':')),'utf8')
def unit(v):return v/np.linalg.norm(v)
def link(src,dest):
    if not dest.exists():os.link(src,dest)
    assert os.path.samefile(src,dest)

geom=get(engine/'newmetric-rel_exit/render.json')['geometry']
data=get(root/'rebuild-11/highres/production/rel_center/diagnostics.json')
ref=min(data,key=lambda v:abs(v['t']-5))
vel=unit(np.array(ref['center_velocity'])*[1,0,-1])
centre=np.array(ref['center'])*[1,1,-1]+[geom['exitX'],0,0]
eye=centre+vel*(.48-centre[2])/vel[2]
eye[1]=3.85
pitch=np.deg2rad(76)
forward=vel*np.cos(pitch)+np.array([0,-np.sin(pitch),0])
right=unit(np.cross(forward,[0,1,0]))
basis=np.stack([right,np.cross(right,forward),forward])
leftsrc=engine/'newmetric-rel_exit'
old_left=get(leftsrc/'frames.json')
delay=(np.linalg.norm(eye-[geom['exitX'],0,0])-np.linalg.norm([-0.,1.1,6]))
start_idx=150+round(60*delay)
epoch0=old_left[start_idx]['camera']['coordinateTime']
def exit_event():
    with gzip.open(root/'examples/extended-results/rel_center.psolid.gz','rb') as f:
        n=struct.unpack_from('<I',f.read(12),8)[0]
        m=json.loads(f.read(n));a=m['arrays']['qstrain'];_,verts,stride=a['shape']
        before=None; seen=np.zeros(verts,bool); arrivals=[]
        f.seek(12+n+a['offset'])
        for j in range(round((3-m['start'])/m['dt'])+1):
            q=np.frombuffer(f.read(verts*stride*4),np.float32).reshape(verts,stride)[:,:3].astype(float)
            if before is not None:
                ix=(~seen)&(before[:,2] > -m['L'])&(q[:,2]<=-m['L'])
                if np.any(ix):
                    ratio=(-m['L']-before[ix,2])/(q[ix,2]-before[ix,2])
                    pt=before[ix]+ratio[:,None]*(q[ix]-before[ix])
                    pt[:,0]+=geom['exitX'];pt[:,2]=m['a']
                    t=m['start']+(j-1+ratio)*m['dt']
                    arrivals.extend(t+np.linalg.norm(pt-eye,axis=1)/m['c'])
                    seen[ix]=True
            before=q
            if seen.all():break
    assert seen.all()
    return min(arrivals),max(arrivals)
first,last=exit_event()
exit_frame=int(np.ceil((last-epoch0)*60))
count=exit_frame+300
timing={'leftStart':start_idx,'firstVisible':int(np.ceil((first-epoch0)*60)),'clear':exit_frame,'frames':count,'firstEpoch':epoch0,'clearEpoch':last,'eye':eye.tolist(),'forward':forward.tolist()}
put(w/'timing.json',timing)
print(timing,flush=True)

def make_left():
    dest=w/'view_exit';dest.mkdir(exist_ok=True)
    config=get(leftsrc/'render.json')
    config['incomingIsometry']=get(engine/'newmetric-00_rel_center_overview/render.json')['incomingIsometry']
    rows=old_left[start_idx:start_idx+count]
    assert len(rows)==count
    e=np.column_stack([np.zeros(3),basis])
    for row in rows:
        cam=row['camera'];cam.update(mode='static',E=e.tolist());cam['state']['q']=eye.tolist()
        u=row['uniforms']
        for k,value in zip(['uCamQ','uCamRight','uCamUp','uCamForward'],[eye,*e]):u[k]['args']=[value.tolist()]
        u['uCamRest']['args']=[False,basis.flatten().tolist()]
        u['uTanHalfFov']['args']=[np.tan(np.deg2rad(104.)/2)]
        u['uFogDistance']['args']=[0]
    prepare_files(dest,leftsrc,config,rows)

def prepare_files(dest,src,config,rows):
    rows[0]['textures']=[t for t in config['textures'] if t['unit']!=0]+[t for t in rows[0]['textures'] if t['unit']==0]
    config['uniforms']=rows[0]['uniforms']
    names={t['file'] for t in config['textures']+config['cutTextures']}
    names.update(t['file'] for row in rows for t in row['textures'])
    for name in names|{'solid.frag'}:
        if not (dest/name).exists():link(src/name,dest/name)
    put(dest/'render.json',config);put(dest/'frames.json',rows)

def make_right_tail():
    src=engine/'newmetric-rel_entry';dest=w/'tail_entry';dest.mkdir(exist_ok=True)
    frames=get(src/'frames.json');old=get(prev/'view_entry/frames.json');config=get(prev/'view_entry/render.json')
    assert len(old)==360 and old[-1]['camera']['state']['chart']==0
    # After leaving A the physical camera and its transported basis coast in
    # flat exterior spacetime. Continue that same worldline on its proper clock.
    final=old[-1];c0=final['camera'];U=np.array(c0['U'])
    original=frames[-1];init=frames[0]
    def obj(r):return next(t for t in r['textures'] if t['unit']==0)
    obj0,obj1=[np.fromfile(src/obj(r)['file'],np.float32).astype(float) for r in [init,original]]
    t0,t1=(r['camera']['coordinateTime'] for r in [init,original])
    rows=[]
    for k in range(360,count):
        r=deepcopy(final);c=r['camera'];u=r['uniforms'];tau=(k-359)/60
        c['coordinateTime']=ct=c0['coordinateTime']+tau*U[0];c['properTime']=c0['properTime']+tau
        c['state']['q']=(np.array(c0['state']['q'])+tau*U[1:]).tolist()
        if k+150<len(frames):
            recorded=frames[k+150];assert np.linalg.norm(np.array(recorded['camera']['state']['q'])-c['state']['q'])<1e-9
        u['uCamQ']['args']=[c['state']['q']];u['uEpochSeconds']['args']=[ct]
        phase=(ct-t0)/(t1-t0)
        for key in ['uCenters[0]','uClocks[0]','uProperRanges[0]']:
            a,b=[np.asarray(fr['uniforms'][key]['args'],float) for fr in (init,original)]
            u[key]['args']=(a+(b-a)*phase).tolist()
        start,dt,_,_=u['uSolidTime']['args'][0]
        frame=int(np.floor((ct-start)/dt));u['uSolidFrame']['args']=[frame];u['uSolidTime']['args'][0][2]=ct-start-frame*dt
        obj(r)['file']=f'tail-{k}.bin';(obj0+(obj1-obj0)*phase).astype('float32').tofile(dest/obj(r)['file'])
        rows.append(r)
    prepare_files(dest,src,config,rows)
if __name__=='__main__':
    make_left();make_right_tail()
