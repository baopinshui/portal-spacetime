from nullview import *
import plot
from plot import ft,amber,sky,ink,teal,origin,sx,sy
# Normalize d(lambda)/d(tau_local)=1 at the first upper-mouth emergence.
# The upper-mouth return time is a contraction with fixed point L/c.
# On lap j local photon frequency at a given height grows by B**j.
face_time=A*log(U/D)/C
tube_time=a*float(weights@(1/lapse(a*nodes)))/C
out_step=(U-D)*(U+D)/(2*U*C)
tube_step=a*float(weights@lapse(a*nodes))*A/(U*C)
step=out_step+tube_step
limit=step*B/(B-1)
assert abs((face_time+tube_time)/(B-1)-L/C)<1e-12
begin=489
end=922
def motion(k):
    if k>=end:return None
    # Keep each lap's original frame boundary. The last exterior sample hits
    # the entrance and the next frame opens at the exit; the skipped throat
    # still contributes to the displayed affine length.
    k=max(k,begin)
    i=math.floor(log((end-begin)/(end-k))/log(B))
    q=B**(-i)
    first=end-math.floor((end-begin)*q)
    last=end-math.floor((end-begin)*q/B)-1
    local=out_step*(k-first)/(last-first) if last>first else 0.
    r=math.sqrt(U*U-2*U*C*local)
    t=L/C*(1-q)+A*log(U/r)/C
    return i,r-A,t,limit*(1-q)+local*q
def xy(h,t):return np.array([origin[0]+sx*h,origin[1]-sy*t])
@lru_cache(1)
def background():
    # Render the same desk at twice delivery resolution to retain the edges when moving in.
    raw=Image.open(prior/'desk/222.png').convert('RGB').resize((3840,2160),Image.Resampling.BICUBIC)
    p=plot.paper()
    raw.paste(p,(960,0))
    return np.array(raw)
def view(k):
    p=motion(k)
    # Keep the projected tip at the exact same pixel through the last sample.
    # Hold the last pose for six frames, then pull back from that pose.
    anchor=xy(*(p if p else motion(end-1))[1:3])
    u=smooth(k,518,649)*(1-smooth(k,end+6,992))
    z=1+1.16*u
    aim=anchor if u==1 else np.array([480.,540.])+(anchor-[480,540])*u
    return p,aim,z
def point(d,x,y,r,fill,border=None):
    d.ellipse((x-r,y-r,x+r,y+r),fill=fill,outline=border,width=3)
def lab(d,x,y,txt,size,anchor='mm',col=ink,outline=3):
    d.text((round(x),round(y)),txt,font=ft(size),anchor=anchor,fill=col,stroke_width=outline,stroke_fill=(253,248,230))
def draw(k):
    p,aim,z=view(k)
    shift=np.array([480.,540.])-aim*z
    def coord(pt):return tuple(np.rint((pt*z+shift)*2).astype(int))
    def project(h,t):return coord(xy(h,t))
    trans=np.array([[z,0,2*(shift[0]-z*480)],[0,z,2*shift[1]]])
    if z==1:img=Image.fromarray(background()[:,960:2880].copy())
    # The uppermost shots use at most 69 px of the 72 px plain desk margin.
    else:img=Image.fromarray(cv2.warpAffine(background(),trans,(1920,2160),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101))
    d=ImageDraw.Draw(img,'RGBA')
    def line(i,stop):
        x0=U if stop is None else min(U,A+stop)
        rr=np.linspace(U,D if stop is None else x0,170)
        t=L/C*(1-B**(-i))+A*np.log(U/rr)/C
        return list(map(tuple,np.rint((np.column_stack((origin[0]+sx*(rr-A),origin[1]-sy*t))*z+shift)*2).astype(int)))
    if k>=begin:
        trips=p[0] if p else 14
        for i in range(trips):
            a=line(i,None)
            d.line(a,fill=ink,width=round(6.5*z),joint='curve')
            for pos,col in [(a[0],sky),(a[-1],amber)]:point(d,*pos,round(10*z),col)
        if p:
            i,h,t,affine_value=p
            pts=line(i,h)
            d.line(pts,fill=(0,112,142),width=round(8.3*z),joint='curve')
            point(d,*pts[0],round(11*z),sky)
            x,y=pts[-1]
            c=(25,51,60,255)
            yy=y-119
            xx=x+round(178-270*smooth(x,1080,1430))
            d.line([(x,y),(x+(xx-x)*.36,yy+50),(xx,yy+50)],fill=c,width=4)
            dotfill=(255,201,26,255)
            point(d,x,y,round(21+3*z),dotfill,c)
            txt=f'λ = {affine_value:.3f} s'
            d.text((xx,yy),txt,font=ft(41),anchor='mm',fill=c,stroke_width=6,stroke_fill=(253,248,230,248))
    if k>=end:
        # The limiting full null generator has no single terminal height.
        u=smooth(k,end,1007)
        h=np.linspace(.3,7.7,250)
        t=(L+A*np.log(U/(h+A)))/C
        pts=[project(x,y) for x,y in zip(h,t)]
        d.line(pts,fill=(*teal,round(255*u)),width=round((4+2*u)*2*z),joint='curve')
        if k>976:
            f=smooth(k,976,1023)
            x,y=pts[122]
            c=(*teal,round(255*f))
            d.line([(x,y),(x+93,y-113),(x+150,y-113)],fill=c,width=4)
            point(d,x,y,10,c)
            col=(*ink,round(255*f))
            lab(d,x+160,y-115,'λ',40,'lm',col,0)
            lab(d,x+198,y-92,'∞',26,'lm',col,0)
            lab(d,x+256,y-115,f'≈ {limit:.3f} s',37,'lm',col,0)
    return img.resize((960,1080),Image.Resampling.LANCZOS)
if __name__=='__main__':
    print('lambda',out_step,tube_step,limit,horizon_time)
    sheet=Image.new('RGB',(1440,1296))
    for i,k in enumerate([475,517,555,595,633,660,679,703,750,779,800,831,854,871,894,909,923,959,1042,1320]):
        pic=draw(k)
        sheet.paste(pic.resize((288,324),Image.Resampling.LANCZOS),(i%5*288,i//5*324))
        if k in [679,1320]:pic.save(wd/f'chart{k}.png')
    sheet.save(wd/'path.jpg',quality=94,subsampling=0)
