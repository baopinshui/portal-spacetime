from slow import *
import os,re,gzip,xml.etree.ElementTree as ET
from collections import Counter
out=saved/'双向自由落体_末段慢放_字幕预览.mp4'
def prep():
    src=saved/target
    proof(src,length,(1920,1080))
    sp.run([ff,'-v','error','-xerror','-i',src,'-f','null','-'],check=True)
    if not (media/target).exists():shutil.copy2(src,media/target)
    assert src.read_bytes()==(media/target).read_bytes()
    t=(work/'timing_edit.py').read_text('utf8').replace('w=Path(__file__).resolve().parent',"w=Path(__file__).resolve().parent/'slow'").replace('root=w.parents[1]','root=w.parents[2]').replace('mark=134047','mark=134167')
    (work/'time_slow.py').write_text(t,'utf8')
    for key in ['open','close','check']:
        script=(work/(key+'.jsx')).read_text('utf-8-sig').replace(work.as_posix()+'/',saved.as_posix()+'/')
        if key=='check':
            script=re.sub(r'var samples=\[.*?\]','var samples='+str([origin-1]+[origin+n for n in ref]+[finish]),script)
        (saved/(key+'.jsx')).write_text(script,'utf-8-sig')
    shutil.copy2(work/'live.ps1',saved/'live.ps1')
    (saved/'edits.json').write_text(json.dumps([[origin,finish,target,'',0]],ensure_ascii=False),'utf8')
    script=(work/'install.jsx').read_text('utf-8-sig').replace(work.as_posix()+'/',saved.as_posix()+'/')
    script=script[:script.index('    var previous=')]+script[script.index('    var already='):]
    script=script.replace('for(var v=0;v<sequence.videoTracks.numTracks;v++) if(clips(v,begin,end).length)',"""var original=clips(0,begin,end);
    if(original.length!==1||!matches(original[0],[0,133910,134167,'第八节_双向自由落体至固有时极限.mp4']))throw Error('原画面或范围有变');
    var keep=original[0].projectItem;
    for(var v=1;v<sequence.videoTracks.numTracks;v++) if(clips(v,begin,end).length)""")
    script=script.replace("sequence.setPlayerPosition(cursor);save();throw e;", "if(!clips(0,begin,end).length)sequence.videoTracks[0].overwriteClip(keep,String(begin*ticks));sequence.setPlayerPosition(cursor);save();throw e;")
    (saved/'install.jsx').write_text(script,'utf-8-sig')
def review():
    import preview as player
    seq=saved/'concat.txt'
    seq.write_text(''.join("file '"+(media/n).as_posix()+"'\n" for n in [names[0],target]),'utf8')
    args=['-f','concat','-safe','0','-i',seq,'-i',media/names[2],'-i',work/'cap.png']
    player.encode(args,"[0:v][1:v]overlay=0:0:eof_action=pass:repeatlast=0[bg];[bg][2:v]overlay=0:960",release+length,out)
def verify():
    import time_slow as te
    code=(work.parent/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
    exec(code[code.index('def contents'):code.index('def alpha')],globals())
    old=saved/'before-timing.prproj'
    want=te.shift(te.captions(old))
    assert te.captions(te.project)==want and te.srt.read_bytes()==te.srt_bytes(want)
    timed=contents(saved/'before.prproj');original=contents(old)
    assert all(e[1]=='CaptionDataClipTrack' for e in list(timed-original)+list(original-timed))
    new=contents(te.project)
    assert new-timed==Counter([video_row(0,origin,finish,target)])
    assert timed-new==Counter([video_row(0,origin,134167,names[1])])
    print('one V1 replacement; all 530 captions verified',want[476:478],want[-1])
    def pic(n):return np.asarray(Image.open(saved/f'pr-{origin+n}.png').convert('RGB').resize((480,270),Image.Resampling.LANCZOS))
    missing=[n for n in [-1]+ref+[length] if not (saved/f'pr-{origin+n}.png').exists()]
    if missing:
        script=(saved/'check.jsx').read_text('utf-8-sig')
        (saved/'more.jsx').write_text(re.sub(r'var samples=\[.*?\]','var samples='+str([origin+n for n in missing]),script),'utf-8-sig')
        raise ValueError(missing)
    err=[(cv2.absdiff(pic(n)[:236],np.asarray(Image.open(saved/f'ref{n}.png'))[:236]).mean(),n) for n in ref]
    print('max MAE',max(err))
    assert max(err)[0]<4
    assert pic(length)[:230].max()==0
    sel=[-1,0,59,228,229,257,287,319,335,355,369,376]
    Image.fromarray(np.vstack([np.hstack([pic(n) for n in sel[i:i+3]]) for i in range(0,12,3)])).save(saved/'timeline.jpg',quality=96)
    opts="select='"+'+'.join('eq(n,'+str(n+release)+')' for n in sel)+"',scale=480:270:in_color_matrix=bt709"
    buf=sp.check_output([ff,'-v','error','-xerror','-i',out,'-vf',opts,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
    arr=np.frombuffer(buf,np.uint8).reshape(len(sel),270,480,3)
    diff=[cv2.absdiff(p,pic(n)).mean() for p,n in zip(arr,sel)]
    print('preview max',max(diff))
    assert max(diff)<5
if __name__=='__main__':globals()[sys.argv[1]]()
