"""Add the saved modal Y=0 slice to a separate video display asset."""
import pathlib,json,gzip,base64
import numpy as np
import export_extended as ex
name='si_hard_roll_slice'
if (ex.OUT/(name+'.psolid.gz')).exists():raise SystemExit('Cached hard slice')
p=json.loads((ex.ROOT/'offline-solid/roll/preview-data/si_hard_roll.json').read_text(encoding='utf8'))
flat=np.frombuffer(gzip.decompress(base64.b64decode(p['binary'])),dtype='<f4')
a={k:flat[v['offset']:v['offset']+np.prod(v['shape'])].reshape(v['shape']) for k,v in p['layout'].items()}
grid,ids,material,tris,patches=ex.ex.grid(16)
reference=np.array(p['reference']);lookup={tuple(np.round(r,6)):j for j,r in enumerate(reference)}
surface=[lookup[tuple(np.round(r,6))] for r in material]
extra=[i for i in range(len(reference)) if i not in set(surface)]
selected=surface+extra;material=reference[selected];reverse={j:i for i,j in enumerate(selected)}
# cut.js uses x=Z, y=X for the Y-normal material sheet.
sliceids=np.array([reverse[lookup[tuple(np.round([x*.88/16-.44,0,z*.88/16-.44],6))]] for x in range(17) for z in range(17)],np.int32)
old=np.array(p['times']);t=np.arange(round((old[-1]-old[0])*30)+1)/30+old[0]
ix=np.clip(np.searchsorted(old,t,side='right')-1,0,len(old)-2);h=old[ix+1]-old[ix];u=(t-old[ix])/h;U=u[:,None,None];H=h[:,None,None]
q0=a['q'][ix][:,selected];q1=a['q'][ix+1][:,selected];v0=a['v'][ix][:,selected];v1=a['v'][ix+1][:,selected]
q=(2*U**3-3*U**2+1)*q0+(U**3-2*U**2+U)*H*v0+(-2*U**3+3*U**2)*q1+(U**3-U**2)*H*v1
strain=(1-u[:,None])*a['strain'][ix][:,selected]+u[:,None]*a['strain'][ix+1][:,selected]
stress=(1-u[:,None])*a['stress'][ix][:,selected]+u[:,None]*a['stress'][ix+1][:,selected]
meta=json.loads((ex.OUT/'si_hard_roll.metadata.json').read_text(encoding='utf8'));meta['centerSlice']=True
# Pack dedicated slice indices in the volumeMap slot, with explicit metadata.
ex.pack(name,np.concatenate([q,strain[:,:,None]],axis=2),stress,t,material,tris,patches,meta,sliceids,16)
