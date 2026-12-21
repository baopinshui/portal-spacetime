from pathlib import Path
from math import hypot
from subprocess import PIPE, Popen
from PIL import Image, ImageDraw

work = Path(__file__).parent
media = Path('剪辑/视频')
name = '第四节_双门俯视_两条路径逐笔标记.mov'
background = Image.open(media/'第四节_B门经过_横向俯视定格_弱反光.png').convert('RGBA')
# Coordinates follow the user's drawing. Register the crossing of the four floor colours.
scale = 2.627
roi = (440, 378, 1600, 958)
def position(point):
    x,y = point
    return (983+(x-305)*scale-roi[0], 582+(y-185)*scale-roi[1])

blue = (15,164,246,255)
yellow = (255,207,66,255)
red = (248,66,64,255)
ink = []

def line(start,end,color,points):
    p = [position(v) for v in points]
    ink.append((start,end,color,p))

def box(start,end,color,front,depth):
    # Outline the projected front face, then the three visible edges of the side faces.
    a,b,c,d=front
    dx,dy=depth
    def shift(p):return (p[0]+dx,p[1]+dy)
    # Trace the outside silhouette on the side the extrusion points toward.
    side_tip, side_base = (b,c) if dx>0 else (a,d)
    sections=[([a,b,c,d,a],.53),([d,shift(d),shift(c),c],.32),
              ([shift(side_base),shift(side_tip),side_tip],.15)]
    t=start
    for points,fraction in sections:
        next_t=t+(end-start)*fraction
        line(t,next_t,color,points)
        t=next_t

# First sentence introduces the two mouths and their clock comparisons.
line(36,68,blue,[(126,117),(120,133),(115,150),(110,169)])
line(71,102,blue,[(142,124),(134,140),(128,156),(124,171)])
line(137,168,blue,[(444,154),(456,162),(468,172),(478,184)])
line(171,199,blue,[(458,149),(470,158),(480,167),(489,177)])
box(210,274,blue,[(500,167),(526,166),(531,194),(502,196)],(-4,18))

# Follow the path outside the mouths from the left ground clock to the right.
line(335,356,yellow,[(134,200),(145,209),(160,216),(178,223)])
line(358,379,yellow,[(132,220),(143,228),(158,235),(173,240)])
box(382,423,yellow,[(196,220),(225,226),(213,259),(183,254)],(4,13))
line(431,447,yellow,[(253,248),(272,249),(299,253)])
line(449,465,yellow,[(253,261),(273,262),(295,266)])
box(469,511,yellow,[(314,249),(350,248),(353,275),(317,278)],(-6,16))
line(520,536,yellow,[(375,265),(399,267),(420,271)])
line(537,553,yellow,[(380,277),(403,279),(417,282)])
box(561,610,yellow,[(430,268),(463,265),(474,303),(434,305)],(-9,14))

# Present the comparison, then strike through it on the concluding clause.
line(622,644,red,[(473,201),(464,219),(455,238),(446,255)])
line(647,669,red,[(489,211),(480,230),(470,249),(465,257)])
line(693,719,red,[(456,201),(466,214),(475,230),(487,249)])

def prefix(points, progress):
    lengths=[hypot(q[0]-p[0],q[1]-p[1]) for p,q in zip(points,points[1:])]
    distance=sum(lengths)*progress
    visible=[points[0]]
    for p,q,length in zip(points,points[1:],lengths):
        if distance<length:
            visible.append(tuple(a+(b-a)*distance/length for a,b in zip(p,q)))
            break
        visible.append(q)
        distance-=length
    return visible

def stroke(layer,item,progress):
    _,_,color,points=item
    points=prefix(points,progress)
    margin=9
    x0=int(min(p[0] for p in points))-margin
    y0=int(min(p[1] for p in points))-margin
    w=int(max(p[0] for p in points))-x0+margin+1
    h=int(max(p[1] for p in points))-y0+margin+1
    ss=3
    tile=Image.new('RGBA',(w*ss,h*ss))
    draw=ImageDraw.Draw(tile)
    vertices=[(round((x-x0)*ss),round((y-y0)*ss)) for x,y in points]
    for width,fill in [(round(3.6*scale*ss),(22,27,34,125)),(round(2.6*scale*ss),color)]:
        draw.line(vertices,fill,width=width,joint='curve')
        r=width/2
        for x,y in (vertices[0],vertices[-1]):
            draw.ellipse((x-r,y-r,x+r,y+r),fill)
    layer.alpha_composite(tile.resize((w,h),Image.Resampling.LANCZOS),(x0,y0))

size=(roi[2]-roi[0],roi[3]-roi[1])
ff='D:/Flowframes/FlowframesData/pkgs/av/ffmpeg.exe'
target=media/name
args=[ff,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgba',
      '-video_size',f'{size[0]}x{size[1]}','-framerate','60','-i','pipe:0','-an',
      '-vf',f'format=argb,pad=1920:1080:{roi[0]}:{roi[1]}:color=black@0',
      '-c:v','qtrle','-pix_fmt','argb','-movflags','+faststart',str(target)]
completed=Image.new('RGBA',size)
index=0
with Popen(args,stdin=PIPE) as proc:
    for frame in range(794):
        while index<len(ink) and frame>=ink[index][1]:
            stroke(completed,ink[index],1)
            index+=1
        layer=completed
        if index<len(ink):
            t0,t1,_,_=ink[index]
            if t0<frame<t1:
                layer=completed.copy()
                stroke(layer,ink[index],(frame-t0)/(t1-t0))
        proc.stdin.write(layer.tobytes())
        if frame in (300,554,740):
            composite=background.copy()
            composite.alpha_composite(layer,roi[:2])
            composite.convert('RGB').resize((960,540),Image.Resampling.LANCZOS).save(work/f'stage{frame}.jpg',quality=94)
    proc.stdin.close()
    if proc.wait():raise RuntimeError('透明视频编码失败')
