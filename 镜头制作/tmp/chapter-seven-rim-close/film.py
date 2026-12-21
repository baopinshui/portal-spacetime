from pathlib import Path
import sys,os,json,subprocess,importlib.util
import cv2,numpy as np,imageio_ffmpeg
from PIL import Image,ImageFont,ImageDraw
w=Path(__file__).resolve().parent;project=w.parents[1];old=w.parent/'chapter-six-outline-return'
spec=importlib.util.spec_from_file_location('previous_cards',old/'film_orbit.py');prev=importlib.util.module_from_spec(spec);spec.loader.exec_module(prev)
name='第七节_凝胶断面推进与应力标题.mp4'
W,H=1920,1080
bg=w/'final'
def ease(x):
 x=min(1.,max(0.,x));return x**3*(10+x*(-15+6*x))
def blend(a,b,t):return cv2.addWeighted(a,1-t,b,t,0)
def overlay(im,rgba,x,y,opacity):
 roi=im[y:y+rgba.shape[0],x:x+rgba.shape[1]];alpha=rgba[:,:,3].astype('float32')*(opacity/255.)
 roi[:]=np.rint(roi*(1-alpha[:,:,None])+alpha[:,:,None]*rgba[:,:,:3]).astype('uint8')
def read(k,folder=bg):
 im=cv2.imread(str(folder/f'f{k:04}.png'));assert im is not None,(folder,k)
 if (im.shape[1],im.shape[0])!=(W,H):im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)
 return np.ascontiguousarray(im[:,:,::-1])
def frame(k):
 im=read(min(k,540))
 if k<76:
    low=cv2.resize(im,(960,540),interpolation=cv2.INTER_AREA)
    blur_amount=1-ease((k-37)/39)
    if blur_amount>0:
       blur=cv2.GaussianBlur(low,(0,0),max(.1,6.*blur_amount),borderType=cv2.BORDER_REPLICATE)
       blurred=cv2.resize(blur,(W,H),interpolation=cv2.INTER_CUBIC)
       im=blend(im,blurred,min(1,3*blur_amount))
    cards=1-ease(k/54)
    if cards>0:
       covered=im.copy();overlay(covered,prev.foreground,0,0,1)
       prev.glyph_painter(covered,425,1,prev.center);im=blend(im,covered,cards)
 if 193<=k<216:
    im=blend(read(k,w/'clear'),im,ease((k-193)/23))
 return im
def encode():
 output=w/name;path=project/'剪辑/视频'/name
 cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','60','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','8','-crf','15','-g','120','-preset','fast','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(output)]
 with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
    last=None
    for k in range(725):
        if k<=540:last=frame(k).tobytes()
        p.stdin.write(last)
    p.stdin.close();assert p.wait()==0
 cap=cv2.VideoCapture(str(output));assert [cap.get(i) for i in [7,3,4,5]]==[725,1920,1080,60];cap.release()
 assert not path.exists();output.replace(path)
if __name__=='__main__':encode()
