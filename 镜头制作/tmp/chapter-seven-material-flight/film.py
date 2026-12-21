from pathlib import Path
import sys,cv2,numpy as np,subprocess,imageio_ffmpeg,importlib.util
w=Path(__file__).resolve().parent;old=w.parent/'chapter-six-outline-return';dest=w.parents[1]/'剪辑/视频'
spec=importlib.util.spec_from_file_location('source_cards',old/'film_orbit.py');cards=importlib.util.module_from_spec(spec);spec.loader.exec_module(cards)
W,H=1920,1080
clips={'orbit':('第六节_双门竖直环绕与俯冲准备.mp4',0,426),'title':('第七节_俯冲切入与材料坐标标题.mp4',426,1151),'depart':('第七节_凝胶飞远与回望空门.mp4',1151,1507)}
def get(which,i):
 im=cv2.imread(str(w/which/f'f{i:04}.png'));assert im is not None,(which,i);return im
def composition(bg):
 rgba=cards.foreground;mask=rgba[:,:,3];opaque=mask==255;mix=(mask>0)&~opaque
 bg[opaque]=rgba[:,:,:3][opaque]
 alpha=mask[mix,None]/255.
 bg[mix]=np.rint(bg[mix]*(1-alpha)+rgba[:,:,:3][mix]*alpha).astype('uint8')
 return bg
def plate(i):
 low=cv2.GaussianBlur(get('orbit',i),(0,0),6,borderType=cv2.BORDER_REPLICATE)
 return composition(cv2.resize(low,(W,H),interpolation=cv2.INTER_CUBIC)[:,:,::-1].copy())
cards.plate=plate
def frame(which,i):
 if which=='orbit':return cards.frame(i)
 bg=get(which,min(i,946) if which=='title' else i)[:,:,::-1].copy()
 r=i-426
 if which=='title' and r<55:
    low=cv2.resize(bg,(960,540),interpolation=cv2.INTER_AREA)
    blur=1-cards.ease((r-5)/49)
    if blur>0:
       low=cv2.GaussianBlur(low,(0,0),max(.1,blur*6),borderType=cv2.BORDER_REPLICATE)
       weight=min(1,blur*3);bg=cv2.addWeighted(bg,1-weight,cv2.resize(low,(W,H),interpolation=cv2.INTER_CUBIC),weight,0)
    fade=1-cards.ease(r/36)
    if fade>0:
       layers=composition(bg.copy());cards.glyph_painter(layers,425,1,cards.center)
       bg=cv2.addWeighted(bg,1-fade,layers,fade,0)
 return bg
def encode(which):
 name,start,end=clips[which];result=w/name
 cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','60','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','8','-crf','15','-g','120','-preset','fast','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(result)]
 with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
    for i in range(start,end):
       if which!='title' or i<=946:data=frame(which,i).tobytes()
       p.stdin.write(data)
    p.stdin.close();assert p.wait()==0
 cap=cv2.VideoCapture(str(result));assert [cap.get(i) for i in [7,3,4,5]]==[end-start,1920,1080,60];cap.release()
 assert not (dest/name).exists();result.replace(dest/name)
if __name__=='__main__':encode(sys.argv[1])
