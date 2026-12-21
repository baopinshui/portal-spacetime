"""Render a slice movie with provenance per output frame; preserve raw RGB frames for inspection."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os,sys,time,json,subprocess
import numpy as np
from spacelike_slice import plan,Slice,readnode,H,Image
from render_v5 import FF

def saveframe(path,px,info):
    temp=path.with_suffix('.part')
    Image.fromarray(px[...,:3]).save(temp,'PNG',compress_level=1)
    temp.replace(path)
    path.with_suffix('.json').write_text(json.dumps(info))

def encode(folder,name,head,tail,count):
    info=[json.loads((folder/f'{i:04d}.json').read_text()) for i in range(count)]
    for i,item in enumerate(info):assert item['frame']==i
    p=folder.parent/name
    tmp=p.with_suffix('.part.mp4')
    subprocess.run([str(FF),'-loglevel','error','-y','-framerate','60','-i',str(folder/'%04d.png'),
        '-vf',f'tpad=start_mode=clone:start={head}:stop_mode=clone:stop={tail},scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-frames:v',str(count+head+tail),'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
        '-c:v','libx264','-threads','6','-preset','fast','-crf','14','-movflags','+faststart',str(tmp)],check=True)
    v=json.loads(subprocess.check_output([str(Path(FF).with_name('ffprobe.exe')),'-v','error','-select_streams','v:0','-count_frames','-show_streams','-of','json',str(tmp)]))['streams'][0]
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']))==(1920,1080,'60/1',head+count+tail)
    p.with_suffix('.json').write_text(json.dumps(dict(head=head,tail=tail,fps=60,frames=info),indent=1))
    tmp.replace(p)
    print('verified',p,v['nb_read_frames'],v['duration'],p.stat().st_size,flush=True)

VIEWS=('front','diagonal','side')
def single(root):
    folders=[root/f'single_{name}' for name in VIEWS]
    for folder in folders:folder.mkdir(exist_ok=True)
    schedule=plan(root.parent)
    n=216
    ts=np.array([t[1] for t in schedule])
    times=ts[-1]*(1.-(1.-np.linspace(0.,1.,n))**2.65)
    indices=np.maximum(1,np.searchsorted(ts,times))
    active=np.array([any(not (folder/f'{i:04d}.json').is_file() for folder in folders) for i in range(n)])
    need=np.unique(np.r_[indices[active]-1,indices[active]])
    gpu=Slice()
    with ThreadPoolExecutor(5) as pool,ThreadPoolExecutor(1) as loader,ThreadPoolExecutor(2) as writer:
        pending=[]
        if len(need):future=loader.submit(readnode,schedule[need[0]],pool)
        prev=None
        for j,k in enumerate(need):
            nxt=future.result()
            if j+1<len(need):future=loader.submit(readnode,schedule[need[j+1]],pool)
            ids=np.nonzero(active&(indices==k))[0]
            print('knot',k,schedule[k][0],nxt[1].shape,'count',len(ids),time.strftime('%H:%M:%S'),flush=True)
            if len(ids):
                gpu.pair(prev,nxt)
                delta=ts[k]-ts[k-1]
                for i in ids:
                    tau=times[i];s=(tau-ts[k-1])/delta
                    ds=.072 if tau<6.73 else (.056 if tau<6.86 else (.039 if tau<6.8688 else .024))
                    for view,folder in enumerate(folders):
                        if (folder/f'{i:04d}.json').is_file():continue
                        pic,info=gpu.render(s,delta,1920,1080,ds,view)
                        info.update(frame=int(i),tau=tau,t_m=tau*H,interval=[schedule[k-1][0],schedule[k][0]],fraction=s,ds=ds,view=view)
                        print('frame',i,view,info['seconds'],info['status'],np.round(info['norm'][2:],5),flush=True)
                        if len(pending)>2:pending.pop(0).result()
                        pending.append(writer.submit(saveframe,folder/f'{i:04d}.png',pic,info))
                gpu.release()
            prev=nxt
        for job in pending:job.result()
    for folder in folders:encode(folder,folder.name+'.mp4',12,12,n)
if __name__=='__main__':single(Path(os.environ['W']))
