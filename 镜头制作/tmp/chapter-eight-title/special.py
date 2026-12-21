from recap import *

F=(1920,1080)
def imread(path):return cv2.imdecode(np.fromfile(path,np.uint8),cv2.IMREAD_COLOR)
def store(key,n,size):
    return np.memmap(w/'cache'/(key+'.raw'),np.uint8,'w+',shape=(n,size[1],size[0],3))
def exact(frame,back):
    im=imread(w/f'ref-{frame}.png')
    im[985:]=back[985:]  # native PNG includes the editable PR caption down here
    return im
def smaller(im,size):return cv2.resize(im,size,interpolation=cv2.INTER_AREA)

def home():
    size=(1540,866)
    desk=next(decode(media/'第七节_答案_桌面虚焦.mp4',290,1,F))
    initial=exact(122742,desk)
    stamp=next(decode(media/'第七节_答案_四分之一处落印.mov',217,1,F,True))
    src=media/'Desktop 2026.11.23 - 23.44.48.06.mp4'
    pts=w/'cache/recording.raw'
    bank=np.memmap(pts,'uint8','w+',shape=(154,866,1540,3))
    for i,frame in enumerate(decode(src,242,154,size,extra='crop=1288:724:226:196,')):bank[i]=frame
    lo=store('home', (count+1)//2,S);hi=store('home-near',178,F)
    smallbank=np.array([smaller(im,(359,202)) for im in bank])
    smallbase=smaller(initial,S);smallstamp=smaller(stamp,S)
    for k in range(count):
        # Keep the stamp on the same moving portal detail throughout the pullback.
        pos=153*(.5+.5*np.cos(2*np.pi*k/480))
        low=int(pos);high=min(153,low+1);frac=pos-low
        if k<178:
            im=initial.copy()
            im[107:973,190:1730]=cv2.addWeighted(bank[low],1-frac,bank[high],frac,0)
            overlay(im,stamp)
            if k<15:im=cv2.addWeighted(initial,1-k/15,im,k/15,0)
            hi[k]=im
        if k%2==0:
            if k<178:lo[k//2]=smaller(im,S)
            else:
                tiny=smallbase.copy();tiny[25:227,44:403]=cv2.addWeighted(smallbank[low],1-frac,smallbank[high],frac,0)
                overlay(tiny,smallstamp);lo[k//2]=tiny
    hi.flush();lo.flush();del bank
    pts.unlink()

def destination():
    layer=media/'第七节_无限下落_桌面叠化上下门.mp4'
    raw=w.parent/'chapter-seven-gravity-intro/original-first-minute.mp4'
    stable=next(decode(layer,65,1,F));nextbg=next(decode(layer,58,1,F))
    exact_next=exact(124029,nextbg)
    startfilm=2100+90+33-count
    for key,n,size,step,offset in [('next',(count+1)//2,S,2,0),('next-near',178,F,1,count-178)]:
        ww,hh=size
        x,y=round(190*ww/1920),round(107*hh/1080)
        pw,ph=round(1540*ww/1920),round(866*hh/1080)
        pad=max(1,round(3*ww/1920))
        arr=store(key,n,size)
        thumb=smaller(stable,size); seam=smaller(exact_next,size)
        changing=list(decode(layer,34,25,size)) if size==S else None
        tails=iter(decode(layer,34,25,size)) if size!=S else None
        for i,pic in enumerate(decode(raw,startfilm+offset,n,(pw,ph),step=step)):
            k=offset+i*step; final_index=k-count+58
            im=thumb.copy()
            if final_index>=34:
                tail=changing[final_index-34] if changing is not None else next(tails)
                f=min(1,(final_index-34)/10)
                im=cv2.addWeighted(im,1-f,tail,f,0)
            im[y-pad:y+ph+pad,x-pad:x+pw+pad]=255
            im[y:y+ph,x:x+pw]=pic
            if k>=count-5:
                t=(k-count+5)/5
                im=cv2.addWeighted(im,1-t,seam,t,0)
            arr[i]=im
        arr.flush()

if __name__=='__main__':
    if 'home' in sys.argv:home()
    if 'next' in sys.argv:destination()
    if 'metric' in sys.argv:
        make_proxy(('core',73212,348,(1600,900),1))
