"""Static artifact QA. Does not launch a browser."""
import pathlib,json,re,gzip,base64,subprocess
import numpy as np,h5py
from hard_reader import sample
HERE=pathlib.Path(__file__).resolve().parent
html=(HERE/'SI-preview.html').read_text(encoding='utf8');items=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',html,re.S).group(1))
assert len(items)==6
records=[]
for d in items:
 raw=np.frombuffer(gzip.decompress(base64.b64decode(d['binary'])),dtype='<f4');assert np.isfinite(raw).all() and raw.size==2*d['frames']*d['nv']*3
 qv=raw.reshape(2,d['frames'],d['nv'],3);faces=np.array(d['faces']);assert faces.min()==0 and faces.max()<d['nv']
 assert len(d['times'])==541 and abs(d['times'][0]+6)<1e-9 and abs(d['times'][-1]-48)<1e-9
 n=d['display_n'];k,j,i=np.meshgrid(np.arange(n+1),np.arange(n+1),np.arange(n+1),indexing='ij');g=np.stack([i,j,k],-1).reshape(-1,3);g=g[np.any((g==0)|(g==n),axis=1)];label=d['name'].split('_')[1]
 if d['material']=='soft':
  gg=g*3;ix=gg[:,0]+49*(gg[:,1]+49*gg[:,2]);path=HERE/'results'/f'soft_{label}_n48_fine_dt'/'simulation.h5'
  with h5py.File(path) as f:
   for z in [0,270,540]:
    for a,key in enumerate(['q','v']):assert np.array_equal(qv[a,z],f['trajectory/'+key][z*6][ix].astype('<f4'))
 else:
  A=g*(.88/n)-.44;path=HERE/'results'/f'hard_{label}_p16_dt240'/'simulation.h5'
  for z in [0,270,540]:
   r=sample(path,d['times'][z],A)
   for a,key in enumerate(['q','v']):assert abs(qv[a,z]-r[key].astype('<f4')).max()<2e-7
 records.append(dict(name=d['name'],frames=d['frames'],surface_nodes=d['nv'],source_matches=True))
node=r'C:\Users\bcy00\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe'
for js in re.findall(r'<script>(.*?)</script>',html,re.S):
 p=subprocess.run([node,'-e','new Function(require("fs").readFileSync(0,"utf8"));'],input=js,text=True,capture_output=True);assert p.returncode==0,p.stderr
(HERE/'preview_verification.json').write_text(json.dumps(dict(static_checks_passed=True,browser_visual_check=False,cases=records),indent=2));print('Preview integrity and JavaScript syntax passed.')
