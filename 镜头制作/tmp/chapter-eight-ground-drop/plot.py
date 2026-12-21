from model import *
from functools import lru_cache
from PIL import ImageFont,ImageDraw,ImageFilter
from matplotlib import get_data_path
fontpath=Path(get_data_path())/'fonts/ttf'
@lru_cache(None)
def ft(sz,ital=False):
    return ImageFont.truetype(str(fontpath/('STIXGeneralItalic.ttf' if ital else 'STIXGeneral.ttf')),sz*S)
S=2
ink=(29,44,50);amber=(217,132,0);sky=(0,135,191);teal=(0,123,148)
origin=(153,893);sx=81.;sy=272.
def xy(h,t):
    return round(S*(origin[0]+sx*h)),round(S*(origin[1]-sy*t))
def pt(x,y):return (round(S*x),round(S*y))
def label(d,x,y,txt,size,color=ink,ital=False):
    d.text(pt(x,y),txt,font=ft(size,ital),anchor='mm',fill=color)
def axis(d,x,y,u,v):
    d.line([pt(x,y),pt(u,v)],fill=ink,width=S*3)
    if x==u:d.polygon([pt(u,v-4),pt(u-6,v+17),pt(u+6,v+17)],fill=ink)
    else:d.polygon([pt(u+4,v),pt(u-17,v-6),pt(u-17,v+6)],fill=ink)
def dot(d,p,r,fill,border=None):
    x,y=p;r=round(r*S)
    d.ellipse((x-r,y-r,x+r,y+r),fill=fill,outline=border,width=2*S)
def paper():
    page=Image.open(w/'desk/222.png').convert('RGB').crop((480,0,1440,1080))
    p=page.resize((960*S,1080*S),Image.Resampling.BICUBIC)
    d=ImageDraw.Draw(p,'RGBA')
    for h in np.arange(0,8.5,.5):d.line([xy(h,-.12),xy(h,2.78)],fill=(50,91,105,54 if h%2==0 else 31),width=3 if h%2==0 else 2)
    for j in range(28):d.line([xy(-.44,j*.1),xy(8.4,j*.1)],fill=(50,91,105,52 if j%5==0 else 27),width=3 if j%5==0 else 2)
    for h,col in [(.3,amber),(7.7,sky)]:
        d.line([xy(h,0),xy(h,2.72)],fill=(*col,100),width=4*S)
    axis(d,113,893,848,893);axis(d,153,924,153,131)
    label(d,854,930,'h',48,ink,True);label(d,119,130,'t',51,ink,True)
    for h in range(0,9,2):
        d.line([xy(h,0),xy(h,-.024)],fill=ink,width=S*2)
        label(d,153+sx*h if h else 131,921,str(h),29)
    for j in range(1,6):
        d.line([xy(0,j/2),xy(-.08,j/2)],fill=ink,width=4)
        label(d,113,895-sy*j/2,'%g'%(j/2),28)
    return p
@lru_cache(1)
def paper_ink():
    p=paper()
    d=ImageDraw.Draw(p)
    for j,(begin,_,chi,K,end,_) in enumerate(center):
        t=np.linspace(begin/5,end/5,201)
        h=K/np.cosh(t*5/A+chi)-A
        assert abs(h[0]-(7.7 if j else 3))<1e-8 and abs(h[-1]-.3)<1e-8
        pts=[xy(u,v) for u,v in zip(h,t)]
        d.line(pts,fill=ink,width=S*4,joint='curve')
        if j>0:dot(d,pts[0],5.5,sky)
        dot(d,pts[-1],5.5,amber)
    dot(d,xy(Z,0),6,ink)
    return p
@lru_cache(1)
def clean():return paper()
def jump(im,k,t):
    # The entry and the earlier reappearance of the same event pair.
    j=max((i for i,r in enumerate(center[:-1]) if t>=r[4]/5),default=-1)
    if j<0:return
    a=center[j,4]/5;b=center[j+1,0]/5
    x1,y1=xy(.3,a);x2,y2=xy(7.7,b)
    d=ImageDraw.Draw(im,'RGBA')
    xx=822*S
    for x,y in [(x1,y1),(x2,y2)]:
        for h in range(x+9*S,xx-5*S,14*S):
            d.line([(h,y),(min(xx-4*S,h+8*S),y)],fill=(*teal,169),width=S*2)
    d.line([(xx,y1),(xx,y2)],fill=teal,width=S*3)
    for y,q in [(y1,1),(y2,-1)]:
        d.polygon([(xx,y),(xx-6*S,y+q*15*S),(xx+6*S,y+q*15*S)],fill=teal)
    label(d,862,(y1+y2)/(2*S),'Δt',35,teal,True)
    dot(d,(x1,y1),7,amber,ink);dot(d,(x2,y2),7,sky,ink)
def page(k):
    t=timing(k)
    p=clean().copy()
    d=ImageDraw.Draw(p,'RGBA')
    y=xy(0,t)[1]
    box=(0,y,p.width,p.height)
    p.paste(paper_ink().crop(box),box)
    d.line([xy(.0,t),xy(8.,t)],fill=(*teal,161),width=4)
    jump(p,k,t)
    pts=[]
    for begin,_,chi,K,end,_ in center:
        if begin<=t*C<=end:
            h=K/cosh(t*C/A+chi)-A
            x,y=xy(h,t)
            if not pts or abs(x-pts[-1][0])>=8*S:pts.append((x,y))
    for p0 in pts:dot(d,p0,9,(255,190,31),ink)
    return p.resize((960,1080),Image.Resampling.LANCZOS)
if __name__=='__main__':
    out=Image.new('RGB',(1440,1080))
    for i,k in enumerate([510,775,960,1130,1343,1594]):
        out.paste(page(k).resize((480,540),Image.Resampling.LANCZOS),(i%3*480,i//3*540))
    out.save(w/'chart.jpg',quality=95,subsampling=0)
