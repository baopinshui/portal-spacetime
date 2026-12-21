from pathlib import Path
import math,sys,subprocess
import numpy as np
from PIL import Image, ImageFont, ImageDraw
W,H=1920,1080
out=Path('剪辑/视频')
def ease(x):
    x=min(1,max(0,x));return x*x*(3-2*x)
def glyph(text,size,bold=True):
    f=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc' if bold else 'C:/Windows/Fonts/msyh.ttc',size)
    box=f.getbbox(text);m=Image.new('L',(box[2]-box[0],box[3]-box[1]));ImageDraw.Draw(m).text((-box[0],-box[1]),text,font=f,fill=255);return m
main=[(glyph('用',49,False),1032,241),(glyph('广义相对论',94),1059,311),(glyph('终结',58),1149,446),(glyph('传送门悖论',94),1198,545)]
chapter=[(glyph('第一节',42,False),1142,294),(glyph('惯性传送门',79),1024,396),(glyph('与',42,False),1195,510),(glyph('嵌入构造',79),1231,590)]
def letters(im,items,alpha,offset=0):
    for mask,x,y in items:
        im.paste((251,250,246,255),(x,y+round(offset),x+mask.width,y+round(offset)+mask.height),mask.point(lambda p:round(p*alpha)))
# Alpha composite type over a local scrim; the unlettered side retains the portal's color.
xf=np.clip((np.arange(W)-560)/780,0,1);xf=xf*xf*(3-2*xf)
shade=Image.fromarray(np.tile(np.uint8(32+181*xf),(H,1)))
def red(i):
    im=Image.new('RGBA',(W,H));im.putalpha(shade.point(lambda p:round(p*ease(i/18))))
    for items,delay in [(main[:2],5),(main[2:],26)]:
        u=ease((i-delay)/18)
        letters(im,items,u*(1-ease((i-181)/18)),(1-u)*8)
    return im
theta=np.linspace(0,2*np.pi,321)
center=np.array([8.9,4.23682286248,-10.68]);bx=np.array([-.8191520443,0,-.5735764364])
ring=center+2.2*(np.outer(np.cos(theta),bx)+np.outer(np.sin(theta),[0,1,0]))
def unit(v):return v/np.linalg.norm(v)
def project(k):
    a=.36+2*np.pi*k/717;delta=np.array([12.8*np.sin(a),6,12.8*np.cos(a)]);rel=ring-(np.array([4,1,-10])+delta)
    f=unit(-delta);r=unit(np.cross(f,[0,1,0]));up=np.cross(r,f);scale=960/np.tan(np.deg2rad(55))/(rel@f)
    return np.column_stack((960+scale*(rel@r),540-scale*(rel@up)))
p=project(439+22);direction=np.sign((p[0,0]-p[160,0]))
circle=np.column_stack((640+direction*182*np.cos(theta),540-182*np.sin(theta)))
def green(i):
    fade=ease(i/22);im=Image.new('RGBA',(W,H));im.putalpha(shade.point(lambda p:round(p+(255-p)*fade)))
    u=ease((i-24)/48);pts=(1-u)*project(439+min(i,22))+u*circle
    # Supersample the small curve layer so the rim remains smooth during the turn.
    x,y=np.floor(pts.min(axis=0)-5).astype(int);X,Y=np.ceil(pts.max(axis=0)+5).astype(int)
    mask=Image.new('L',((X-x)*3,(Y-y)*3));ImageDraw.Draw(mask).line([tuple(v) for v in (pts-[x,y])*3],fill=round(255*ease(i/15)),width=8,joint='curve')
    im.paste((225,232,229,255),(x,y,X,Y),mask.resize((X-x,Y-y),Image.Resampling.LANCZOS))
    letters(im,chapter,ease((i-40)/24))
    return im
for name,length,fun in [('片名_用广义相对论终结传送门悖论',200,red),('第一节_惯性传送门与嵌入构造',221,green)]:
    dst=out/(name+'.mov')
    enc=subprocess.Popen([sys.argv[1],'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-r','60','-i','pipe:0','-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le','-threads','4',str(dst)],stdin=subprocess.PIPE)
    for i in range(length):enc.stdin.write(fun(i).tobytes())
    enc.stdin.close()
    if enc.wait():raise RuntimeError(dst)
