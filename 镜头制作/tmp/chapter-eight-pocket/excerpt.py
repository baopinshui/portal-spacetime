from pocket import *
import numpy as np
import cv2
def frames(src,t,duration,crop=None):
 n=strike-start
 vf=([f'crop={crop}'] if crop else [])+['scale=1196:866:flags=lanczos:in_color_matrix=bt709:in_range=tv:out_range=pc','format=rgb24',f'setpts=(PTS-STARTPTS)*{n/(duration*60):.11f}','fps=60','tpad=stop_mode=clone:stop=4']
 cmd=[ff,'-v','error','-ss',str(t),'-i',src,'-an','-vf',','.join(vf),'-frames:v',str(n),'-f','rawvideo','-pix_fmt','rgb24','pipe:1']
 with sp.Popen(cmd,stdout=sp.PIPE) as dec:
    for k in range(n):
        buf=dec.stdout.read(1196*866*3)
        assert len(buf)==1196*866*3,(k,n)
        im=Image.new('RGBA',(1920,1080))
        if k>6:
            alpha=round(255*ease((k-6)/32))
            im.paste((255,255,255,alpha),(359,87,1561,959))
            photo=Image.frombytes('RGB',(1196,866),buf)
            photo.putalpha(alpha)
            im.paste(photo,(362,90))
        yield im
    assert not dec.wait()
def publish():
 for a,b,name,_,v in rows:
    proof(w/name,b-a)
    out=media/name
    if not out.exists():os.link(w/name,out)
    assert os.path.samefile(w/name,out)
def preview():
 inputs=[]
 for f in names:inputs+=['-i',w/f]
 sp.run([ff,'-v','error','-y',*inputs,'-filter_complex',f'[2:v]setpts=PTS-STARTPTS+{strike-start}/60/TB[x];[0:v][1:v]overlay[ab];[ab][x]overlay,format=yuv420p','-threads','6','-c:v','libx264','-preset','veryfast','-crf','16','-movflags','faststart','-frames:v',str(end-start),w/'口袋维度引片.mp4'],check=True)
 proof(w/'口袋维度引片.mp4',end-start)
if __name__=='__main__':
 src=Path(sys.argv[1])
 encode(1,frames(src,float(sys.argv[2]),float(sys.argv[3]),sys.argv[4] if len(sys.argv)>4 else None),strike-start)
 preview()
 publish()
