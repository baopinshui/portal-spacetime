from pathlib import Path
import cv2,numpy as np
w=Path(__file__).resolve().parent
W,H=1920,1080
def image(folder,i):
 p=w/folder/f'f{i:04}.png'
 return cv2.resize(cv2.imread(str(p)),(W,H),interpolation=cv2.INTER_AREA)
def samples(i):
 raw=image('noink',i);paint=image('title',i);strength=paint[:,:,2].astype(float)-raw[:,:,2]
 return cv2.cvtColor(raw,cv2.COLOR_BGR2GRAY),np.uint8(strength>60)
def test():
 xx,yy=np.meshgrid(np.arange(W,dtype='f4'),np.arange(H,dtype='f4'))
 d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);d.setFinestScale(0);d.setVariationalRefinementIterations(10)
 out=[]
 for a,b in [(905,915),(915,929),(929,940)]:
    a0,ma=samples(a);b0,mb=samples(b)
    flow=d.calc(b0,a0,None);mx=xx+flow[:,:,0];my=yy+flow[:,:,1]
    rev=d.calc(a0,b0,None);rr=cv2.remap(rev,mx,my,cv2.INTER_LINEAR)
    keep=np.linalg.norm(flow+rr,axis=2)<1.0
    warped=cv2.remap(ma,mx,my,cv2.INTER_NEAREST)
    def iou(m):return np.sum((m&mb)*keep)/np.sum((m|mb)*keep)
    print(a,b,'advected',round(iou(warped),4),'static',round(iou(ma),4),'median material displacement',round(float(np.median(np.linalg.norm(flow,axis=2)[(mb>0)&keep])),2))
    assert iou(warped)>.92 and iou(warped)>iou(ma)
    out.append(iou(warped))
 return out
if __name__=='__main__':test()
