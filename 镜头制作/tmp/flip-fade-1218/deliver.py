from render import *
import cv2,numpy as np
sys.path.insert(0,str(w.parent/'chapter-eight-title'))
import recap as r
out=root/'视频输出'/'超光速翻转门_频移渐变打样'
out.mkdir(parents=True,exist_ok=True)
def write(p,image):
 assert cv2.imwrite(str(p),image,[cv2.IMWRITE_PNG_COMPRESSION,4])
def caption(im,txt):
 font="C\\:/Windows/Fonts/msyhbd.ttc"
 filt="drawtext=fontfile='"+font+"':text='"+txt+"':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95"
 args=[r.ff,'-v','error','-y','-f','rawvideo','-s','1920x1080','-pix_fmt','bgr24','-i','pipe:0','-vf',filt,'-pix_fmt','bgr24','-frames:v','1','-f','rawvideo','pipe:1']
 return np.frombuffer(sp.check_output(args,input=im.tobytes(),cwd=w),np.uint8).reshape(im.shape)
small=[]
both=[]
for i,(n,h,c,k,t) in enumerate(shots):
 d=w/('new-'+n)
 old=w/('old-'+n)/'proof'/f'f{k:04}.png'
 current=d/'proof'/f'f{k:04}.png'
 final=d/'interior/768-4096-0.png'
 side=next((r.media/'v3.3场景参数').glob(['*74d7d993.mov','*ae26e9db.mov'][i]))
 layer,=r.decode(side,k,1,(600,460),True)
 if i: meter,=r.decode(r.media/'逐帧无损/第六节_相机固有时坐标时与潮汐力.mov',k,1,(1920,1080),True)
 def composite(p):
    img=cv2.imread(str(p))
    r.overlay(img[156:616,:600],layer,True)
    if i:r.overlay(img,meter,True)
    return caption(img,['而右侧则保持正常。','这和黑洞视界很相似，然而此处我们局部标架下感到的曲率也会发散，'][i])
 oldSample=composite(old)
 newSample=composite(final)
 write(out/(t+'.png'),newSample)
 write(out/(t+'_净画面.png'),cv2.imread(str(final)))
 if i:write(out/(t+'_默认追踪诊断.png'),composite(current))
 small.append(cv2.resize(newSample,(832,468),interpolation=cv2.INTER_AREA))
 both.append(np.hstack([oldSample,newSample]))
write(out/'左原版_右新版.png',np.vstack(both))
write(w/'qc.png',np.vstack(small))
print(out)
