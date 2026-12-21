from pathlib import Path
import sys,shutil,hashlib
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'chapter-eight-burst'))
from produce import *
media=edit.media
names=['第八节_分镜墙炸开_引力演示定格转清晰.mp4','第八节_胡闹广相闪变传送门_炸墙白字落印.mov','第八节_问号变感叹号_与压暗同步消失.mov']
ranges=[(0,inFrame,edit.end),(1,anchor+stamp,anchor+278),(2,edit.question,anchor+7)]
def hashFile(f):
    return hashlib.sha256(f.read_bytes()).digest()
def write_alpha(dest,frames,n):
    args=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s','1920x1080','-r','60','-i','pipe:0','-an',
          '-c:v','qtrle','-pix_fmt','argb','-g','60','-movflags','+faststart',dest]
    with sp.Popen(args,stdin=sp.PIPE) as sink:
        try:
            for i,layer in enumerate(frames):sink.stdin.write(layer.data)
        finally:sink.stdin.close()
        assert sink.wait()==0 and i+1==n
def punctuation():
    yield from edit.decode(media/edit.punct,0,inFrame-edit.question,size,True)
    for k in range(-14,7):
        p=exclamation().copy()
        p[:,:,3]=np.rint(p[:,:,3]*(1-release(k)))
        yield p
def actual(path):
    return json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-show_entries','stream=width,height,avg_frame_rate,nb_frames,pix_fmt,codec_name','-of','json',path]))['streams']
def run():
    assert hashFile(preview)==hashFile(root.parents[1]/'视频输出'/preview.name)
    assert ranges==[(0,123627,124029),(1,123677,123919),(2,123403,123648)]
    shutil.copyfile(newplate,root/names[0])
    write_alpha(root/names[1],stepped_title(),242)
    write_alpha(root/names[2],punctuation(),245)
    rows=[]
    for (v,a,b),name in zip(ranges,names):
        f=root/name
        info=actual(f)
        print(f.name,info,flush=True)
        s=info[0]
        assert len(info)==1 and (s['width'],s['height'],s['avg_frame_rate'],int(s['nb_frames']))==(1920,1080,'60/1',b-a)
        if v:assert s['pix_fmt']=='argb' and s['codec_name']=='qtrle'
        if not (media/name).exists():shutil.copyfile(f,media/name)
        assert hashFile(media/name)==hashFile(f)
        rows.append([v,a,b,name])
    (root/'layers.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
if __name__=='__main__':run()
