from pathlib import Path
import json,os,subprocess as sp
import cv2,numpy as np
from PIL import Image

w=Path(__file__).resolve().parent
root=w.parents[1]
prev=w.parent/'chapter-seven-thin-pair'
media=root/'剪辑/视频'
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
base=120455
bounds=[0,226,478,834]
push=66
original_names=['第七节_分屏推入桌面零厚门截面.mp4','第七节_过门尘埃的出射速度变量.mp4','第七节_纸面比较两点的潮汐速度.mp4']
names=[n.removesuffix('.mp4')+'_末端连线.mp4' for n in original_names]
names[1:]=[n.removesuffix('.mp4')+'_同步.mp4' for n in names[1:]]
names[-1]=names[-1].removesuffix('.mp4')+'_纸面推导_门心速度.mp4'
hudname='第七节_桌面推入时分屏参数退出.mov'

def shift(k):
    t=k/(push-1)
    return round(1920*t**3*(10+t*(-15+6*t)))

def probe(file,count,alpha=False):
    r=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-select_streams','v:0','-show_streams','-of','json',file]))['streams'][0]
    assert (r['width'],r['height'],r['avg_frame_rate'],int(r['nb_frames']))==(1920,1080,'60/1',count),r
    if alpha:assert r['pix_fmt']=='argb',r

def link(name,count,alpha=False):
    src=w/name;probe(src,count,alpha)
    if not (media/name).exists():os.link(src,media/name)
    assert os.path.samefile(src,media/name)

def transition():
    oldhud=next(media.glob('第七节_低速软硬材料完全出门后跟随五秒_场景参数与主应力色标.mov'))
    sp.run([ff,'-loglevel','error','-y','-ss','4.96','-i',oldhud,'-frames:v','1','-pix_fmt','rgba',w/'old-hud.png'],check=True)
    overlay=np.array(Image.open(w/'old-hud.png').convert('RGBA'))
    soft=cv2.VideoCapture(str(w/'tail-soft.mp4'));hard=cv2.VideoCapture(str(w/'tail-hard.mp4'))
    out=w/'push';out.mkdir(exist_ok=True)
    cmd=[ff,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-framerate','60','-i','-','-an','-vf','setsar=1','-pix_fmt','argb','-c:v','qtrle','-threads','2','-movflags','+faststart',w/hudname]
    from contextlib import nullcontext
    with (nullcontext(None) if (w/hudname).exists() else sp.Popen(cmd,stdin=sp.PIPE)) as enc:
        for k in range(push):
            ok,l=soft.read();ok2,r=hard.read();assert ok and ok2
            l[:,-2:,:]=221
            outgoing=np.hstack([l,r[:,480:1440]])
            page=cv2.imread(str(w/'frames'/f'f{k:04}.jpg'))
            assert page is not None
            d=shift(k);video=np.hstack([outgoing[:,d:],page[:,:d]])
            assert cv2.imwrite(str(out/f'f{k:04}.jpg'),video,[cv2.IMWRITE_JPEG_QUALITY,98])
            if enc is not None:
                alpha=np.zeros_like(overlay)
                alpha[:,:1920-d]=overlay[:,d:];enc.stdin.write(alpha.tobytes())
        if enc is not None:
            enc.stdin.close();assert enc.wait()==0
    soft.release();hard.release();link(hudname,push,True)

def encode():
    for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
        if i<2 and (media/names[i]).exists():
            link(names[i],b-a)
            continue
        folder=w/'frames'
        if i==0:
            folder=w/'push'
            for k in range(push,b):
                f=f'f{k:04}.jpg'
                if not (folder/f).exists():os.link(w/'frames'/f,folder/f)
        cmd=[ff,'-loglevel','error','-y','-framerate','60','-start_number',str(a),'-i',folder/'f%04d.jpg','-frames:v',str(b-a),'-an',
             '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-crf','14',
             '-preset','fast','-threads','6','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',w/names[i]]
        sp.run(cmd,check=True);link(names[i],b-a)

def prepare():
    rows=[[a+base,b+base,n,'',0] for a,b,n in zip(bounds,bounds[1:],names)]
    rows.insert(1,[base,base+push,hudname,'',1])
    (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    source=(prev/'install.jsx').read_text('utf-8-sig').replace(prev.name,w.name)
    source=source.replace('第七节_偏心翻转门出口体素碎裂示意.mp4','第七节_低速软硬材料完全出门后跟随五秒.mp4')
    (w/'install.jsx').write_text(source,'utf-8-sig')
    source=(prev/'preview.jsx').read_text('utf-8-sig').replace(prev.name,w.name).replace('120455','121289').replace('119105','120455')
    (w/'preview.jsx').write_text(source.replace('premiere-review.mp4','premiere-speed-form.mp4'),'utf-8-sig')
    source=(prev/'relink-stress.jsx').read_text('utf-8-sig').replace(prev.name,w.name)
    source=source.replace('纯应力','门心速度').replace('应力着色修改前.prproj','代入门心速度前.prproj')
    source=source.replace('if (row[4] !== 0) continue;', 'if (row[4] !== 0 || row[0] !== 120933) continue;')
    (w/'relink-profile.jsx').write_text(source,'utf-8-sig')

if __name__=='__main__':
    prepare();transition();encode()
