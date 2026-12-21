"""Preview against the previous PR export, including the original caption track."""
from plate import *
import json
punct=recap.media/'第八节_问号变为感叹号.mov'
def report(path,count):
    probe=ff.with_name('ffprobe.exe')
    s=json.loads(sp.check_output([probe,'-v','error','-of','json','-select_streams','v:0',
        '-show_entries','stream=width,height,nb_frames,avg_frame_rate,duration,color_space',path]))['streams'][0]
    assert (s['width'],s['height'],s['avg_frame_rate'],int(s['nb_frames']))==(1920,1080,'60/1',count),s
    print(path.name,s,flush=True)
def nativeCaption(ref):
    # Retain the exact glyphs and black outline from the existing PR program.
    box=np.s_[984:1040,590:1296]
    patch=ref[box]
    text=np.uint8(patch[:,:,1]>158)
    edge=cv2.dilate(text,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
    weight=cv2.GaussianBlur(edge.astype(np.float32),(5,5),.55)
    weight=np.maximum(text,weight)
    weight[(patch[:,:,1]>15)&(patch[:,:,1]<145)&(cv2.dilate(text,np.ones((3,3),np.uint8))==0)]*=.24
    return box,weight[:,:,None]
def assemble():
    report(clean,recap.count)
    recap_size=recap.count
    lo,hi=start-141,start+305
    animation=iter(recap.decode(clean,lo-recap.start,hi-lo,fmt))
    marks=iter(recap.decode(punct,lo-recap.question,recap.title-lo,fmt,True))
    with movie(full,14,[first-recap.start]) as out:
        for j,ref in enumerate(recap.decode(prior,0,recap_size,fmt)):
            f=j+recap.start
            if lo<=f<hi:
                pic=next(animation).copy()
                if f<recap.title:
                    overlay=next(marks)
                    recap.overlay(pic,overlay,linear=True)
                    box,wgt=nativeCaption(ref)
                    pic[box]=np.rint(pic[box]+wgt*(ref[box].astype(np.float32)-pic[box]))
            else:pic=ref
            out.write(pic.data)
            if j%300==0:print('preview',j,flush=True)
    assert next(animation,None) is None and next(marks,None) is None
    report(full,recap_size)
    sp.run([ff,'-hide_banner','-loglevel','error','-y','-ss',f'{(first-recap.start)/60:.9f}','-i',full,
            '-map','0:v:0','-c','copy','-avoid_negative_ts','disabled','-movflags','+faststart',short],check=True)
    report(short,last-first)
def verify():
    import collections
    klist=[-172,-115,-69,-30,-8,0,14,24,43,69,90,98,104,110,119,145,170,210,226,240,248,258,274,293,313,346,376]
    ims=[]
    mads=[];prev=None
    rows=[]
    for j,pic in enumerate(recap.decode(short,0,last-first,(480,270))):
        k=j+first-start
        if k in klist:ims.append(cv2.resize(pic,(384,216),interpolation=cv2.INTER_AREA))
        if prev is not None:mads.append((k,round(float(cv2.absdiff(pic,prev).mean()),2)))
        rows.append(pic.mean())
        prev=pic
    print('motion peaks',sorted(mads,key=lambda x:-x[1])[:10],'range',min(rows),max(rows))
    print('joins',[(k,d) for k,d in mads if k in [-142,-141,-140,-12,-11,-10,282,302,303,304,305,306,319]])
    save(np.vstack([np.hstack(ims[i:i+3]) for i in range(0,len(ims),3)]),'story.jpg')
    for k in (58,165):
        pic=next(recap.decode(short,start+k-first,1,fmt))
        im=readone(start+k,clean)
        print('frame',k,np.abs(pic.astype(float)-im).mean())
        save(cv2.resize(pic,(1280,720),interpolation=cv2.INTER_AREA),f'still{k}.jpg')
    p=next(recap.decode(short,57,1,fmt))
    save(p[975:1044,533:1370],'caption.jpg')
if __name__=='__main__':
    if 'verify' not in sys.argv:assemble()
    verify()
