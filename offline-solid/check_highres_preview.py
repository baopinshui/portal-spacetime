"""Static integrity checks; does not open or automate a browser."""
import base64,gzip,json,pathlib,re,subprocess,shutil
import h5py,numpy as np
HERE=pathlib.Path(__file__).resolve().parent
html=(HERE/'high-resolution-preview.html').read_text(encoding='utf8')
data=json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',html,re.S).group(1))
assert [x['offset'] for x in data]==[-1,0,1]
records=[]
for item in data:
    raw=np.frombuffer(gzip.decompress(base64.b64decode(item['binary'])),dtype='<f4')
    assert raw.size==2*item['frames']*item['nv']*3 and np.isfinite(raw).all()
    qv=raw.reshape(2,item['frames'],item['nv'],3)
    assert item['physics_n']==48 and item['summary']['nodes']==117649
    assert item['summary']['settled'] and item['times'][0]==-6
    assert abs(item['times'][-1]-48)<1e-9 and np.all(np.diff(item['times'])>0)
    faces=np.array(item['faces']);assert faces.min()>=0 and faces.max()<item['nv']
    m=item['display_n'];n=item['physics_n'];k,j,i=np.meshgrid(np.arange(m+1),np.arange(m+1),np.arange(m+1),indexing='ij')
    grid=np.stack([i,j,k],-1).reshape(-1,3);g=grid[np.any((grid==0)|(grid==m),axis=1)]*(n//m)
    ix=g[:,0]+(n+1)*(g[:,1]+(n+1)*g[:,2])
    with h5py.File(HERE/'results'/f"production_axis15_{item['name']}_n48"/'simulation.h5') as f:
        ts=f['trajectory/tau'][:]
        for z in [0,item['frames']//2,item['frames']-1]:
            source=int(np.argmin(abs(ts-item['times'][z])))
            assert abs(ts[source]-item['times'][z])<1e-12
            for a,key in enumerate(['q','v']):assert np.array_equal(qv[a,z],f['trajectory/'+key][source][ix].astype('<f4'))
    records.append(dict(label=item['name'],frames=item['frames'],surface_nodes=item['nv'],matches_saved_trajectory=True))
scripts=re.findall(r'<script>(.*?)</script>',html,re.S)
node=shutil.which('node');assert node
for js in scripts:
    check=subprocess.run([node,'-e','new Function(require("fs").readFileSync(0,"utf8"));'],input=js,text=True,capture_output=True)
    assert check.returncode==0,check.stderr
out=dict(static_checks_passed=True,browser_visual_check=False,cases=records)
(HERE/'results/high_resolution_preview_checks.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
