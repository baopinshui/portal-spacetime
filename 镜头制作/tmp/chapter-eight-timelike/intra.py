from follow import *
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
dest=media/'逐帧无损'
targets=[(a,b,path,dest/path.name) for a,b,j,_,path in sorted(jobs()) if j==1]
assert len(targets)==5 and sum(b-a for a,b,_,_ in targets)==2714
def info(path,n):
    data=json.loads(sp.check_output([probe,'-v','error','-show_entries','stream=codec_name,width,height,avg_frame_rate,pix_fmt,time_base,nb_frames,start_pts,duration_ts:packet=pts,duration,flags','-of','json',path]))
    st,=data['streams']
    assert [st[k] for k in ('codec_name','width','height','avg_frame_rate','pix_fmt','time_base','nb_frames','start_pts','duration_ts')]==['qtrle',1920,1080,'60/1','argb','1/60000',str(n),0,n*1000],st
    packets=data['packets']
    assert len(packets)==n and all(pkt['pts']==1000*i and pkt['duration']==1000 for i,pkt in enumerate(packets))
    return sum('K' in pkt['flags'] for pkt in packets)
def hashes(path):
    return sp.check_output([ff,'-v','error','-xerror','-i',path,'-map','0:v:0','-c:v','rawvideo','-pix_fmt','argb','-threads','1','-fps_mode','passthrough','-f','framemd5','-'])
def encode(item):
    a,b,src,dst=item
    n=b-a
    k=info(src,n)
    temp=here/f'intra-{a}.mov'
    if not dst.exists():
        sp.run([ff,'-v','error','-xerror','-n','-i',src,'-map','0:v:0','-an','-c:v','qtrle','-g','1','-pix_fmt','argb','-threads','1','-fps_mode','passthrough','-video_track_timescale','60000','-movflags','+faststart',temp],check=True)
    else:temp=dst
    assert info(temp,n)==n
    print('intra',a,k,'->',n,flush=True)
    raw=hashes(src)
    assert raw==hashes(temp) and len([line for line in raw.splitlines() if line.startswith(b'0,')])==n
    (here/f'intra-{a}.framemd5').write_bytes(raw)
    if temp!=dst:temp.rename(dst)
    print('exact ARGB and timestamps',a,n,dst.stat().st_size,flush=True)
    return dict(start=a,end=b,path=str(dst),old_keys=k,keys=n,hashlist=sha256(raw).hexdigest())
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as ex:result=list(ex.map(encode,targets))
    (here/'intra.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
