"""Store all ten independent metric components on the stationary atlas."""
from pathlib import Path
import os,time,json
import numpy as np
from spacelike_pair_cache import plan,masks
from impact_stationary_full import Full
from impact_stationary_grid import fill

def retime(G,ds):
    J=G[:,0,1:]+.5*G[:,0,0,None]*ds
    M=ds[:,:,None]*J[:,None,:]
    return G[:,1:,1:]+M+M.transpose(0,2,1)

def main(root):
    seq=plan(root.parent)
    folder=root/'spacetime'
    folder.mkdir(exist_ok=True)
    (folder/'times.json').write_text(json.dumps(seq,indent=1))
    config=json.loads((Path(seq[-1][2]).parent/'anchor'/'manifest.json').read_text())['config']
    print('building atlas',time.strftime('%H:%M:%S'),flush=True)
    run=Full(**config)
    print('built',time.strftime('%H:%M:%S'),flush=True)
    masks(folder,run)
    np.savez(folder/'geom.npz',**{f'x{i}':f.site.xyz[f.needed] for i,f in enumerate(run.fields)},retimed=run.graph.retimed[run.fields[0].needed])
    # Keep time-contiguous chunks of active and exchanged vertices only.
    for j in [0,len(seq)-1,*range(1,len(seq)-1)]:
        path=folder/f'{j:04d}.npy'
        if path.exists():continue
        k,s,p=seq[j]
        now=time.perf_counter()
        with np.load(Path(p)/'fields.npz') as ar:arr=[ar[f'u{i}'] for i in range(4)]
        fill(run.graph,arr)
        data=[]
        for i,f in enumerate(run.fields):
            m=f.needed
            full=f.G[m]+arr[i][m]
            data.append(full[:,*np.triu_indices(4)].astype('f'))
        temp=path.with_suffix('.part')
        with temp.open('wb') as out:np.save(out,np.concatenate(data))
        temp.replace(path)
        print(j,k,round(s,6),round(time.perf_counter()-now,2),flush=True)

if __name__=='__main__':main(Path(os.environ['W']))
