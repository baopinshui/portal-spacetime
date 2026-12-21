from chapter import *
import math,time
import motion
motion.next2=next2
# Match the camera, wall brightness and frame selection of the existing pullback.
def box(k):
    z,cx,cy=edit.camera(edit.start+k)
    left=960+1920*z*(-cx-.5);top=540+1080*z*(-cy-.5)
    return tuple(round(float(x)) for x in (left,top,left+1920*z,top+1080*z))
assert tuple(m.grid()[192])==box(884)
assert box(0)==(0,0,1920,1080)
def gain(k):
    f=edit.start+k
    return 1-(.46*edit.ease(edit.metric-16,edit.metric+10,f)+.12*edit.ease(edit.question-8,edit.question+20,f)+.14*edit.ease(edit.title-4,edit.title+18,f))
class Home:
    def __init__(self):
        self.label=still(382,hud,True)
        self.tiles=list(edit.decode(lead,229,154,size))
        self.strip=self.label[:,955:965].copy()
        # The divider embedded in the parameter layer is part of this split screen.
        self.strip[:158]=self.strip[201:202]
        self.strip[434:]=self.strip[201:202]
        self.tiny=[cv2.resize(img,edit.S,interpolation=cv2.INTER_AREA) for img in self.tiles]
    def put(self,k,wall):
        x1,y1,x2,y2=box(k)
        assert 0<=x1<x2<=1920 and 0<=y1<y2<=1080
        pos=153*(.5+.5*math.cos(2*math.pi*max(0,k-17)/480))
        lo=int(pos);hi=min(153,lo+1);t=pos-lo
        small=k>=178
        bank=self.tiny if small else self.tiles
        im=cv2.addWeighted(bank[lo],1-t,bank[hi],t,0)
        if k<17:
            label=self.label.copy()
            label[:,:,3]=np.rint(label[:,:,3]*(1-edit.ease(0,17,k)))
            label[:,955:965]=self.strip
            edit.overlay(im,label,True)
        elif not small:edit.overlay(im[:,955:965],self.strip,True)
        else:
            # Resize only the central divider, preserving its subpixel coverage.
            mid=self.mid
            edit.overlay(im[:,221:227],mid,True)
        tile=cv2.resize(im,(x2-x1,y2-y1),interpolation=cv2.INTER_AREA)
        if gain(k)!=1:tile=cv2.convertScaleAbs(tile,alpha=gain(k))
        wall[y1:y2,x1:x2]=tile
        return wall
    @property
    def mid(self):
        if not hasattr(self,'smallline'):
            fg=np.zeros((1080,26,4),np.uint8);fg[:,8:18]=self.strip
            self.smallline=cv2.resize(fg,(6,252),interpolation=cv2.INTER_AREA)
        return self.smallline
def preview():
    home=Home()
    ims=[]
    for k in [0,18,58,98,142,222,333,440,704,828,940,1076]:
        if k<884:im=home.put(k,still(k,m.base).copy())
        else:im=m.held().copy()
        for v,x,y,file in rows[2:]:
            if x<=k<y:edit.overlay(im,still(k-x,file,True),True)
        ims.append(cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA))
    cv2.imwrite('sample.jpg',np.vstack([np.hstack(ims[i:i+3]) for i in range(0,len(ims),3)]),[cv2.IMWRITE_JPEG_QUALITY,95])
    original=home.tiles[-1].copy();edit.overlay(original,home.label,True)
    result=home.put(0,np.zeros_like(original))
    print('first frame',cv2.absdiff(original,result).max(),cv2.absdiff(original,result).mean())
    assert np.array_equal(original,result)
def film():
    start=time.time()
    home=Home()
    cut=884
    if not a.exists():
        with output(a,cut) as sink:
            for k,bg in enumerate(edit.decode(m.base,0,cut,size)):
                frame=home.put(k,bg.copy())
                sink.write(frame.data)
                if k%200==0:print('wall',k,round(time.time()-start,1),flush=True)
        print('wall completed',time.time()-start,flush=True)
    if not b.exists():
        rd=m.Draw()
        it=edit.decode(m.base,cut,68,size)
        with output(b,402) as sink:
            for k in range(cut,1286):
                t=k-898
                if t<54:
                    old=home.put(k,next(it).copy())
                    frame=m.wall(rd,t,old)
                else:
                    frame=m.backdrop(t)
                sink.write(frame.data)
                if k in [884,901,920,938,962,1180,1285]:print('burst',k,round(time.time()-start,1),flush=True)
            assert next(it,None) is None
        print('finished',time.time()-start,flush=True)
if __name__=='__main__':
    if 'preview' in sys.argv:preview()
    if 'film' in sys.argv:film()
