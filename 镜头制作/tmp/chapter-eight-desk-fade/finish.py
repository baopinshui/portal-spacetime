"""Two media files for Premiere, and review from actual Premiere exports."""
import json, os, sys, subprocess as sp
from pathlib import Path
from PIL import Image
from scene import here, N, start, end, switch, cut, stop
import cv2 as cv
from scene import ease,fadeout,source
def opacity(k):
    return 1-ease(k,cut,cut+fadeout)
def frame(k):
    im=cv.imread(str(here/'full'/f'{k:03d}.png'))
    assert im is not None,k
    a=opacity(k)
    if a>0:
        original=cv.imread(str(source/'full'/f'{k:03d}.png'))
        im=cv.addWeighted(original,a,im,1-a,0.)
    return im
sys.path.insert(0,str(here.parent/'film-parameter-overlay'))
from make import line_image, orange, ff
root=here.parents[1]
media=root/'剪辑'/'视频'
project=root/'剪辑'/'传送门.prproj'
tags=['第八节_自由释放与类时测地线_缓行至桌前','第八节_桌前减速与随身钟归一_拉近逆时针_椅子渐隐连续环绕']
segments=[(0,cut),(cut,N)]
pictures=[media/(name+'.mp4') for name in tags]
panelfiles=[media/'逐帧无损'/(name+'_场景参数.mov') for name in tags]
preview=root/'视频输出'/'第八节_椅子渐隐与连续绕桌_PR预览.mp4'
frames=json.loads((here/'poses.json').read_text('utf8'))
assert len(frames)==N
probe=ff.with_name('ffprobe.exe')
def verify(path,n,labels=False):
    stream,=json.loads(sp.check_output([probe,'-v','error','-of','json','-show_streams','-count_frames',path]))['streams']
    desc=[stream[k] for k in ('width','height','avg_frame_rate','nb_read_frames','codec_name','pix_fmt','start_time')]
    print(path.name,desc,flush=True)
    assert desc==[1920,1080,'60/1',str(n),'qtrle' if labels else 'h264','argb' if labels else 'yuv420p','0.000000']
    if not labels: assert stream['color_space']=='bt709'
    else:
        flags=json.loads(sp.check_output([probe,'-v','error','-select_streams','v:0','-show_entries','packet=flags','-of','json',path]))['packets']
        assert len(flags)==n and all('K' in x['flags'] for x in flags),path

def panels():
    from math import hypot
    plate=Image.new('RGBA',(320,392))
    lines=[(0,'光速：299792458 m/s'),(64,'频移：开'),(96,'光路：零测地线'),
           (136,'房间：R=9 m  H=8 m'),(168,'中心柱：R=1 m'),
           (208,'Weyl 场：自由涡')]
    for y,s in lines: plate.alpha_composite(line_image(s,(255,255,255)),(0,y))
    changes={32:-99,240:cut-1,312:cut-3}
    old={32:'相机四速：跟随实际位移',240:f"随身尺度：×{frames[cut-1]['scale']:.3f}",312:'相机速度：0.526 c'}
    for k,p in enumerate(frames[cut:],cut):
        moving=switch<=k<stop
        assert p['c']==299792458 and p['chair'] is False and p['shift'] and not p['spacelike']
        dynamic={32:'相机四速：'+('跟随实际位移' if moving else '视作静态观者'),240:f"随身尺度：×{p['scale']:.3f}"}
        if moving:
            beta=hypot(*p['p'])/hypot(1,*p['p'])
            dynamic[312]=f'相机速度：{beta:.3f} c'
        layer=plate.copy()
        if opacity(k)>0:
            row=line_image('椅子尺度：×2.000',(255,255,255)).copy()
            row.putalpha(row.getchannel('A').point(lambda x:round(x*opacity(k))))
            layer.alpha_composite(row,(0,272))
        for y,s in dynamic.items():
            if old.get(y)!=s:changes[y]=k
            f=min(1,max(0,(changes[y]+35-k)/15))
            c=tuple(round(255+f*(x-255)) for x in orange)
            line=line_image(s,c)
            assert line.width<=320
            layer.alpha_composite(line,(0,y-round(32*ease(k,cut+19,cut+43)) if y==312 else y))
        old=dynamic
        yield layer
    print('side panel',old,changes,flush=True)

def pipe(args,src):
    with sp.Popen(args,stdin=sp.PIPE) as proc:
        try:
            for data in src:proc.stdin.write(data)
        finally:proc.stdin.close()
        assert proc.wait()==0

def speed_icon(ratio):
    # 1.8e-10. Match the thick white type and keyline of the settings.
    from PIL import ImageDraw,ImageFont,ImageFilter,ImageChops
    S=6
    mask=Image.new('L',(364*S,86*S))
    pen=ImageDraw.Draw(mask)
    # Two adjacent left-pointing triangles, with the proportions of the supplied reference.
    for x in [5,40]:
        pen.polygon([(x*S,43*S),((x+35)*S,23*S),((x+35)*S,63*S)],fill=255)
    x=86*S
    mant,exp=f'{ratio:.1e}'.split('e')
    for txt,sz,baseline in [('×('+mant+' × 10',36,56),('−'+str(abs(int(exp))),23,41),(')',36,56)]:
        f=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',sz*S)
        pen.text((x,baseline*S),txt,fill=255,font=f,anchor='ls')
        x+=f.getlength(txt)+S
    mask=mask.resize((364,86),Image.Resampling.LANCZOS)
    rim=mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.65))
    shade=mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3.))
    result=Image.new('RGBA',mask.size,(1,3,13))
    result.putalpha(ImageChops.lighter(rim.point(lambda v:v*.93),shade.point(lambda v:v*.66)))
    face=Image.new('RGBA',mask.size,(255,255,255))
    face.putalpha(mask)
    result.alpha_composite(face)
    left,top,right,bottom=mask.getbbox()
    assert right<354
    return result.crop((left-9,top-16,right+9,bottom+16))

def overlays():
    for k,panel in enumerate(panels(),cut):
        layer=Image.new('RGBA',(1920,560))
        layer.paste(panel,(13,165))
        if switch<=k<stop-6:
            logo=speed_icon(frames[k]['ratio'])
            alpha=1-ease(k,stop-18,stop-6)
            logo.putalpha(logo.getchannel('A').point(lambda x:round(x*alpha)))
            layer.paste(logo,(1920-35-336,23))
        yield layer

def label_part(i,source):
    v2=panelfiles[i]
    lo,hi=segments[i]
    assert not v2.exists(),v2
    out=here/'side.mov'
    cmd=[ff,'-v','error','-xerror','-y','-f','rawvideo','-pixel_format','rgba','-video_size','1920x560','-framerate','60','-i','pipe:0',
         '-an','-vf','format=argb,pad=1920:1080:0:0:color=black@0,setsar=1','-c:v','qtrle','-g','1','-pix_fmt','argb','-threads','1',
         '-video_track_timescale','60000','-movflags','+faststart',out]
    pipe(cmd,(panel.tobytes() for panel in source))
    verify(out,hi-lo,True)
    out.rename(v2)

def labels():
    label_part(1,overlays())

def encode(n,crf=11):
    return ['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p',
            '-frames:v',str(n),'-an','-c:v','libx264','-crf',str(crf),'-preset','fast','-threads','6','-g','60',
            '-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart']

def master(i):
    v1=pictures[i]
    lo,hi=segments[i]
    assert not v1.exists(),v1
    assert (here/'full'/f'{hi-1:03d}.png').is_file()
    tmp=here/f'main-{i}.mp4'
    args=[ff,'-v','error','-xerror','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-framerate','60','-i','pipe:0']+encode(hi-lo)+[tmp]
    def render():
        for k in range(lo,hi):
            if k%120==0:print('master',k,flush=True)
            yield memoryview(frame(k))
    pipe(args,render())
    verify(tmp,hi-lo)
    tmp.rename(v1)

lead=60
if __name__=='__main__':
    for name in sys.argv[1:]:
        if name=='labels':labels()
        elif name=='master':master(1)
