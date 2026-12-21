from pathlib import Path
import json, math, subprocess, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from matplotlib import get_data_path
import imageio_ffmpeg, cv2
w=Path(__file__).resolve().parent
media=w.parents[1]/'剪辑/视频'
bg='第六节_自由飞入B门蓝移侧至测地线终点.mp4'
hud='第六节_相机固有时坐标时与潮汐力.mov'
route=json.loads((w/'route.json').read_text('utf8'))
rows=route['rows'][1:];N=len(rows);H=212
family=Path(get_data_path())/'fonts/ttf'
@lru_cache(None)
def font(k,size):
    f=(Path('C:/Windows/Fonts/msyhbd.ttc') if k=='zh' else family/('STIXGeneralItalic.ttf' if k=='ital' else 'STIXGeneral.ttf'))
    return ImageFont.truetype(str(f),size)
cream=(251,250,246,255);mint=(217,235,229,255);edge=(12,18,22,255)
def run(draw,x,baseline,tokens,color=cream):
    width=sum(font(k,s).getlength(t) for t,k,s,dy in tokens);x-=width/2
    for t,k,size,dy in tokens:
        f=font(k,size)
        draw.text((x,baseline+dy),t,font=f,fill=color,anchor='ls',stroke_width=2 if size>29 else 1,stroke_fill=edge)
        x+=f.getlength(t)
def smooth(t):
    t=min(1,max(0,t));return t*t*(3-2*t)
gradient=Image.new('RGBA',(1920,H))
gradient.putalpha(Image.fromarray(np.repeat(np.array([int(188*(1-smooth((y-92)/120))) for y in range(H)],np.uint8)[:,None],1920,axis=1)))
heads=gradient.copy();d=ImageDraw.Draw(heads)
for x,l in zip((325,960,1595),('相机固有时','坐标时','潮汐力')):
    run(d,x,49,[(l,'zh',33,0)],mint)
run(d,1595,152,[('每单位质量、单位间距','zh',24,0)],mint)
def power(log,sz=59,signs=2):
    exponent=math.floor(log)
    a=round(10**(log-exponent),signs)
    if a>=10:exponent+=1;a=1.
    return [(f'{a:.{signs}f} × 10','num',sz,0),(str(exponent).replace('-','−'),'num',round(sz*.58),-round(sz*.41))]
def readouts(k):
    a=rows[k];layer=heads.copy();d=ImageDraw.Draw(layer);end=a['terminal']
    run(d,325,112,[(f"{a['tau']:.3f}",'num',59,0),(' s','num',46,0)])
    t=[('∞','num',66,0)] if end else [(f"{a['dt']:.2f}",'num',59,0)]
    run(d,960,112,t+[(' s','num',46,0)])
    logt=a.get('logT')
    if end: n=[('∞','num',66,0)]
    elif logt is None:n=[('0','num',59,0)]
    elif -2<=logt<3:n=[(f'{10**logt:.2f}','num',59,0)]
    else:n=power(logt)
    run(d,1595,112,n+[(' s','num',46,0),('−2','num',29,-20)])
    if k>=600:
        # Shrinking proper-time differences are evaluated before rounding the main clock.
        label=Image.new('RGBA',layer.size);qd=ImageDraw.Draw(label)
        if end:l=[('0','num',30,0)]
        elif a['logRem']>=-2:l=[(f'{10**a["logRem"]:.3f}','num',30,0)]
        else:l=power(a['logRem'],30,1)
        run(qd,325,152,[('距终点  ','zh',24,0)]+l+[(' s','num',29,0)],mint)
        lg=a.get('logRate')
        if end: rate=[('∞','num',31,0)]
        elif lg<2.5:rate=[(f'{10**lg:.2f}','num',30,0)]
        else:rate=power(lg,30,1)
        run(qd,960,152,[('dt/dτ','ital',30,0),(' = ','num',29,0)]+rate,mint)
        if k<625:label.putalpha(label.getchannel('A').point(lambda n: round(n*smooth((k-600)/25))))
        layer.alpha_composite(label)
    if k<31:layer.putalpha(layer.getchannel('A').point(lambda n: round(n*smooth((k+1)/32))))
    return layer
def install(name):
    cap=cv2.VideoCapture(str(w/name));meta=[cap.get(i) for i in (7,3,4,5)];cap.release()
    assert meta==[N,1920,1080,60],(name,meta)
    assert not (media/name).exists()
    (w/name).replace(media/name)
def marks():
    with subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'1920x{H}','-r','60','-i','pipe:0','-vf','format=argb,pad=1920:1080:0:0:color=black@0','-an','-c:v','qtrle','-g','120',str(w/hud)],stdin=subprocess.PIPE) as p:
        for k in range(N):p.stdin.write(readouts(k).tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('Overlay encode failed')
    install(hud)
def background():
    assert all((w/'final-frames'/f'f{i:04}.jpg').exists() for i in range(N))
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60','-i',str(w/'final-frames/f%04d.jpg'),'-frames:v',str(N),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-preset','fast','-threads','8','-crf','16','-g','120','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(w/bg)],check=True)
    install(bg)
if __name__=='__main__':{'marks':marks,'background':background}[sys.argv[1]]()
