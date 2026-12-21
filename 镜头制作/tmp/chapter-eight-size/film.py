from diagram import *
from numba import njit
import time
with np.load(w/'solid.npz') as z:pos=z['p'];stress=z['s'];tri=z['tri'];ref=z['ref']
colors=np.array([[.026,.098,.745],[.02,.63,1.],[.14,.91,.70],[1.,.88,.12],[1.,.055,.03]])
lut=np.uint8(255*np.stack([np.interp(np.linspace(0,4,2049),np.arange(5),c) for c in colors.T],1)+.5)
@njit(cache=True)
def raster(r,t,values,cmap):
 out=np.zeros((768,768,4),np.uint8)
 for i in range(len(t)):
    u,v,z=t[i]
    ax,ay=r[u]
    bx,by=r[v]
    cx,cy=r[z]
    det=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
    assert det>0
    for y in range(int(min(ay,by,cy)),int(max(ay,by,cy))+1):
        for x in range(int(min(ax,bx,cx)),int(max(ax,bx,cx))+1):
            g=((x-ax)*(cy-ay)-(y-ay)*(cx-ax))/det
            j=((bx-ax)*(y-ay)-(by-ay)*(x-ax))/det
            f=1-g-j
            if min(f,g,j)<-1.e-8:continue
            a=round((values[u]*f+values[v]*g+values[z]*j)*2048/480)
            for k in range(3):out[y,x,k]=cmap[a,k]
            out[y,x,3]=255
 return out
def block(im,idx,x):
 i=int(idx);wgt=idx-i
 p=blend(pos[i],pos[i+1],wgt)
 stressmap=blend(stress[i],stress[i+1],wgt)
 # One chart and one raster for the entire finite thickness.
 oy=round(S*p[:,1].mean())
 a=raster((p*S-[0,oy])*3+383.5,tri,stressmap,lut)
 rgba=cv2.resize(a,(256,256),interpolation=cv2.INTER_AREA)[::-1]
 base=mid-oy-128
 part=im[base:base+256,x-128:x+128]
 part[:]=cv2.add(rgba[:,:,:3],cv2.multiply(part,cv2.cvtColor(255-rgba[:,:,3],cv2.COLOR_GRAY2RGB),scale=1/255))
 grid=p.reshape(33,33,2)
 return (grid[:,-1,0]-grid[:,0,0]).min()
def bar(im):
 label(im,r'\sigma_{\rm vM}\;(\mathrm{kPa})',1390,296,39)
 im[353:716,1337:1364]=cv2.resize(lut[::-1,None],(27,363))
 path(im,[(1336,352),(1365,352),(1365,716),(1336,716)],ink,1,True)
 for j in range(5):
    y=716-j*91
    line(im,(1365,y),(1376,y),ink,2)
    label(im,str(j*120),1390,y,34,ink,1,1,1)
@lru_cache(None)
def number(n):
 return glyph(str(n),46)
def ratio(im,m):
 label(im,r'\frac{w_{\min}}{w_0}',490,516,53)
 label(im,'=',566,516,46)
 label(im,f'{m:.3f}',643,516,42,teal)
def solid(im,k):
 # Show contact during the first sentence, centre the strongest
 # compression on the words "slightly contracts", then relax.
 v=ease(k,1943,2011)
 x=round(blend(881,961,v))
 channel(im,x,246*ease(k,1920,1980))
 f=elapsed(k)
 if k>1970:
    cp=im.copy() if k<2019 else None
    m=block(im,float(f),x)
    bar(im)
    if k>2060:
        t=im.copy() if k<2101 else None
        ratio(im,m)
        if t is not None:fade(im,t,ease(k,2060,2101))
    if cp is not None:fade(im,cp,ease(k,1970,2019))
 portals(im,x,top,bot,246*ease(k,1920,1980))
elapsed=PchipInterpolator([1919,2016,2123,2240,2310,2374,2465,2550,2610,2657],[0,0,87,290,361,410,565,700,772,795])
def weyl(im,k):
 # Convention: nonmetricity is twice A times the metric.
 label(im,r'\nabla_{\lambda}g_{\mu\nu}=2A_{\lambda}\,g_{\mu\nu}',960,277,71,ink,ease(k,2657,2730))
 label(im,r'\frac{\mathrm{d}\ell}{\ell}=A_{\mu}\,\mathrm{d}x^{\mu}',960,495,65,ink,ease(k,2736,2815))
 label(im,r'\frac{\ell_{\gamma}}{\ell_0}=\exp\!\left(\,\oint_{\gamma} A_{\mu}\,\mathrm{d}x^{\mu}\right)',960,744,67,teal,ease(k,2822,2921))
def render(k):
 im=desk.copy()
 if k<796:intro(im,k)
 elif k<1919:
    chain(im,k)
    if k>1853:
        fade(im,desk,1-ease(k,1853,1919))
 elif k<2657:
    solid(im,k)
    if k>2612:fade(im,desk,1-ease(k,2612,2657))
 else:weyl(im,k)
 return im
def test():
 keys=[136,254,311,351,389,446,545,892,1006,1127,1143,1320,1476,1680,1821,2057,2160,2240,2374,2470,2592,2728,2818,2964]
 out=Image.new('RGB',(1440,270*((len(keys)+2)//3)))
 for j,k in enumerate(keys):
    frame=Image.fromarray(render(k))
    frame.save(w/f'p{k}.jpg',quality=96)
    out.paste(frame.resize((480,270)),(j%3*480,j//3*270))
 out.save(w/'story.jpg',quality=96)
if __name__=='__main__':test()
