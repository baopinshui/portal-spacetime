from pathlib import Path
import json
import os
import subprocess as sp
import sys
import numpy as np
from PIL import Image
w=Path(__file__).resolve().parent
src=w.parent/'chapter-seven-center-pull'
sys.path.insert(0,str(w.parent/'film-parameter-overlay'))
from make import line_image,ff
probe=ff.with_name('ffprobe.exe')
def run(args):sp.run([ff,'-v','error','-y',*args],check=True)
def read(path,start,count):
    return sp.check_output([ff,'-v','error','-ss',str(start/60),'-i',path,'-frames:v',str(count),'-pix_fmt','yuv420p','-f','rawvideo','-'])
video='第七节_双机位重看介质方块出射.mp4'
push='第七节_从下上推双机位.mp4'
labels='第七节_双机位介质参数与应力色标.mov'
label_push='第七节_上推双机位参数与应力色标.mov'
enc=['-c:v','libx264','-crf','15','-preset','fast','-threads','4','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart']
alpha=['-c:v','qtrle','-pix_fmt','argb','-threads','2']
W,H=1920,1080
N=36
run(['-i',w/'left.mp4','-i',w/'right.mp4','-filter_complex','[0:v]crop=960:1080:480:0[l];[1:v]crop=960:1080:480:0[r];[l][r]hstack=inputs=2,drawbox=x=959:y=0:w=2:h=ih:color=white@0.85:t=fill,setsar=1[v]','-map','[v]','-an','-frames:v','360',*enc,w/video])
old=Image.open(src/'params.png').convert('RGBA')
new=old.copy()
new.alpha_composite(line_image('相机四速：跟随实际位移',(255,255,255)),(960+13,165+32))
new.save(w/'分屏参数.png')
run(['-loop','1','-framerate','60','-i',w/'分屏参数.png','-frames:v','360',*alpha,w/labels])
# The former edit has three frames after the chosen start. Use their original
# pixels, then continue its simulation at the same speed as it leaves the frame.
prev=read(src/'五秒从全景起/全景五秒.mp4',297,3)+read(w/'previous.mp4',3,N-3)
base=read(w/video,0,1)
stride=W*H*3//2
assert len(base)==stride and len(prev)==N*stride
def planes(data):
    a=np.frombuffer(data,np.uint8)
    size=W*H
    return [a[:size].reshape(H,W),a[size:size+size//4].reshape(H//2,W//2),a[size+size//4:].reshape(H//2,W//2)]
incoming=planes(base)
def pipe(dest,pix,codec):
    return sp.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt',pix,'-s','1920x1080','-r','60','-i','-','-an',*codec,w/dest],stdin=sp.PIPE)
vout=pipe(push,'yuv420p',enc)
aout=pipe(label_push,'rgba',alpha)
try:
    for k in range(N):
        t=k/N
        y=2*round(H*t**3*(10-15*t+6*t*t)/2)
        prior=planes(memoryview(prev)[k*stride:(k+1)*stride])
        for idx,(a,b) in enumerate(zip(prior,incoming)):
            dy=y if idx==0 else y//2
            vout.stdin.write(a[dy:].tobytes())
            vout.stdin.write(b[:dy].tobytes())
        layer=Image.new('RGBA',(W,H))
        layer.paste(old,(0,-y));layer.paste(new,(0,H-y))
        aout.stdin.write(layer.tobytes())
finally:
    vout.stdin.close();aout.stdin.close()
    codes=[vout.wait(),aout.wait()]
    if any(codes):raise RuntimeError(codes)
for file,count in [(push,N),(label_push,N),(video,360),(labels,360)]:
    path=w/file
    z=json.loads(sp.check_output([probe,'-v','error','-show_streams','-of','json',path]))['streams'][0]
    assert (int(z['nb_frames']),z['avg_frame_rate'],z['width'],z['height'])==(count,'60/1',W,H)
    if file.endswith('.mov'):assert z['pix_fmt']=='argb'
    output=w.parents[1]/'剪辑/视频'/file
    if not output.exists():os.link(path,output)
    assert os.path.samefile(path,output)
print('Assets validated',flush=True)
