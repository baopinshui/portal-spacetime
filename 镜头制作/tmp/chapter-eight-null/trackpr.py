from track import *
import deliver as movie
import deploy
out=folder/'A_光线终结后回撤.mp4'
def prepare():
    for a,b,n,m in edits:
        src=folder/m
        proof(src,b-a,(1920,1080))
        assert (media/n).read_bytes()==(deliver/n).read_bytes()
        if not (media/m).exists():shutil.copy2(src,media/m)
        assert src.read_bytes()==(media/m).read_bytes()
    (folder/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')
    script=(aligned/'relink.jsx').read_text('utf-8-sig').replace(aligned.as_posix(),folder.as_posix())
    script=script[:script.index(' var fgTrack=')]+script[script.index(' if(backup.exists)'):]
    (wd/'swaptrack.jsx').write_text(script,'utf-8-sig')
    script=(wd/'checkselected.jsx').read_text('utf-8-sig').replace(deliver.as_posix(),folder.as_posix())
    script=re.sub(r'var samples=\[.*?\]','var samples='+str([edge+k for k in frames]),script)
    (wd/'checktrack.jsx').write_text(script,'utf-8-sig')
    shots=[]
    for k in [845,879,880,898,899,914,921,922,927,938,956,992]:
        shots.append(np.asarray(Image.open(folder/f'ref{k}.png'))[:,240:])
    Image.fromarray(np.vstack([np.hstack(shots[i:i+6]) for i in (0,6)])).save(folder/'look.jpg',quality=96)
def preview():
    selected={n:m for a,b,n,m in edits}
    movie.rows=[[a,b,(media/selected.get(n,n)).as_posix(),u,v] for a,b,n,u,v in rows]
    movie.deliver=folder
    movie.out=out
    movie.review()
def verify():
    deploy.links=edits
    deploy.work=folder
    deploy.verify()
    for k in frames:
        file=folder/f'pr-{edge+k}.png'
        if not file.exists():print('missing',k)
    def pic(k):return np.asarray(Image.open(folder/f'pr-{edge+k}.png').convert('RGB'))
    errors=[]
    for k in frames[1:-1]:
        act=pic(k)
        if 649<=k<end:
            assert np.max(np.abs(act[540,1440].astype('i')-[255,201,26]))<15,(k,act[540,1440])
        ref=np.asarray(Image.open(folder/f'ref{k}.png'))
        val=cv2.absdiff(cv2.resize(act,(480,270),interpolation=cv2.INTER_AREA)[:237],ref[:237]).mean()
        errors.append((val,k))
    print('max MAE',max(errors))
    assert max(errors)[0]<4
    filt="select='"+'+'.join('eq(n,'+str(n)+')' for n in [604,605,649,680,894,921,922,953,992,1320])+"',scale=480:270:in_color_matrix=bt709"
    data=sp.check_output([ff,'-v','error','-xerror','-i',out,'-vf',filt,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
    imgs=np.frombuffer(data,np.uint8).reshape(10,270,480,3)
    Image.fromarray(np.vstack([np.hstack(imgs[i:i+2]) for i in range(0,10,2)])).save(folder/'preview.jpg',quality=94)
if __name__=='__main__':globals()[sys.argv[1]]()
