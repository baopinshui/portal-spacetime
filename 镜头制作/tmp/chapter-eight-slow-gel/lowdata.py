from pathlib import Path
import numpy as np,math,sys,time
from functools import lru_cache
wd=Path(__file__).resolve().parent
base=wd.parent/'chapter-eight-gel-split'
sys.path.insert(0,str(base))
from sidefilm import *
import stereo
src=wd.parents[1]/'material-view'
# Apply the project's own seam coordinates, clipping and fragment model.
sys.path.insert(0,str(src))
from fragments import sphere_records
code=(src/'export.py').read_text('utf8')
exec(code[code.index('def intrinsic('):code.index('def hierarchy(')])
geom={'R':2.,'a':.09,'h':.18/pi}
mouths=[[-6.,0.,0.],[0.,0.,0.]]
def spread(a):
 a=a&1023
 a=(a|(a<<16))&0x30000ff
 a=(a|(a<<8))&0x300f00f
 a=(a|(a<<4))&0x30c30c3
 return (a|(a<<2))&0x9249249
def tree(pos,charts):
 roots=[];nodes=[];order=[]
 node0=prim0=0
 lo=pos[:,:3,:3].min(1);hi=pos[:,:3,:3].max(1)
 for c in range(5):
    ix=np.flatnonzero(charts==c)
    n=len(ix)
    if not n:roots.append(-1);continue
    roots.append(node0)
    mid=lo[ix]+hi[ix];mn=mid.min(0);span=mid.max(0)-mn
    code=spread(np.uint32((mid-mn)*1023/np.where(span>0,span,1)+.5))
    ix=ix[np.argsort(code[:,0]|(code[:,1]<<1)|(code[:,2]<<2),kind='stable')]
    order.append(ix)
    height=max(0,(n-1).bit_length()-3)
    leaves=1<<height
    a=np.arange(leaves+1)*n//leaves
    table=np.zeros((2*leaves-1,12),'f4')
    lower=np.minimum.reduceat(lo[ix],a[:-1],axis=0)
    upper=np.maximum.reduceat(hi[ix],a[:-1],axis=0)
    for level in range(height,-1,-1):
        m=1<<level
        j=np.arange(m)
        steps=(2<<(height-level))-1
        idx=level+j*(steps+1)-np.array([i.bit_count() if hasattr(int,'bit_count') else bin(i).count('1') for i in range(m)])
        table[idx,:3]=lower;table[idx,4:7]=upper
        table[idx,10]=node0+idx+steps
        if level==height:
            table[idx,8]=a[:-1]+prim0;table[idx,9]=np.diff(a)
        if level:
            lower=np.minimum(lower[::2],lower[1::2]);upper=np.maximum(upper[::2],upper[1::2])
    nodes.append(table)
    prim0+=n;node0+=len(table)
 return np.concatenate(nodes),np.concatenate(order),roots
def loadmesh(i):
 with np.load(wd/'states'/f'{i}.npz') as data:
    q=data['q'];f=data['tri'];st=data['stress'];fr=data['frags'];radius=data['radius']
 fields=np.zeros((len(st),4),'f4');fields[:,3]=st
 t=i/60
 rec=atlas_records(q,q,f,np.zeros_like(q[:,:3]),fields,fields,np.arange(len(f)),geom,t,t+1/60,mouths)
 if len(fr):
    extra=sphere_records(fr,fr,radius,geom,t,t+1/60,mouths,atlas_records)
    rec=[np.concatenate(items) for items in zip(rec,*extra)]
 treebuf,sort,roots=tree(rec[0],rec[4])
 return dict(roots=roots,start=t,end=t+1/60),[memoryview(np.ascontiguousarray(b,dtype='f4')).cast('B') for b in (treebuf,rec[0][sort],rec[1][sort],rec[3][sort])]
get_standard=stereo.packet
def fetch(c,j):
 if c!=0:return get_standard(c,j)
 return loadmesh(j)
stereo.packet=fetch
stereo.manifests[0]=dict(samples=[(i-.25)/60 for i in range(395)])
# Use the same two calibrated cameras as the previous clip. The top view
# expands about its own centre, and the other camera slides off to the right.
old_shader=stereo.shader
def wide():
 s=old_shader().replace('uv.x+1.5-2.*border','uv.x+1.-border').replace('(uv.x-border)*rightDir','(uv.x+.5-2.*border)*rightDir')
 # Hold the transition view's optical centre at its former position for border=0.5.
 return s
stereo.shader=wide
