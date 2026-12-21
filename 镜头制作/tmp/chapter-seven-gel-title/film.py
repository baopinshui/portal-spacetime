from pathlib import Path
import sys,os,json,subprocess,importlib.util
import cv2,numpy as np,imageio_ffmpeg
from PIL import Image,ImageFont,ImageDraw
w=Path(__file__).resolve().parent;project=w.parents[1];old=w.parent/'chapter-six-outline-return'
spec=importlib.util.spec_from_file_location('previous_cards',old/'film_orbit.py');prev=importlib.util.module_from_spec(spec);spec.loader.exec_module(prev)
name='第七节_凝胶法向切断与断面应力标题.mp4'
W,H=1920,1080
bg=w/'final'
def ease(x):
 x=min(1.,max(0.,x));return x**3*(10+x*(-15+6*x))
def blend(a,b,t):return cv2.addWeighted(a,1-t,b,t,0)
def legend():
 im=Image.new('RGBA',(405,133));d=ImageDraw.Draw(im)
 font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',29)
 small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
 def text(at,s,f,anchor='lt'):d.text(at,s,fill='white',stroke_width=2,stroke_fill=(32,38,47),font=f,anchor=anchor)
 text((20,10),'等效应力 / kPa',font)
 palette=np.array([[107,175,208],[160,220,223],[251,223,145],[238,116,52],[181,12,32]])
 l,r,y=23,276,58
 d.rectangle((l-1,y-1,r+1,y+14),fill=(245,248,251),outline=(38,42,48),width=1)
 for x in range(l,r+1):
    u=(x-l)/(r-l)*4;i=min(3,int(u));v=u-i;rgb=(1-v)*palette[i]+v*palette[i+1];d.line((x,y,x,y+12),fill=tuple(rgb.astype(int)))
 for x,s in [(l,'0'),((l+r)//2,'2.24'),(r,'4.48')]:text((x,y+20),s,small,'mt')
 return np.asarray(im)
bar=legend()
def overlay(im,rgba,x,y,opacity):
 roi=im[y:y+rgba.shape[0],x:x+rgba.shape[1]];alpha=rgba[:,:,3].astype('float32')*(opacity/255.)
 roi[:]=np.rint(roi*(1-alpha[:,:,None])+alpha[:,:,None]*rgba[:,:,:3]).astype('uint8')
def read(k,folder=bg):
 im=cv2.imread(str(folder/f'f{k:04}.png'));assert im is not None,(folder,k)
 if (im.shape[1],im.shape[0])!=(W,H):im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)
 return np.ascontiguousarray(im[:,:,::-1])
def frame(k):
 im=read(min(k,517))
 if k<49:
    fade=ease(k/48);low=cv2.resize(im,(960,540),interpolation=cv2.INTER_AREA)
    blur=cv2.GaussianBlur(low,(0,0),6.,borderType=cv2.BORDER_REPLICATE)
    oldim=cv2.resize(blur,(W,H),interpolation=cv2.INTER_CUBIC)
    overlay(oldim,prev.foreground,0,0,1)
    prev.glyph_painter(oldim,425,1,prev.center)
    im=blend(oldim,im,fade)
 if 193<=k<216:
    im=blend(read(k,w/'clear'),im,ease((k-193)/23))
 if k>193:overlay(im,bar,49,39,ease((k-193)/30))
 return im
def encode():
 output=w/name;path=project/'剪辑/视频'/name
 cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','60','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','8','-crf','15','-g','120','-preset','fast','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(output)]
 with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
    last=None
    for k in range(725):
        if k<=517:last=frame(k).tobytes()
        p.stdin.write(last)
    p.stdin.close();assert p.wait()==0
 cap=cv2.VideoCapture(str(output));assert [cap.get(i) for i in [7,3,4,5]]==[725,1920,1080,60];cap.release()
 assert not path.exists();output.replace(path)
if __name__=='__main__':encode()
