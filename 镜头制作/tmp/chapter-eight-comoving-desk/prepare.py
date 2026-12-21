from pathlib import Path
import os,sys,json,subprocess as sp
from PIL import Image
import numpy as np, cv2
w=Path(__file__).resolve().parent
root=w.parents[1]
prev=w.parent/'chapter-seven-potential'
media=root/'剪辑/视频'
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
fall=media/'第七节_恢复连续加速下坠.mp4'
hud=media/'第七节_持续下坠参数.mov'
def readsource():
    states=json.loads((prev/'states.json').read_text())['R']
    assert len(states)==1138
    dt=states[-1]['fallTime']-states[-2]['fallTime']
    assert abs(dt-.008)<1e-8
    rest=states[-1]
    frames=states[-2:]+[dict(time=rest['time']+i*.008,fallTime=rest['fallTime']+i*.008,sharp=True) for i in range(1,44)]
    (w/'states.json').write_text(json.dumps({'R':frames}))
    (w/'rest.scene.json').write_bytes((prev/'rest.scene.json').read_bytes())
    s=(prev/'render.cjs').read_text('utf8')
    s=s[:s.index('  const html')]+"  const file = path.resolve(dir,'../chapter-seven-potential/scene.html');\n"+s[s.index('  const profile'):]
    (w/'fall.cjs').write_text(s.replace("'frames-frequency'","'exit'"),'utf8')
    for p in [fall,hud]:
        print(p.name,sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','csv=p=0','-select_streams','v','-show_entries','stream=width,height,nb_frames,r_frame_rate,pix_fmt,color_space,color_range',p]).decode())
    sp.run([ff,'-hide_banner','-loglevel','error','-y','-sseof','-0.1','-i',hud,'-frames:v','1','-pix_fmt','rgba',w/'params.png'],check=True)
    contact=Image.new('RGB',(1280,720))
    def add(im,i):contact.paste(im.resize((640,360),Image.Resampling.LANCZOS),(i%2*640,i//2*360))
    for i,(source,k) in enumerate([(fall,503),(media/'第七节_自由落体右推桌面黄蓝双线.mp4',22),(media/'第八节_路径积分与多值引力势_末端随动.mp4',240)]):
        print(source.name)
        raw=sp.check_output([ff,'-v','error','-ss',str(k/60),'-i',source,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'])
        im=Image.frombytes('RGB',(1920,1080),raw)
        if i==0:
            im.paste(Image.open(w/'params.png'),mask=Image.open(w/'params.png').getchannel('A'))
        add(im,i)
    add(Image.open(w.parent/'chapter-seven-gravity-fall/paper-before.png'),3)
    contact.save(w/'references.jpg',quality=92)
if __name__=='__main__':readsource()

