from pathlib import Path
from PIL import Image,ImageFilter
import sys,json,subprocess as sp,os,re
w=Path(__file__).resolve().parent
root=w.parents[1]
media=root/'剪辑/视频'
ff=next((Path.home()/'AppData/Local/Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
start=138904
strike=(139730+140073+1)//2
end=140073
names=['第八节_钢块反弹虚焦.mp4','第八节_optozorax口袋维度_白框.mov','第八节_口袋维度红叉.mov']
rows=[[start,end,names[0],'',0],[start,end,names[1],'',1],[strike,end,names[2],'',2]]
def ease(x):
 x=min(1.,max(0.,x))
 return x*x*x*(10+x*(6*x-15))
def proof(path,n):
 v,=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams',path]))['streams']
 assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(1920,1080,'60/1',n),v
 print(path.name,n,v['pix_fmt'],path.stat().st_size)
def encode(idx,frames,n):
 count=rows[idx][1]-rows[idx][0]
 dest=w/names[idx]
 if dest.exists():return proof(dest,count)
 fmt='rgba' if idx else 'rgb24'
 options=['-c:v','qtrle','-pix_fmt','argb','-g','120'] if idx else ['-c:v','libx264','-crf','13','-preset','fast','-pix_fmt','yuv420p','-colorspace','bt709','-color_range','tv','-color_primaries','bt709','-color_trc','bt709']
 filters=['setsar=1']
 if idx==0:filters.append('scale=in_range=pc:out_range=tv:out_color_matrix=bt709')
 if n<count:filters.append('tpad=stop_mode=clone:stop='+str(count-n))
 tmp=dest.with_suffix('.part'+dest.suffix)
 with sp.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt',fmt,'-s','1920x1080','-framerate','60','-i','pipe:0','-an','-vf',','.join(filters),*options,'-threads','5','-movflags','+faststart',tmp],stdin=sp.PIPE) as p:
    for i,im in enumerate(frames):
        assert im.size==(1920,1080)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    assert p.wait()==0 and i+1==n
 proof(tmp,count)
 tmp.rename(dest)
def background():
 sys.path.insert(0,str(w.parent/'chapter-eight-steel-dual'))
 # This shot needs only the cached steel simulation on D:. Omit the
 # unrelated gel manifest reader from the shared module at import time.
 import types
 base=w.parent/'chapter-eight-gel-split/base_gel.py'
 mod=types.ModuleType('base_gel');mod.__file__=str(base)
 exec(base.read_text('utf8').split('manifests=')[0],mod.__dict__)
 mod.manifests={}
 sys.modules['base_gel']=mod
 import steelmark as steel
 cam=steel.Scene(2)
 cam.p['stressMax'].value=360e6
 cam.p['strainEdge'].value=0.
 for i in range(44):
    if i<5:
        t=.66+.003*i
        rgb,st=cam.view(steel.rigSteel(650,t),steel.head(323),steel.size,0.,1,t)
        assert st[1]<.001 and st[2]>0
        clean=Image.fromarray(rgb)
        title=clean.copy()
        steel.titles(title,650,1.)
    u=ease(i/43)
    pic=Image.blend(title,clean,ease(i/22))
    yield Image.blend(pic.filter(ImageFilter.GaussianBlur(u*19)),Image.new('RGB',pic.size),.27*u)
def crosses():
 x=Image.open(media/'第六节_非惯性门回顾红叉.png').convert('RGBA')
 for k in range(22):
    wid=round(680*(.90+.13*ease(k/11)-.03*ease((k-11)/10)))
    obj=x.resize((wid,wid),Image.Resampling.LANCZOS)
    obj.putalpha(obj.getchannel('A').point(lambda a:round(a*ease((k+1)/11))))
    im=Image.new('RGBA',(1920,1080))
    im.paste(obj,(960-wid//2,474-wid//2))
    yield im
def prepare():
 src=w.parent/'chapter-eight-steel-mark'
 (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
 s=(src/'install.jsx').read_text('utf-8-sig').replace(src.name,w.name).replace("0,137929,138253,'第八节_低速凝胶撕裂_正俯视.mp4'","0,138652,138904,'第八节_钢块反弹_应力与塑性应变.mp4'").replace('钢块撞框与反弹','口袋维度引片及红叉')
 (w/'install.jsx').write_text(s,'utf8')
 s=(src/'check.jsx').read_text('utf-8-sig').replace(src.name,w.name)
 s=re.sub(r'var samples=\[.*?\]','var samples='+str([start-1,start,start+20,start+50,139175,139347,139505,139731,strike-1,strike+5,strike+22,end-1]),s)
 (w/'check.jsx').write_text(s,'utf8')
 (w/'review.py').write_text((src/'review.py').read_text('utf8').replace('492:495','495:499'),'utf8')
if __name__=='__main__':
 prepare()
 encode(2,crosses(),22)
 encode(0,background(),44)
