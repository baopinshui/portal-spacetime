from film import *
import re,shutil,os,gzip,xml.etree.ElementTree as ET
from collections import Counter
movie=work/'双门自由落体_固有时_字幕预览.mp4'
def prep():
    assert json.loads((work/'edits.json').read_text('utf8'))==rows
    for a,b,nm,_,v in rows:
        src=work/nm
        if v==0:proof(src,b-a,(1920,1080))
        sp.run([ff,'-v','error','-xerror','-i',src,'-f','null','-'],check=True)
        if not (media/nm).exists():shutil.copy2(src,media/nm)
        assert (media/nm).read_bytes()==src.read_bytes()
    for name in ['close','open','install','check']:
        file=prev/(name+('selected' if name in ['install','check'] else '')+'.jsx')
        s=file.read_text('utf-8-sig').replace((prev/'selected').as_posix(),work.as_posix()).replace(prev.as_posix(),work.as_posix())
        if name=='install':
            s=s.replace('132292','133717').replace('132040','133427').replace('!==252','!==290')
            s=s.replace('第八节_有限地面时间与光速极限_门对齐_靠近下门仰看.mp4','第八节_延拓疑问_小窗自动降曝光.mp4')
            s=s.replace('新增光线与仿射参数','新增双向自由落体')
        if name=='check':s=re.sub(r'var samples=\[.*?\]','var samples='+str([start+k for k in samples]+[start+duration]),s)
        (work/(name+'.jsx')).write_text(s,'utf-8-sig')
    s=(work/'check.jsx').read_text('utf-8-sig')
    (work/'caption.jsx').write_text(re.sub(r'var samples=\[.*?\]','var samples=['+str(start+100)+']',s),'utf-8-sig')
def preview():
    import preview as player
    cap=Image.open(work/f'pr-{start+100}.png')
    assert cap.mode=='RGBA' and cap.getbbox()[1]>961
    cap.crop((0,960,1920,1060)).save(work/'cap.png')
    seq=work/'join.txt'
    seq.write_text(''.join("file '"+n+"'\n" for n in names[:2]),'utf8')
    args=['-f','concat','-safe','0','-i',seq,'-i',work/names[2],'-i',work/'cap.png']
    player.encode(args,"[0:v][1:v]overlay=0:0:eof_action=pass:repeatlast=0[bg];[bg][2:v]overlay=0:960",duration,movie)
def verify():
    import timing_edit as te
    code=(work.parent/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
    exec(code[code.index('def contents'):code.index('def alpha')],globals())
    before=work/'before-timing.prproj'
    wanted=te.shift(te.captions(before))
    assert te.captions(te.project)==wanted and te.srt.read_bytes()==te.srt_bytes(wanted)
    timed=contents(work/'before.prproj')
    original=contents(before)
    assert all(e[1]=='CaptionDataClipTrack' for e in list(timed-original)+list(original-timed))
    assert contents(te.project)==timed+Counter(video_row(v,l,r,nm) for l,r,nm,_,v in rows)
    print('Captions and edits OK')
    def shot(k):return Image.open(work/f'pr-{start+k}.png').convert('RGB')
    def mini(k):return np.array(shot(k).resize((480,270),Image.Resampling.LANCZOS))
    missing=[k for k in samples+[duration] if not (work/f'pr-{start+k}.png').exists()]
    if missing:
        s=(work/'check.jsx').read_text('utf-8-sig')
        (work/'more.jsx').write_text(re.sub(r'var samples=\[.*?\]','var samples='+str([start+k for k in missing]),s),'utf-8-sig')
        raise ValueError(missing)
    fs=[-1,0,40,80 if 80 in samples else 90,144,193,244,311,381,427,447,449]
    img=np.vstack([np.hstack([mini(k) for k in fs[i:i+3]]) for i in range(0,12,3)])
    Image.fromarray(img).save(work/'timeline.jpg',quality=95)
    err=[(cv2.absdiff(mini(k)[:236],np.array(Image.open(work/f'ref{k}.png'))[:236]).mean(),k) for k in samples if k>=24]
    cut=cv2.absdiff(mini(-1)[:235],mini(0)[:235]).mean()
    print('max, cut',max(err),cut)
    assert max(err)[0]<4 and cut<4
    assert np.array(shot(450))[:940].max()==0
    opts="select='"+'+'.join('eq(n,'+str(k)+')' for k in [0,24,193,311,449])+"',scale=480:270:in_color_matrix=bt709"
    x=sp.check_output([ff,'-v','error','-xerror','-i',movie,'-vf',opts,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
    pic=np.frombuffer(x,np.uint8).reshape(5,270,480,3)
    diff=[cv2.absdiff(p,mini(k)).mean() for p,k in zip(pic,[0,24,193,311,449])]
    print('preview vs PR',diff)
    assert max(diff)<5
if __name__=='__main__':globals()[sys.argv[1]]()
