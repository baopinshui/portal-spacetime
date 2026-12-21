from pathlib import Path
import cv2,numpy as np,subprocess as sp,imageio_ffmpeg,sys,json
from project import project,ring,cam
d=Path('tmp/paper-grid');src=Path('剪辑/视频/paper-portal.mp4');ff=imageio_ffmpeg.get_ffmpeg_exe()
H,W=1080,1920;L=H*W;cv2.setNumThreads(2)
rings=[ring(z) for z in [-.41,.41]]
def extra(n):
 out=np.zeros((H,W),'uint8')
 # Once the two collar halves are complete their common edge is interior.
 if cam[n][1]['sweep']<1:return out
 c=cam[n][0];eye=np.array(c['eye']);dire=np.array(c['target'])-eye;dire/=np.linalg.norm(dire)
 for pts in rings:
  dep=(pts-eye)@dire;visible=dep>.025
  splits=np.flatnonzero(np.diff(np.r_[False,visible,False].astype('int8'))).reshape(-1,2)
  for i,j in splits:
   if j-i<2:continue
   xy=np.round(project(n,pts[i:j])*16).astype('int32');cv2.polylines(out,[xy],False,255,4,cv2.LINE_8,4)
 return out
def correct(raw,n):
 if n<721:return raw
 m=cv2.imdecode(np.fromfile(d/f'legacy/m{n}.png',np.uint8),cv2.IMREAD_COLOR)
 assert m is not None,n
 red=m[:,:,2];gv=m[:,:,1].astype(np.int16)-m[:,:,0];y=np.frombuffer(raw,'uint8',count=L).reshape(H,W)
 u=np.frombuffer(raw,'uint8',count=L//4,offset=L).reshape(H//2,W//2)
 v=np.frombuffer(raw,'uint8',count=L//4,offset=L+L//4).reshape(H//2,W//2)
 seam=cv2.dilate(red,np.ones((7,7),np.uint8))|extra(n)
 yy,xx=np.nonzero(seam[4:-4,4:-4]);yy+=4;xx+=4
 Y=y.copy();U=u;V=v
 if len(xx):
  surround=np.sort(np.stack([y[yy+j,xx+i] for j,i in [(0,4),(0,-4),(4,0),(-4,0),(3,3),(-3,3),(3,-3),(-3,-3)]]).astype(np.int16),axis=0)
  mid=(surround[3]+surround[4]+1)//2
  defect=(mid-y[yy,xx]>3)&(surround[6]-surround[1]<17)&(mid>65)&(v[yy//2,xx//2]<147)
  Y[yy[defect],xx[defect]]=mid[defect]
 if gv.any():
  # Apply only the added parallel's coverage. Existing meridians already have pigment.
  y1,x1=np.where(gv!=0);g=gv[y1,x1].astype('float32')/255
  Y[y1,x1]=np.rint(Y[y1,x1]*(1-g)+76*g).clip(0,255).astype('uint8')
  sub=cv2.resize(gv,(W//2,H//2),interpolation=cv2.INTER_AREA);j,i=np.where(sub!=0);g=sub[j,i].astype('float32')/255
  U=u.copy();V=v.copy();U[j,i]=np.rint(u[j,i]*(1-g)+125*g).clip(0,255);V[j,i]=np.rint(v[j,i]*(1-g)+134*g).clip(0,255)
 return Y.tobytes()+U.tobytes()+V.tobytes()
if __name__=='__main__':
 out=d/'flash-fixed.mp4';dec=[ff,'-nostdin','-loglevel','error','-threads','3','-i',str(src),'-map','0:v','-f','rawvideo','-pix_fmt','yuvj420p','pipe:1']
 enc=[ff,'-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','yuvj420p','-video_size','1920x1080','-r','60','-i','pipe:0','-an','-c:v','libx264','-threads','6','-pix_fmt','yuvj420p','-qp','6','-preset','veryfast','-color_range','pc','-color_primaries','bt709','-colorspace','bt709','-color_trc','iec61966-2-1','-movflags','+faststart',str(out)]
 with sp.Popen(dec,stdout=sp.PIPE) as reader,sp.Popen(enc,stdin=sp.PIPE) as writer:
  for n in range(3240):
   raw=reader.stdout.read(L*3//2);assert len(raw)==L*3//2,n
   writer.stdin.write(correct(raw,n))
   if n%500==0:print(n,flush=True)
  writer.stdin.close();assert writer.wait()==0;assert reader.wait()==0
