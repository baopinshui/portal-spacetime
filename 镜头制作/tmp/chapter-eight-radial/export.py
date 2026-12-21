from solid import *
from produce import encode,caption,gravity,punctuate,short_in,short_out,verify
name='第八节_标题撞墙_零重力放射冲量'
preview=root/(name+'_预览.mp4')
sideview=root/(name+'_侧面慢放.mp4')
detail=root/(name+'_正面慢放.mp4')
slow_in=-10
slow_out=65
def normal(rd):
    rd.setcamera(False)
    old=edit.decode(program,short_in-edit.start,anchor-short_in,size)
    wallvid=edit.decode(base,inFrame-edit.start,anchor-inFrame+rd.br.last,size)
    dest=gravity(short_out-edit.end)
    exact=cv2.imdecode(np.fromfile(edit.w/'ref-124029.png',np.uint8),cv2.IMREAD_COLOR)
    t0=perf_counter()
    captions={}
    with encode(preview,short_out-short_in,13) as out:
        for f in range(short_in,short_out):
            k=f-anchor
            if k<0:ref=next(old)
            if f<inFrame:pic=ref
            elif k<rd.br.last:
                mat=wallFrame(next(wallvid),k)
                samples=1 if k<8 else 13 if k<14 else 29 if k<21 else 69 if k<39 else 43 if k<45 else 17
                pic=mat if k<7 else rd.draw(k,mat,samples,.46)
                if k<7:punctuate(pic,k)
                if k<0:caption(pic,ref)
            elif k<278:
                if k<73:pic=rd.draw(k)
                else:
                    tag=word(k)
                    if tag not in captions:captions[tag]=rd.draw(k)
                    pic=captions[tag]
                if k>=254:
                    # The same dissolve timing as the Premiere title track.
                    w=smooth(254,277,k)
                    pic=cv2.addWeighted(pic,1.-w,held(),w,0)
            elif f<edit.end:
                pic=backdrop(k).copy()
                if f>=edit.speech:caption(pic,exact)
            else:
                pic=next(dest)
                caption(pic,exact)
            out.write(pic.data)
            if k in [8,15,22,29,36,44,55,108,121,278,388]:print('preview',k,round(perf_counter()-t0,2),flush=True)
    for gen in [old,wallvid,dest]:assert next(gen,None) is None
def slow(rd,side):
    t0=perf_counter()
    rd.setcamera(side)
    dst=sideview if side else detail
    wallvid=edit.decode(base,anchor+slow_in-edit.start,slow_out-slow_in+1,size)
    a=wallFrame(next(wallvid),slow_in)
    with encode(dst,(slow_out-slow_in)*4,13) as out:
        for i,im in enumerate(wallvid,slow_in):
            b=wallFrame(im,i+1)
            for j in range(4):
                t=j/4.
                k=i+t
                mat=cv2.addWeighted(a,1.-t,b,t,0)
                if side:
                    rd.setcamera(True,k)
                    pic=rd.draw(k,cv2.convertScaleAbs(mat,alpha=1./(.42+.58*release(k))),5 if 10<=k<=47 else 3,.115)
                elif k<7:
                    pic=mat
                    punctuate(pic,k)
                else:
                    samples=1 if k<9 or k>53 else 6 if k<19 else 18 if k<=40 else 9
                    pic=rd.draw(k,mat,samples,.115)
                out.write(pic.data)
            a=b
            if i%15==0:print(dst.name,i,round(perf_counter()-t0,2),flush=True)
if __name__=='__main__':
    rd=World()
    for arg in sys.argv[1:]:
        if arg=='normal':normal(rd)
        if arg=='detail':slow(rd,False)
        if arg=='side':slow(rd,True)
