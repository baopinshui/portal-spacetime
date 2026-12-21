import typebody as scene
from typebody import *
from concurrent.futures import ThreadPoolExecutor
def simulate(label):
    dest=root/label
    if not (dest/'impact.json').exists():
        sp.run(['node','solve.cjs',label],cwd=root,stdout=sp.PIPE,check=True)
    m=json.loads((dest/'impact.json').read_text('utf8'))
    track=np.fromfile(dest/'track.bin','f4').reshape(-1,400,7)
    p=track[::steps,:,:3]
    vis=(np.abs(p[:,:,:2])<((1-p[:,:,2:]/1500)*[960,540]+80)).all(2)&(p[:,:,2]<1564)
    near=np.linalg.norm(p-[0,0,focal],axis=-1)
    edges=((np.abs(p[:,:,:2])<((1-p[:,:,2:]/1500)*[520,300]+50)).all(2)&(p[:,:,2]<1564))
    print(label,'direct',m['direct'],'peak',round(m['peak']),'last',m['last'],'sight',vis[::10].sum(1),'centre',edges[::10].sum(1),'closest',round(near.min(),1),flush=True)
if __name__=='__main__':
    labels=[]
    for t in sys.argv[1:]:
        scene.drift=float(t)
        label='drift-'+t
        scene.root=root/label
        scene.root.mkdir(exist_ok=True)
        scene.build()
        labels.append(label)
    with ThreadPoolExecutor(4) as ex:list(ex.map(simulate,labels))
