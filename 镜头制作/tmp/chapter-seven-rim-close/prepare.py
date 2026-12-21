from data import *
from scipy.spatial.transform import Rotation,Slerp
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt
from PIL import Image,ImageDraw,ImageFont
import hashlib
prev=w.parent/'chapter-six-outline-return'
scene=json.loads((prev/'orbit/scene.json').read_text('utf8'))
mouths=scene['mouths'];O=np.array(mouths[0]['center']);up=np.array([0.,1.,0.])
def upright(m):
 z=np.array(m['basis'][2]);z[1]=0;z=unit(z);return np.array([np.cross(up,z),up,z])
upright_bases=[upright(m) for m in mouths]
newbase=upright_bases[0];N=-newbase[2];right=-newbase[0];axis=np.array([right,up,N])
bases=upright_bases[::-1];centers=[mouths[1]['center'],mouths[0]['center']]
def local(pos):return O+np.asarray(pos)@axis
def ease(x):
 x=np.clip(x,0,1);return x**3*(10+x*(-15+6*x))
last_time=.493
def poses():
 p0=np.array(scene['poses'][-1]['q']);a0=np.array(scene['poses'][-1]['aim']);piv=np.array(scene['pivot'])
 def orbit(p,f):
    angle=-4*np.pi/180*f/60;x,y,z=p-piv
    return piv+[np.cos(angle)*x+np.sin(angle)*z,y,-np.sin(angle)*x+np.cos(angle)*z]
 timeline=PchipInterpolator([193,225,297,350,410,470,512],[.0002,.030,.165,.28,.39,.463,last_time])
 rotations=[Slerp([0,1],Rotation.from_matrix(np.array([m['basis'],base]))) for m,base in zip(mouths,upright_bases)]
 result=[]
 for f in range(725):
    s=ease(f/192);phase=ease((f-214)/326);u=-np.expm1(-1.25*phase)/(-np.expm1(-1.25))
    eye=local([(1-u)*.28+u*1.20,(1-u)*.52+u*.04,(1-u)*5.2+u*.84])
    target=local([(1-u)*.83+u*2.02,(1-u)*.06+u*.0,(1-u)*.04+u*.675])
    q=(1-s)*orbit(p0,(f+1)*(1-s))+s*eye
    aim=(1-s)*orbit(a0,(f+1)*(1-s))+s*target
    t=float(timeline(np.clip(f,193,512)))
    result.append(dict(q=q.tolist(),aim=aim.tolist(),up=up.tolist(),t=t,fov=(1-u)*79.02+u*53+(89-79.02)*(1-ease(f/131)),a=.3-.21*ease((f-50)/118),ink=float(ease((f-387)/124)),bases=[r(ease(f/37)).as_matrix().tolist() for r in rotations] if f<=37 else None))
 return result
def node_id(r):
 i=np.rint((r+.44)/.01375).astype(int);return (i[...,0]*65+i[...,1])*65+i[...,2]
def material_uv(p):
 t=p['t'];idx=np.searchsorted(manifest['samples'],t)-1;h,a=unpack(idx)
 sel=(a['charts']==1)&(a['fields'][:,0,2]<.5)
 ids=node_id(a['material'][sel,:3,:3])
 f=(t-h['start'])/(h['end']-h['start'])
 verts=(1-f)*a['position'][sel,:3,:3]+f*a['position'][sel,3:,:3]
 final=np.full((65**3,3),np.nan)
 final[ids]=verts@newbase+O
 return np.nan_to_num(final,nan=0.)
def packets(frames):
 M=json.loads(json.dumps(manifest));last=26
 M['packets']=M['packets'][:last+1];M['samples']=M['samples'][:last+2];M['end']=M['samples'][-1]
 M['worldBounds']=[[-16,-4,-19],[15,9,12]]
 for i,m in enumerate(M['physics']['mouths']):m.update(center=centers[i],basis=bases[i].tolist())
 uv=material_uv(frames[-1]);dest=w/'mesh-title';dest.mkdir(exist_ok=True)
 for i,packet in enumerate(M['packets']):
    dst=dest/packet['file']
    if not dst.exists():
     h,a=unpack(i);a={k:v.copy() for k,v in a.items()}
     ref=a['material'][:,:3,:3];outer=(np.max(abs(abs(ref)-.44),axis=1)<2e-5).any(1)
     a['fields'][:,:,3]=((~outer)&(a['fields'][:,0,2]<.5)&(a['charts']==1))[:,None]
     ids=node_id(ref);a['material'][:,:3,:3]=uv[ids];a['material'][:,3:,:3]=uv[ids]
     for ch in (0,1):
      idx=a['charts']==ch
      if not idx.any():continue
      oldcenter=np.array(manifest['physics']['mouths'][ch]['center'])
      a['position'][idx,:,:3]=(a['position'][idx,:,:3]-oldcenter)@bases[ch]+centers[ch]
      tree=a['tree'];r=h['roots'][ch];nodes=tree[r:int(tree[r,10])]
      lo=nodes[:,:3].astype(float);hi=nodes[:,4:7].astype(float);ctr=((lo+hi)*.5-oldcenter)@bases[ch]+centers[ch];rad=(hi-lo)*.5@abs(bases[ch])
      nodes[:,:3]=np.nextafter((ctr-rad).astype('f4'),-np.inf);nodes[:,4:7]=np.nextafter((ctr+rad).astype('f4'),np.inf)
     header=json.dumps(h,separators=(',',':')).encode();header+=b' '*(-len(header)%4)
     with gzip.open(dst,'wb',compresslevel=1) as g:
      g.write(b'PMATLAS1'+struct.pack('<I',len(header))+header)
      for name in sorted(h['arrays'],key=lambda name:h['arrays'][name]['offset']):g.write(a[name].tobytes())
    packet.update(sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),bytes=dst.stat().st_size)
 (w/'manifest.json').write_text(json.dumps(M,ensure_ascii=False),'utf8')
def ink(rows):
 im=Image.new('L',(3840,2160));d=ImageDraw.Draw(im)
 for txt,x,y,size in rows:d.text((2*x,2*y),txt,fill=255,font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',2*size),anchor='lt')
 dist=distance_transform_edt(np.asarray(im)<128);v=np.clip(1-dist/8,0,1);v=v*v*(3-2*v)
 Image.fromarray(np.uint8(np.maximum(v,np.asarray(im)/255)*255)).resize((1920,1080),Image.Resampling.LANCZOS).save(w/'ink.png')
if __name__=='__main__':
 frames=poses();(w/'poses.json').write_text(json.dumps(frames),'utf8')
 rows=[['第七节',452,141,88],['一切问题的解答',466,257,150],['动态弯曲时空背景下的',533,488,109],['相对论性有限元模拟',639,638,112]]
 (w/'layout.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8');ink(rows);packets(frames)
