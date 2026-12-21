"""Rebuild only the two 60 Hz paper shots in the current edit."""
from pathlib import Path
import sys,os,subprocess as sp
import numpy as np
import cv2
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
origin=here.parent/'chapter-seven-potential'
sys.path.insert(0,str(origin))
import paper as art
sys.path.insert(0,str(here.parent/'chapter-seven-red-wave'))
from production import ff,probe,root
media=root/'剪辑/视频'
old=['第八节_路径积分与多值引力势_固定引线.mp4','第八节_纸面数值解与力线_固定引线接续.mp4']
names=['第八节_路径积分与多值引力势_末端随动.mp4','第八节_纸面数值解与力线_末端随动接续.mp4']
begin,join,end=126122,126894,127332
dur=join-begin
assert dur==art.negative-art.start and end-join==art.replay-art.negative

# One distance coordinate continues through both pairs of identified edges.
# Integrate a smoothstep in speed only for the final arrival at P.
lengths=np.array([d[-1] for _,d in art.paths])
stops=np.r_[0.,np.cumsum(lengths)]
launch=art.timing[0][0]-art.start
land=art.timing[-1][1]-art.start
settle=27
speed=stops[-1]/(land-launch-settle/2)
pdist=art.paths[0][1][360]
assert tuple(art.paths[0][0][360])==art.p
firstP=launch+pdist/speed
crossings=launch+stops[1:3]/speed
def distance(k):
    if k<=launch:return 0.
    if k>=land:return stops[-1]
    if k<=land-settle:return speed*(k-launch)
    t=(land-k)/settle
    return stops[-1]-speed*settle*t**3*(1-.5*t)
def state(k):
    s=distance(k)
    idx=int(np.searchsorted(stops[1:3],s,side='right'))
    frac=(s-stops[idx])/lengths[idx] if k<land else 1.
    line,tip=art.partial(idx,frac)
    phi=art.g*art.metres*(art.bottom-tip[1])-idx*art.g*8
    return idx,line,tip,phi

# Keep the formula, numerical baseline, decimal, and units in paper coordinates.
digits=ImageFont.truetype(str(art.fontdir/'cambria.ttc'),32)
label=(720,590)
ink=art.ink
orange=(236,128,48)
identity=r'\Phi_{n+1}(P)-\Phi_n(P)=-gH'
eq=r'\nabla^2\Phi\simeq 0'
var=r'\Phi_{\gamma}='
unit=r'\mathrm{J/kg}'
def labels(im,k,value):
    x,y=label
    art.write(im,eq,30,x,y)
    offset=art.write(im,var,29,x,y+39)
    txt=ImageDraw.Draw(im)
    fixed=f'{value:.1f}'.replace('-','−')
    if fixed=='−0.0':fixed='0.0'
    decimal=x+offset+8+round(txt.textlength('000',font=digits))
    left,right=fixed.split('.')
    txt.text((decimal,y+61),left,font=digits,anchor='rs',fill=ink)
    txt.text((decimal,y+61),'.'+right,font=digits,anchor='ls',fill=ink)
    art.write(im,unit,24,decimal+34,y+43)
    # A separate fixed line for the original concluding identity prevents it
    # from displacing the live readout or colliding with the path.
    alpha=art.ease(art.branches-art.start+122,art.branches-art.start+140,k)
    if alpha>0:
        glyph=art.formula(identity,32)
        xx=(art.left+art.right-glyph.width)//2
        yy=779
        im.paste(ink,(xx,yy,xx+glyph.width,yy+glyph.height),glyph if alpha==1 else glyph.point(lambda c: round(c*alpha)))

def leader(tip):
    # Leave room for the units as the dot descends past the readout.
    x,y=tip
    base=label[0]+144,label[1]+14
    shoulder=base[0]+63*art.ease(554,622,y)
    # Flatten the end at P. Shorten the horizontal leg near the slits
    # so that it never lies along either gate.
    room=min(87.,(x-shoulder)*.665)
    tail=room*art.ease(5,88,min(abs(y-art.upper),abs(y-art.lower)))
    return np.array([base,(shoulder,base[1]),(x-tail,y),tip])

def render(k):
    if k<=launch:return Image.fromarray(art.page)
    idx,line,tip,value=state(k)
    im=art.page.copy()
    art.stroke(im,leader(tip),orange,4)
    # The initial approach passes behind the upper gate in projection.
    if tip[1]<art.upper:
        gate=np.s_[art.upper-3:art.upper+4,art.xl+2:art.xr-1]
        im[gate]=art.page[gate]
    for j in range(idx):art.stroke(im,art.paths[j][0],ink,4)
    art.stroke(im,line,ink,4)
    if k>=firstP:
        cv2.circle(im,art.p,7,ink,2,cv2.LINE_AA)
    cv2.circle(im,tuple(np.rint(tip*16).astype(int)),88,(24,55,65),-1,cv2.LINE_AA,4)
    out=Image.fromarray(im)
    if k>=firstP:art.write(out,'P',23,art.p[0]+12,art.p[1]-20)
    labels(out,k,value)
    if k<launch+16:out=Image.blend(Image.fromarray(art.page),out,art.ease(launch,launch+16,k))
    return out

def frames():
    last=render(land)
    for k in range(dur):
        yield render(k) if k<land else last
    heat=art.heat_image()
    cross=art.mark(heat,1)
    for f in range(art.negative,art.replay):
        if f<art.negative+54:yield Image.blend(last,heat,art.ease(art.negative,art.negative+53,f))
        elif f<art.unique+75:yield heat
        elif f<art.unique+104:yield art.mark(heat,(f-art.unique-75)/28)
        else:yield cross

def sample():
    print('first visit',firstP,'crossings',crossings,'speed',speed,'arrival',land)
    print('at cursor',state(382)[2:])
    strip=Image.new('RGB',(1350,2000))
    for j,k in enumerate([40,127,165,265,305,382,405,486,570,609,651,729]):
        im=render(k)
        strip.paste(im.crop((555,90,1365,990)).resize((450,500),Image.Resampling.LANCZOS),(j%3*450,j//3*500))
    strip.save(here/'draft.jpg',quality=96)
    render(382).crop((562,90,1358,990)).save(here/'detail.png')
    for gate in crossings:
        for k in range(int(gate)-2,int(gate)+4):
            n,_,tip,val=state(k)
            print(k,n,tip.round(2),round(val,3))
if __name__=='__main__':sample()
