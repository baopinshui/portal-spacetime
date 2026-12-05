from pathlib import Path
import math, numpy as np, cv2
from PIL import Image
from matplotlib import mathtext
from matplotlib.font_manager import FontProperties
import io,subprocess,imageio_ffmpeg,sys
D=Path('tmp/desk-curvatures')
W,H=1920,1080
BG=(26,22,19); RED=(85,99,255); GREEN=(119,218,95); WHITE=(241,242,244)
def smooth(a,b,k):
 t=np.clip((k-a)/(b-a),0,1);return t*t*(3-2*t)
def mix(a,b,t):return cv2.addWeighted(a,1-t,b,t,0)
def math_img(expr,size,color):
 f=io.BytesIO();rgb=tuple(c/255 for c in color[::-1])
 mathtext.math_to_image('$'+expr+'$',f,prop=FontProperties(size=size),dpi=100,color=rgb,format='png')
 f.seek(0);im=np.array(Image.open(f).convert('RGB'))
 # Agg composites on white. Recover glyph coverage from the darkest channel.
 i=int(np.argmin(rgb));alpha=np.round((255.-im[:,:,i])/(1-rgb[i])).clip(0,255).astype('uint8')
 return alpha,color
def label(im,tex,xy):
 mask,co=tex;hh,ww=mask.shape;x,y=map(round,xy);p=im[y:y+hh,x:x+ww];a=mask[:,:,None]/255.;p[:]=np.round(p*(1-a)+np.array(co)*a)
def textrow(im,tex,center,y,gaps):
 widths=[q[0].shape[1] for q in tex];x=center-(sum(widths)+sum(gaps))/2
 for i,q in enumerate(tex):
  label(im,q,(x,y-q[0].shape[0]/2));x+=widths[i]+(gaps[i] if i<len(gaps) else 0)
def curve(im,xy,col,width=3,closed=False):
 arr=np.round(np.array(xy)*16).astype('int32')
 cv2.polylines(im,[arr],closed,col,width,cv2.LINE_AA,shift=4)
def ball(im,p,c,r):
 cv2.circle(im,tuple(np.round(p*16).astype(int)),int(r*16),c,-1,cv2.LINE_AA,shift=4)
rad=math.pi/180; pi=math.pi; R=1.55;h=.41;a=1.
def rail(u):
 if u<0:
  phi=-pi/2+u
  return np.array([-R,0.,0.]), np.array([math.cos(phi),math.sin(phi),0.])
 return np.array([-R+u,0.,0.]), np.array([0.,-1.,0.])
z=np.array([0.,0.,1.])
def pos(u,t):
 c,n=rail(u);return c+(a-h*math.sin(t))*n+h*math.cos(t)*z
# View from inside the opening; depth-sort the cutaway towards the viewer.
eye=np.array([.38,.87,.32]);eye/=np.linalg.norm(eye)
hor=np.array([eye[1],-eye[0],0.]);hor/=np.linalg.norm(hor)
up=np.cross(hor,eye); center=np.array([-.58,-.55,0.])
def project(p):
 q=np.array(p)-center
 return np.stack((953+341*(q@hor),514-341*(q@up)),axis=-1)
lo=-1.52; hi=3.04
us=np.r_[np.linspace(lo,0,46),np.linspace(0,hi,24)[1:]]
ts=np.linspace(0,pi,50);faces=[]
for ua,ub in zip(us,us[1:]):
 for ta,tb in zip(ts,ts[1:]):
  pt=np.array([pos(ua,ta),pos(ub,ta),pos(ub,tb),pos(ua,tb)])
  u=(ua+ub)/2;t=(ta+tb)/2;c,n=rail(u);N=np.sin(t)*n-np.cos(t)*z
  value=140+37*abs(np.dot(N,[.10,-.64,.76]))+13*np.cos(t)
  faces.append((pt.mean(axis=0)@eye,project(pt),tuple(int(value+j) for j in [4,3,0])))
base=np.empty((H,W,3),'uint8');base[:]=BG
for _,points,col in sorted(faces,key=lambda f:f[0]):
 cv2.fillConvexPoly(base,np.round(points*16).astype('int32'),col,lineType=cv2.LINE_8,shift=4)
def surfline(uvals,tvals):return project([pos(u,t) for u,t in zip(uvals,tvals)])
for u in np.r_[np.arange(-1.44,0,.24),np.arange(0,hi,.38),hi]:
 curve(base,surfline([u]*70,np.linspace(0,pi,70)),(114,107,98),2)
for t in np.linspace(0,pi,9):
 curve(base,surfline(np.linspace(lo,hi,130),[t]*130),(107,99,90),2)
for t in [0,pi]:curve(base,surfline(np.linspace(lo,hi,140),[t]*140),(197,198,198),2)
textrow(base,[math_img(r'K=',64,WHITE),math_img(r'k_1',64,RED),math_img(r'k_2',64,GREEN)],960,143,[9,9])
anno=base.copy()
def dashed(im,center,normal0,normal1,r,col):
 for s in np.arange(0,2*pi,2*pi/34):
  ts=np.linspace(s,s+2*pi/34*.61,8)
  curve(im,project([center+r*(normal0*np.cos(t)+normal1*np.sin(t)) for t in ts]),col,3)
def marker(u,cap):
 c,n=rail(u);mid=pos(u,pi/2);mcenter=c+a*n
 for r,cn,n1,n2,color in [(h,mcenter,-n,z,RED)]+([(a-h,c,n,np.cross(z,n),GREEN)] if cap else []):
  dashed(anno,cn,n1,n2,r,color)
 curve(anno,surfline([u]*68,np.linspace(.26,pi-.26,68)),RED,8)
 if cap:
  curve(anno,surfline(np.linspace(u-.39,u+.39,58),[pi/2]*58),GREEN,8)
 else:
  curve(anno,surfline(np.linspace(u-.84,u+.84,48),[pi/2]*48),GREEN,8)
 # Draw the two radii as fine spokes in the osculating planes.
 curve(anno,project([mid,mcenter]),(85,99,199),2);ball(anno,project(mcenter),(95,112,215),4)
 if cap:
  curve(anno,project([mid,c]),(96,173,86),2);ball(anno,project(c),(103,185,97),4)
 ball(anno,project(mid),(37,34,32),9);ball(anno,project(mid),WHITE,5)
 return project(mid)
left=marker(-.87,True);right=marker(2.10,False)
# Labels outside the mesh, with short leaders tied to the sampled points.
def note(point,top,x,expression):
 knee=(point[0]+x,top-24);curve(anno,[point+[2,13],knee,(knee[0]+40,top-24)],(125,131,139),2)
 tex=math_img(expression,42,WHITE);label(anno,tex,(knee[0]-34,top))
note(left,756,-93,r'K=-\frac{1}{\rho_1\rho_2}<0')
note(right,756,84,r'K=0')
# Radius labels beside the two spokes at the torus sample.
c,n=rail(-.87);mid=pos(-.87,pi/2)
for pt,sym,col,dx,dy in [((mid+c+n)/2,r'\rho_1',RED,-17,-36),((mid+c)/2,r'\rho_2',GREEN,12,-10)]:
 tex=math_img(sym,27,col);q=project(pt);px,py=round(q[0]+dx),round(q[1]+dy)
 mask=tex[0]; padded=cv2.copyMakeBorder(mask,3,3,3,3,cv2.BORDER_CONSTANT)
 label(anno,(cv2.dilate(padded,np.ones((5,5),np.uint8)),(50,44,38)),(px-3,py-3))
 label(anno,tex,(px,py))
imread=lambda p:cv2.imdecode(np.fromfile(p,dtype=np.uint8),1)
def capture(path,index):
 v=cv2.VideoCapture(str(path));assert v.isOpened();v.set(1,index);return v
prev=capture(Path('剪辑/视频/第一节_门旁测地线与平直门缘.mp4'),962);ok,old=prev.read();assert ok;prev.release()
source=Path('剪辑/视频/第一节_桌面上的传送门性质_侧视网格.mp4')
L=capture(source,5190-4339);V=capture(source,5730-4339)
def compare(k):
 im=np.empty_like(base);im[:]=BG
 for v,x,amount in [(L,44,smooth(252,284,k)),(V,1066,smooth(297,336,k))]:
  ok,frame=v.read();assert ok
  img=cv2.resize(frame,(810,456),interpolation=cv2.INTER_AREA)
  im[300:756,x:x+810]=mix(im[300:756,x:x+810],img,amount)
 # The arrow links properties rather than the individual examples inside either panel.
 t=smooth(279,323,k);pts=np.linspace(0,t,max(2,int(t*70)))
 if t>0:
  path=np.column_stack([875+168*pts,519-26*np.sin(pi*pts)])
  curve(im,path,(66,195,255),6)
  if t>.65:
   q=path[-1];curve(im,[q+[-15,-19],q,q+[-23,5]],(66,195,255),6)
 return im
def frame(k):
 if k<253:
  im=mix(base,anno,smooth(15,64,k))
  return mix(old,im,smooth(0,22,k)) if k<22 else im
 im=compare(k)
 return mix(anno,im,smooth(252,278,k)) if k<278 else im
if '--sample' in sys.argv:
 for i in [0,105,250,280,350,525]:
  out=frame(i);cv2.imencode('.jpg',cv2.resize(out,(960,540)))[1].tofile(str(D/f'p{i}.jpg'))
else:
 cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','bgr24','-video_size','1920x1080','-framerate','60','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','6','-crf','16','-preset','veryfast','-movflags','+faststart',str(D/'scene.mp4')]
 with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
  for k in range(530):enc.stdin.write(frame(k).tobytes())
  enc.stdin.close();assert enc.wait()==0



