from data import *

from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import distance_transform_edt
from scipy.interpolate import PchipInterpolator
prev=w.parent/'chapter-six-outline-return'
scene=json.loads((prev/'orbit/scene.json').read_text('utf8'));old=scene['mouths']
O=np.array(old[0]['center']);N=-np.array(old[0]['basis'][2]);up=unit(np.array([0,1,0])-N*N[1]);right=np.cross(up,N)
axis=np.array([right,up,N])
def local(coords):return O+np.array(coords)@axis
inputbasis=np.array(old[0]['basis'])
newbase=np.array([-right,up,-N])
roll=newbase@inputbasis.T
base0=roll.T@np.array(old[1]['basis'])
bases=[base0,newbase];centers=[old[1]['center'],old[0]['center']]
M=manifest.copy();M['physics']=json.loads(json.dumps(M['physics']))
for i,m in enumerate(M['physics']['mouths']):m.update(center=centers[i],basis=bases[i].tolist())
M['worldBounds']=[[-16,-4,-19],[15,9,12]]
packdir=w/'cutfaces';packdir.mkdir(exist_ok=True)
def smooth(x):
 x=np.clip(x,0,1);return x*x*x*(10+x*(-15+6*x))

def shots():
 k=np.arange(725);p0=np.array(scene['poses'][-1]['q']);a0=np.array(scene['poses'][-1]['aim']);piv=np.array(scene['pivot'])
 def orbit(p,f):
    angle=-4*np.pi/180*f/60;x,y,z=p-piv;return piv+[np.cos(angle)*x+np.sin(angle)*z,y,-np.sin(angle)*x+np.cos(angle)*z]
 poses=[]
 # Up is transported into the door plane while the camera approaches its rim.
 for f in k:
    s=smooth(f/210);u=smooth((f-235)/282);q0=orbit(p0,(f+1)*(1-s));a0f=orbit(a0,(f+1)*(1-s))
    p=(1-s)*q0+s*local([(1-u)*.3+u*.32,(1-u)*.43+u*.08,(1-u)*5.2+u*1.05])
    aim=(1-s)*a0f+s*local([(1-u)*.90+u*2.00,0,(1-u)*.06+u*.20])
    vup=unit((1-s)*np.array([0,1,0])+s*up)
    t=float(PchipInterpolator([193,225,297,350,410,450,484],[.0002,.030,.165,.28,.39,.455,.493])(np.clip(f,193,484)))
    poses.append(dict(q=p.tolist(),aim=aim.tolist(),up=vup.tolist(),t=t,fov=(1-u)*79.02+u*70+(89-79.02)*(1-smooth(f/120)),a=.3-(.3-.09)*smooth((f-52)/116),ink=float(smooth((f-408)/86))))
 return poses
def title():
 S=2;img=Image.new('L',(1920*S,1080*S));d=ImageDraw.Draw(img)
 for txt,x,y,size in json.loads((w/'title-layout.json').read_text('utf8')):
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',int(S*size))
    d.text((S*x,S*y),txt,fill=255,font=font,anchor='lt')
 d0=distance_transform_edt(np.asarray(img)<128);v=np.clip(1-d0/(2.5*S),0,1);v=v*v*(3-2*v)
 Image.fromarray(np.uint8(np.maximum(v,np.asarray(img)/255)*255)).resize((1920,1080),Image.Resampling.LANCZOS).save(w/'ink.png')

def node_id(r):
 ix=np.rint((r+.44)/.01375).astype(int)
 return (ix[...,0]*65+ix[...,1])*65+ix[...,2]

def material_anchor():
 from scipy.sparse import coo_matrix
 from scipy.sparse.csgraph import connected_components
 final=shots()[-1];t=final['t'];i=np.searchsorted(manifest['samples'],t)-1;h,a=unpack(i)
 sel=(a['charts']==1)&(a['fields'][:,0,2]<.5)
 ids=node_id(a['material'][sel,:3,:3]);n=65**3
 refpos=np.full((n,3),np.nan)
 f=(t-h['start'])/(h['end']-h['start'])
 xyz=(1-f)*a['position'][sel,:3,:3]+f*a['position'][sel,3:,:3]
 refpos[ids]=xyz@newbase+O
 eye=np.array(final['q']);forward=unit(np.array(final['aim'])-eye);rr=unit(np.cross(forward,final['up']));uu=np.cross(rr,forward)
 delta=refpos-eye;depth=delta@forward
 k=1/(2*np.tan(np.deg2rad(final['fov'])/2))
 uv=np.stack([.5+k*(delta@rr)/depth,.5-(1920/1080)*k*(delta@uu)/depth],axis=1)
 print('Anchored vertices',np.isfinite(uv[:,0]).sum(),flush=True)
 return np.nan_to_num(uv,nan=-2)
def prepare():
 import hashlib
 uv=material_anchor();last=26;M['packets']=[p.copy() for p in manifest['packets'][:last+1]];M['samples']=M['samples'][:last+2];M['end']=M['samples'][-1]
 for i,packet in enumerate(M['packets']):
    dst=packdir/packet['file']
    if not dst.exists():
     h,a=unpack(i);a={k:v.copy() for k,v in a.items()}
     ref=a['material'][:,:3,:3];outer=(np.max(abs(abs(ref)-.44),axis=1)<2e-5).any(1)
     a['fields'][:,:,3]=((~outer)&(a['fields'][:,0,2]<.5))[:,None]
     ids=node_id(ref)
     eligible=(a['charts']==1)
     a['fields'][:,:,3]*=eligible[:,None]
     a['material'][:,:3,:2]=uv[ids];a['material'][:,3:,:2]=uv[ids]
     for ch in [0,1]:
      select=a['charts']==ch
      if not np.any(select):continue
      p=a['position'][select,:,:3];p-=np.array(manifest['physics']['mouths'][ch]['center']);a['position'][select,:,:3]=p@bases[ch]+centers[ch]
      tree=a['tree'];r=h['roots'][ch];end=int(tree[r,10]);nodes=tree[r:end]
      # Rotate the enclosing boxes conservatively. All signed-axis extrema remain enclosed.
      lo=nodes[:,:3].astype(float);hi=nodes[:,4:7].astype(float);ctr=((lo+hi)*.5-np.array(manifest['physics']['mouths'][ch]['center']))@bases[ch]+centers[ch];rad=(hi-lo)*.5@abs(bases[ch])
      nodes[:,:3]=np.nextafter((ctr-rad).astype('f4'),-np.inf);nodes[:,4:7]=np.nextafter((ctr+rad).astype('f4'),np.inf)
     header=json.dumps(h,separators=(',',':')).encode();header+=b' '*(-len(header)%4)
     with gzip.open(dst,'wb',compresslevel=1) as g:
      g.write(b'PMATLAS1'+struct.pack('<I',len(header))+header)
      for name in sorted(h['arrays'],key=lambda name:h['arrays'][name]['offset']):g.write(a[name].tobytes())
    packet['sha256']=hashlib.sha256(dst.read_bytes()).hexdigest();packet['bytes']=dst.stat().st_size
 (w/'manifest.json').write_text(json.dumps(M,ensure_ascii=False),'utf8')
if __name__=='__main__':
 title();(w/'poses.json').write_text(json.dumps(shots()),'utf8');prepare()
