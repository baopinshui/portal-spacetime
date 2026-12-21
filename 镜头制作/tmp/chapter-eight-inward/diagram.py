from path import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
S=2; w,h=1200,840
bg='#101821'; cyan='#55E4D3';old='#778A9E';yellow='#FFCD66';light='#EEF6FB';muted='#B6C5D4'
img=Image.new('RGB',(w*S,h*S),bg);d=ImageDraw.Draw(img)
def px(xy):return tuple(int(round(v*S)) for v in xy)
def line(coords,color,width=2):d.line([px(c) for c in coords],fill=color,width=round(S*width),joint='curve')
def circ(p,r,fill,out=None,width=1):
    x,y=p
    d.ellipse((*px([x-r,y-r]),*px([x+r,y+r])),fill=fill,outline=out,width=width*S)
@lru_cache(None)
def font(size,b):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',size*S)
def text(p,label,size=20,color=light,anchor='mm',bold=False):d.text(px(p),label,anchor=anchor,fill=color,font=font(size,bold))
def arrow(p,direction,length,c,width=4):
    v=np.array(direction,dtype=float); v/=np.linalg.norm(v);n=np.array([-v[1],v[0]])
    tip=np.array(p)+length*v
    line([p,tip-v*12],c,width)
    d.polygon([px(i) for i in [tip,tip-18*v+7*n,tip-18*v-7*n]],fill=c)
def dash(pts,c=old,size=4):
    for i in range(0,len(pts)-5,10):line(pts[i:i+6],c,size)
origin=np.array([575.,401.]); scale=73.
def screen(xy):return origin-np.array(xy)*scale
def spot(t):return screen(xy(t))
text((58,54),'第二圈出弯',34,light,'lm',True)
line([(535,54),(586,54)],cyan,5);text((600,54),'相机路线',21,light,'lm')
arrow([758,54],[1,0],52,yellow);text((822,54),'视线',21,light,'lm')
dash([[943+i*2.8,54] for i in range(21)]);text((1017,54),'原路线',21,light,'lm')
line([[55,101],[1145,101]],'#2D3A49')
# Cross section of the opening. The displayed panel is a crop of the room.
line([(46,401),(502,401)],'#7990A3',2)
text((56,374),'出口',23,muted,'lm',True)
circ(origin,scale,'#202E3B','#506577',2)
text(origin,'中心柱',21,light)
origline=[screen([R*cos(t),-R*sin(t)]) for t in np.linspace(theta0,0,220)]+[screen([R,y]) for y in np.linspace(0,2.95,86)]
dash(origline)
trace=[spot(t) for t in np.linspace(109.5,124.41,440)]
line(trace,cyan,6)
arrow(spot(124.30),[0,-1],22,cyan,6)
text([spot(124.41)[0]+23,189],'飞向双门',21,cyan,'lm',True)
for t in [111.5,115.9,118.2,120.35,122.65]:
    p=spot(t)
    u=radians(720+turn-headAngle(t))
    arrow(p,[-sin(u),-cos(u)],108 if t<120 else 89,yellow)
    circ(p,6,cyan,bg,2)
for t in [110.6,114,117,119.45,121.14]:
    v=spot(t+.01)-spot(t)
    arrow(spot(t)-12*v/np.linalg.norm(v),v,24,cyan,5)
x=screen([exitX,0])[0]
y=screen([exitX,endY])[1]
line([(x+20,401),(x+43,401)],muted,2)
line([(x+20,y),(x+43,y)],muted,2)
line([(x+32,401),(x+32,y)],muted,2)
text((x+47,(401+y)/2),'直行 1.65 m',19,light,'lm')
text((58,607),'提前内收',23,cyan,'lm',True)
line([(165,608),(262,608),spot(120.7)],'#81AAAE',2)
text((1032,393),'顺时针',23,cyan,'mm',True)
text((1032,435),'视线向内 57°',20,yellow)
img.resize((w,h),Image.Resampling.LANCZOS).save('trajectory.png')
