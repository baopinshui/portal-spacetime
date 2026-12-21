from pathlib import Path
import base64,re,sys,os,subprocess,shutil
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from numba import njit,set_num_threads
from dust_density import relative_density,impact_tables
set_num_threads(6)
from solve import OUT,dust_model
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'film-parameter-overlay'))
from glyphs import font_runs
root=w.parents[1];media=root/'剪辑/视频'
data=np.load(OUT/'碰撞历程.npz')
dust=dust_model();times=data['time_s'];solid=data['solid_xy_m'];db=data['ball_dust_xy_m'];sb=data['ball_solid_xy_m']
tri=data['triangles'];stress=data['solid_von_mises_Pa'];N=len(stress);nside=50
# Area-weighted recovery on this mesh reduces each nodal value to the mean of adjacent elements.
count=np.bincount(tri.ravel(),minlength=nside*nside)
raw=(root/'剪辑/场景模板/绿板桌面/desk.html').read_text('utf8')
color=re.search(r"const colors=Uint8Array.from\(atob\('([^']+)'\)",raw).group(1)
lut=np.frombuffer(base64.b64decode(color),np.uint8).reshape(256,4)[:,:3][:,::-1].copy()
limit=20000.;scale=229.;origin_y=310.;left_x=566.;right_x=1330.
assert stress.max()<=limit and stress.max()>limit*.94
plate=Image.open(w/'plate.png').convert('RGB')
fontpath='C:/Windows/Fonts/msyhbd.ttc'; small=ImageFont.truetype(fontpath,21);label=ImageFont.truetype(fontpath,32);number=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
pen=ImageDraw.Draw(plate);ink=(56,60,56)
for x,name in [(left_x,'尘埃'),(right_x,'连续介质')]:
 pen.text((x,103),name,font=label,anchor='mm',fill=ink)
x0,y0=1540,116;bw=197;bh=10
pen.text((x0,y0-11),'等效应力 / kPa',font=small,anchor='ls',fill=ink)
for x in range(bw):pen.line((x0+x,y0,x0+x,y0+bh),fill=tuple(lut[round(x*255/(bw-1)),::-1]))
pen.rectangle((x0-1,y0-1,x0+bw,y0+bh+1),outline=(90,89,77),width=1)
for i,x in enumerate([0,bw//2,bw-1]):
 pen.text((x0+x,y0+bh+4),str(i*10),anchor='mt',font=number,fill=ink)
density_max=1+1/dust.e
def density_ink(ratio):
 idx=int(round(np.clip((ratio-1)/(density_max-1),0.,1.)*255))
 return lut[idx][::-1],min(1.,max(0.,ratio))
bx=758;by=y0;bar_width=205
label_x=bx
for run,face in font_runs('面密度比 ρ/ρ₀',small):
 pen.text((label_x,by-11),run,font=face,anchor='ls',fill=ink)
 label_x+=face.getlength(run)
for x in range(bar_width):
 v=x/(bar_width-1)*density_max;rgb,alpha=density_ink(v)
 for yy in range(by,by+bh+1):
  paper=plate.getpixel((bx+x,yy))
  pen.point((bx+x,yy),fill=tuple(np.rint(rgb*alpha+np.array(paper)*(1-alpha)).astype(int)))
pen.rectangle((bx-1,by-1,bx+bar_width,by+bh+1),outline=(90,89,77),width=1)
for v in (0,1,2,3,density_max):
 x=bx+round(v/density_max*(bar_width-1))
 pen.line((x,by+bh+1,x,by+bh+4),fill=ink)
 pen.text((x,by+bh+5),f'{v:.2f}' if v==density_max else str(v),anchor='mt',font=number,fill=ink)
bg=cv2.cvtColor(np.array(plate),cv2.COLOR_RGB2BGR)
@njit(cache=True)
def paint_field(img,points,tris,value,colors,limit):
 for e in range(len(tris)):
  i,j,k=tris[e]
  x0,y0=points[i];x1,y1=points[j];x2,y2=points[k]
  det=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
  for yy in range(int(np.floor(min(y0,y1,y2))),int(np.ceil(max(y0,y1,y2)))+1):
   for xx in range(int(np.floor(min(x0,x1,x2))),int(np.ceil(max(x0,x1,x2)))+1):
    u=((xx-x0)*(y2-y0)-(yy-y0)*(x2-x0))/det
    v=((yy-y0)*(x1-x0)-(xx-x0)*(y1-y0))/det
    if u>=-1e-7 and v>=-1e-7 and u+v<=1.0000001:
     val=(value[i]+u*(value[j]-value[i])+v*(value[k]-value[i]))/limit
     idx=min(255,max(0,round(255*val)))
     img[yy,xx]=colors[idx]
def line(img,pts,col,width=1,closed=False):
 cv2.polylines(img,[np.rint(pts*16).astype(np.int32)],closed,col,width,cv2.LINE_AA,shift=4)
def ball(img,v,cx):
 c=tuple(np.rint(16*(v*scale+[cx,origin_y])).astype(int));r=round(.185*scale*16)
 cv2.circle(img,c,r,(55,72,77),-1,cv2.LINE_AA,4);cv2.circle(img,c,r-52,(226,238,242),-1,cv2.LINE_AA,4)
 cv2.ellipse(img,c,(r-70,r-70),0,220,279,(244,249,252),2,cv2.LINE_AA,4)
def paint_dust(img,k):
 offset=np.array([left_x,origin_y]);aa=2
 bounds=np.concatenate(dust.contours(times[k]))*scale+offset
 lo=np.floor(bounds.min(axis=0)).astype(int)-2;hi=np.ceil(bounds.max(axis=0)).astype(int)+3
 width,height=hi-lo
 xs=(lo[0]+(np.arange(width*aa)+.5)/aa-left_x)/scale
 ys=(lo[1]+(np.arange(height*aa)+.5)/aa-origin_y)/scale
 D,B=impact_tables(dust,times[k])
 ratio=relative_density(xs,ys,dust.x,db[k,1],dust.R,dust.L,D,B)
 rgb=lut[np.rint(np.clip((ratio-1)/(density_max-1),0,1)*255).astype(np.uint8)]
 opacity=np.minimum(1.,ratio)
 alpha=cv2.resize(opacity,(width,height),interpolation=cv2.INTER_AREA)
 ink=cv2.resize(rgb.astype(np.float32)*opacity[:,:,None],(width,height),interpolation=cv2.INTER_AREA)
 x,y=lo;crop=img[y:y+height,x:x+width]
 crop[:]=np.rint(crop*(1-alpha[:,:,None])+ink).clip(0,255).astype(np.uint8)
def frame(k):
 img=bg.copy()
 s=solid[k]*scale+[right_x,origin_y]
 paint_dust(img,k)
 val=sum(np.bincount(tri[:,j],weights=stress[k],minlength=nside*nside) for j in range(3))/count
 paint_field(img,s,tri,val,lut,limit)
 mesh=s.reshape(nside,nside,2)
 # A sparse material grid follows the same nodes as the stress field.
 x0=int(s[:,0].min())-4;x1=int(s[:,0].max())+5;y0=int(s[:,1].min())-4;y1=int(s[:,1].max())+5
 roi=img[y0:y1,x0:x1];tint=roi.copy();loc=mesh-[x0,y0]
 for j in [10,20,29,39]:
  line(tint,loc[j],(213,229,225));line(tint,loc[:,j],(213,229,225))
 cv2.addWeighted(tint,.24,roi,.76,0,dst=roi)
 border=np.concatenate((mesh[0],mesh[1:,-1],mesh[-1,-2::-1],mesh[-2:0:-1,0]))
 line(img,border,(105,49,33),2,True)
 ball(img,db[k],left_x);ball(img,sb[k],right_x)
 return img
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
def encode(name,images):
 temp=w/(name+'.writing.mp4')
 cmd=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-video_size','1920x1080','-framerate','60','-i','pipe:0','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-an','-c:v','libx264','-preset','fast','-crf','15','-threads','6','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',temp]
 with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
  for img in images:proc.stdin.write(img.tobytes())
  proc.stdin.close()
  if proc.wait():raise RuntimeError(name)
 dst=media/(name+'.mp4')
 temp.replace(dst)
if __name__=='__main__':
 if '--sample' in sys.argv:
  canvas=np.vstack([np.hstack([cv2.resize(frame(i),(480,270)) for i in ids]) for ids in ((0,78,145),(210,310,490))])
  cv2.imwrite(str(w/'样片.jpg'),canvas);sys.exit()
 initial=frame(0)
 encode('第七节_桌面俯视碰撞初态叠入_面密度比',(initial for _ in range(251)))
 encode('第七节_二维尘埃与弹性方块同时受撞_解析面密度',(frame(k) for k in range(213)))
 encode('第七节_尘埃散开与弹性方块应力传播_解析面密度',(frame(k) for k in range(213,491)))

