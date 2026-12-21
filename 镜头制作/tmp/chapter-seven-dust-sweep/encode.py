from pathlib import Path
import os,sys,subprocess,json,time
import numpy as np,cv2,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont

w=Path(__file__).resolve().parent
prev=w.parent/'chapter-seven-dust-speed'
dest=w.parents[1]/'剪辑/视频'
prep='第七节_尘埃推导环绕至翻转预位.mp4'
flight='第七节_A门扫过尘埃共速出射_局部应变.mp4'

def bar():
    peak=json.loads((w/'strain-flight/scene.json').read_text())['range']*100
    im=Image.new('RGBA',(345,108));d=ImageDraw.Draw(im)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',29)
    small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
    def text(x,y,s,font,anchor='lt'):
        d.text((x,y),s,font=font,anchor=anchor,fill='white',stroke_width=2,stroke_fill=(32,38,47))
    text(20,9,'应变 / %',font)
    l,r,y=23,276,56
    d.rectangle((l-1,y-1,r+1,y+14),outline=(235,241,246),width=2)
    for x in range(l,r+1):
        u=(x-l)/(r-l)
        col=np.clip(1.5-np.abs(4*u-np.array([3,2,1])),0,1)**(1/2.2)
        d.line((x,y,x,y+12),fill=tuple(np.rint(col*255).astype(int)))
    for x,v in ((l,0),((l+r)//2,peak/2),(r,peak)):
        text(x,y+18,format(v,'.2f') if v else '0',small,'mt')
    im.save(w/'strain-legend.png')

def encode(mode):
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    lead=mode=='prep';n=1291 if lead else 743;first=0 if lead else 1291;folder=w/('native' if lead else 'strain-flight')
    if lead:
        for i in range(630):
            p=folder/f'f{i:04}.png'
            if not p.exists():os.link(prev/'native'/p.name,p)
    name=prep if lead else flight
    args=[ff,'-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate','60','-vcodec','png','-i','pipe:0']
    convert='scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1'
    if lead:args+=['-vf',convert]
    else:
        bar()
        # Start the strain scale on the existing color explanation cue.
        args+=['-loop','1','-framerate','60','-i',str(w/'strain-legend.png'),'-filter_complex',
               '[1:v]format=rgba,fade=t=in:s=556:n=12:alpha=1[bar];[0:v][bar]overlay=x=42:y=32:format=rgb,'+convert+'[v]','-map','[v]']
    args+=['-frames:v',str(n),'-an','-c:v','libx264','-threads','8','-preset','fast','-crf','15','-g','120','-pix_fmt','yuv420p',
           '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(w/name)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as process:
        try:
            for i in range(first,first+n):
                frame=folder/f'f{i:04}.png'
                deadline=time.monotonic()+150
                while True:
                    if frame.is_file():
                        data=frame.read_bytes()
                        if len(data)>12000 and data[-8:]==b'IEND\xaeB`\x82':break
                    if time.monotonic()>deadline:raise TimeoutError(frame)
                    time.sleep(.35)
                process.stdin.write(data)
            process.stdin.close()
            if process.wait()!=0:raise RuntimeError('Video encoder failed')
        except BaseException:
            process.kill()
            raise
    cap=cv2.VideoCapture(str(w/name));assert [cap.get(k) for k in (3,4,5,7)]==[1920,1080,60,n];cap.release()
    assert not (dest/name).exists()
    (w/name).replace(dest/name)

if __name__=='__main__':encode(sys.argv[1])
