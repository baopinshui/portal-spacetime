from pathlib import Path
from math import sin,cos,radians,hypot,sqrt
import subprocess,sys
from PIL import Image,ImageDraw,ImageColor

out=Path(__file__).parent
media=Path('剪辑/视频')
dest=media/'第四节_双门俯视_几何路径标记.mov'
base=Image.open(media/'第四节_B门经过_横向俯视定格_弱反光.png').convert('RGBA')
# Work in half-resolution composition coordinates. Each symbol is antialiased independently.
ss=6
radius=43
tile_size=radius*2*ss
roi=(360,390,1620,930)
palettes={
    'blue':('#102B45','#37CCFF','#A7EEFF','#319DDF','#1464AE'),
    'gold':('#482B1D','#FFCF46','#FFF0A4','#F3B341','#CE7F20'),
    'red':('#4C202C','#FF655D','#FFE3D9','#F76357','#D74C48'),
}
def portion(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)
def pixel(p):return tuple(round((v+radius)*ss) for v in p)
def visible_path(points,fraction):
    lengths=[hypot(q[0]-p[0],q[1]-p[1]) for p,q in zip(points,points[1:])]
    left=sum(lengths)*fraction
    result=[points[0]]
    for p,q,length in zip(points,points[1:],lengths):
        if left<length:
            result.append(tuple(a+(b-a)*left/length for a,b in zip(p,q)))
            break
        result.append(q)
        left-=length
    return result
def stroke(draw,pts,fraction,weight,color):
    if fraction<=0:return
    points=[pixel(p) for p in visible_path(pts,fraction)]
    w=round(weight*ss)
    draw.line(points,fill=color,width=w,joint='curve')
    for x,y in points:
        r=w/2
        draw.ellipse((x-r,y-r,x+r,y+r),fill=color)
def rotate(x,y,angle):
    t=radians(angle)
    return (x*cos(t)-y*sin(t),x*sin(t)+y*cos(t))
def cube(im,tones,u):
    dark,bright,top,left,right=tones
    # The hexagon is the orthographic outline of an isometric cube.
    h=25
    a=h*sqrt(3)/2
    hull=[(0,-h),(a,-h/2),(a,h/2),(0,h),(-a,h/2),(-a,-h/2)]
    faces=Image.new('RGBA',im.size)
    fd=ImageDraw.Draw(faces)
    for face,color in [([hull[5],hull[0],hull[1],(0,0)],top),
                       ([hull[5],(0,0),hull[3],hull[4]],left),
                       ([(0,0),hull[1],hull[2],hull[3]],right)]:
        fd.polygon([pixel(v) for v in face], fill=ImageColor.getrgb(color)+(round(248*portion((u-.23)/.55)),))
    im.alpha_composite(faces)
    d=ImageDraw.Draw(im)
    contour=hull+[hull[0]]
    path=portion(u/.72)
    stroke(d,contour,path,5.2,dark)
    stroke(d,contour,path,1.55,bright)
    for i in (1,3,5):stroke(d,[(0,0),hull[i]],portion((u-.52)/.48),1.65,dark)

def equal(im,tones,u,angle,unequal=False):
    dark,bright=tones[:2]
    strokes=[]
    # The final red slash enters after a short hold on the two bars.
    for i,y in enumerate((-5.8,5.8)):
        begin=i*(.22 if unequal else .34)
        progress=portion((u-begin)/(.22 if unequal else .64))
        strokes.append(([rotate(-14.5,y,angle),rotate(14.5,y,angle)],progress))
    if unequal:strokes.append(([(-10,18),(10,-18)],portion((u-.69)/.31)))
    d=ImageDraw.Draw(im)
    for width,color in [(8.9,dark),(5.1,bright)]:
        for points,progress in strokes:stroke(d,points,progress,width,color)

# Centres of the three gold cubes lie at equal spacings along the ground-clock baseline.
marks=[
    (36,94,'equal','blue',(235,270),-69),
    (137,197,'equal','blue',(700,271),24),
    (209,267,'cube','blue',(754,298),0),
    (333,371,'equal','gold',(294,323),13),
    (376,418,'cube','gold',(370,340),0),
    (429,461,'equal','gold',(446,358),13),
    (469,509,'cube','gold',(522,376),0),
    (517,550,'equal','gold',(598,394),13),
    (557,604,'cube','gold',(674,412),0),
    (622,717,'unequal','red',(716,354),0)
]

def symbol(mark,progress):
    _,_,kind,palette,_,angle=mark
    im=Image.new('RGBA',(tile_size,tile_size))
    if kind=='cube':cube(im,palettes[palette],progress)
    else:equal(im,palettes[palette],progress,angle,kind=='unequal')
    return im.resize((radius*4,radius*4),Image.Resampling.LANCZOS)
def place(layer,mark,progress):
    x,y=mark[4]
    layer.alpha_composite(symbol(mark,progress),(2*(x-radius)-roi[0],2*(y-radius)-roi[1]))
def still(layer):
    frame=base.copy()
    frame.alpha_composite(layer,roi[:2])
    frame.convert('RGB').resize((960,540),Image.Resampling.LANCZOS).save(out/'layout.jpg',quality=95)
size=(roi[2]-roi[0],roi[3]-roi[1])
finished=Image.new('RGBA',size)
if '--still' in sys.argv:
    for mark in marks:place(finished,mark,1)
    still(finished)
    sys.exit()
ff='D:/Flowframes/FlowframesData/pkgs/av/ffmpeg.exe'
args=[ff,'-loglevel','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size',f'{size[0]}x{size[1]}','-framerate','60','-i','pipe:0','-an','-vf',f'format=argb,pad=1920:1080:{roi[0]}:{roi[1]}:color=black@0','-c:v','qtrle','-pix_fmt','argb','-movflags','+faststart',str(dest)]
with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
    index=0
    for k in range(794):
        while index<len(marks) and k>=marks[index][1]:
            place(finished,marks[index],1)
            index+=1
        layer=finished
        if index<len(marks):
            start,end=marks[index][:2]
            if start<k<end:
                layer=finished.copy()
                place(layer,marks[index],(k-start)/(end-start))
        proc.stdin.write(layer.tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('编码失败')
