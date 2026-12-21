from pathlib import Path
import os,json,math,sys,subprocess
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import cv2,numpy as np,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
from PySide6.QtGui import QGuiApplication,QFont,QRawFont,QPainterPath,QTransform,QPainterPathStroker,QImage,QPainter,QColor
from PySide6.QtCore import Qt,QPointF,QRectF
from scipy.interpolate import PchipInterpolator
w=Path(__file__).resolve().parent;proj=w.parents[1];local=w.parent/'chapter-six-local-choice';sys.path.insert(0,str(local))
from elements import marks_frame,question
app=QGuiApplication.instance() or QGuiApplication([])
W,H=1920,1080;N=426;bgname='第六节_从问号描边拉远回到构造原则_双门静止镜头环绕.mp4'
foreground=Image.new('RGBA',(W,H))
for side,x in [('left',487),('right',1433)]:
    tile=Image.open(w/(side+'.png')).convert('RGB').resize((782,442),Image.Resampling.LANCZOS)
    foreground.paste(tile,(x-391,525-221))
foreground.alpha_composite(marks_frame((1,1,0,0)));foreground=np.asarray(foreground)
font=QRawFont('C:/Windows/Fonts/arialbd.ttf',152,QFont.HintingPreference.PreferNoHinting)
glyph=font.pathForGlyph(font.glyphIndexesForString('?')[0]);bounds=glyph.boundingRect()
# Place the font outline on the same baseline as the original Arial Bold card.
trans=QTransform();trans.translate(920,458);trans.scale(79/bounds.width(),110/bounds.height());trans.translate(-bounds.left(),-bounds.top());glyph=trans.map(glyph)
stroker=QPainterPathStroker();stroker.setWidth(6.0);stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
outside=stroker.createStroke(glyph).united(glyph)
def leftcross(y):
    lo,hi=910.,958.
    for _ in range(45):
        x=(lo+hi)/2
        if glyph.contains(QPointF(x,y)):hi=x
        else:lo=x
    return (lo+hi)*.5
ay=472.;ax=leftcross(ay);slope=(leftcross(ay+.05)-leftcross(ay-.05))/.1;normal=np.array([-1,slope])/np.hypot(1,slope);focus=np.array([ax,ay])+1.5*normal
assert outside.contains(QPointF(*focus)) and not glyph.contains(QPointF(*focus))
center=np.array([960.,540.])
def ease(x):
    x=min(1,max(0,x));return x**3*(10-15*x+6*x*x)
knots=[0,10,24,39,54,71,89,106,126,136];magnitudes=[1550,1490,490,86,22,6.1,2.62,1.39,1.012,1]
zoom=PchipInterpolator(knots,np.log(magnitudes))
def placement(k):
    scale=np.exp(zoom(k)) if k<136 else 1.
    at=focus+(center-focus)*ease((k-51)/83)
    return scale,at
top=np.array(Image.open(w.parent/'chapter-six-blue-end/program/pr-107399.png').convert('RGB').crop((0,0,1920,210)),np.float32)
def plate(k):
    im=cv2.imread(str(w/'orbit'/f'f{k:04}.png'));assert im is not None
    im=cv2.GaussianBlur(im,(0,0),6.0,borderType=cv2.BORDER_REPLICATE)
    im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)[:,:,::-1].copy()
    alpha=foreground[:,:,3];solid=alpha==255;im[solid]=foreground[:,:,:3][solid]
    m=(alpha!=0)&~solid
    im[m]=np.rint((im[m]*(1-alpha[m,None]/255.)+foreground[:,:,:3][m]*(alpha[m,None]/255.))).astype('uint8')
    return im
def glyph_painter(im,k,scale,at):
    canvas=QImage(im.data,W,H,im.strides[0],QImage.Format.Format_RGB888)
    pen=QPainter(canvas);pen.setRenderHint(QPainter.RenderHint.Antialiasing)
    # Transform the original Bezier outline even when the stroke spans the whole frame.
    tr=QTransform();tr.translate(960,540);tr.scale(scale,scale);tr.translate(-at[0],-at[1])
    v=ease((k-12)/42);dark=QColor(*[round(v*a) for a in (24,32,41)])
    for path,col in [(outside,dark),(glyph,QColor(255,255,255))]:
        final=tr.map(path)
        pen.fillPath(final,col)
    pen.end()
def frame(k):
    scale,at=placement(k)
    im=plate(k)
    if scale!=1:
        affine=np.c_[np.eye(2)*scale,center-scale*at]
        im=cv2.warpAffine(im,affine,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    glyph_painter(im,k,scale,at)
    if k<18:
        light=top*(1-ease(k/18))
        im[:210]=np.rint(im[:210]+light*(1-im[:210]/255)).astype(np.uint8)
    return im
def scout():
    ks=[0,10,18,24,34,45,55,65,78,91,105,136,300,425]
    out=Image.new('RGB',(4*420,4*260),'#171b20');d=ImageDraw.Draw(out)
    for i,k in enumerate(ks):
        im=Image.fromarray(frame(k));x=i%4*420;y=i//4*260
        out.paste(im.resize((420,236),Image.Resampling.LANCZOS),(x,y));d.text((x+5,y+237),str(k))
    out.save(w/'orbit-scout.jpg',quality=93)
def encode():
    path=w/bgname
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','60','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','8','-crf','15','-g','120','-preset','fast','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(path)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for k in range(N):p.stdin.write(frame(k).tobytes())
        p.stdin.close();assert p.wait()==0
    cap=cv2.VideoCapture(str(path));assert [cap.get(i) for i in [7,3,4,5]]==[426,1920,1080,60];cap.release()
    dest=proj/'剪辑/视频'/bgname;assert not dest.exists();path.replace(dest)
if __name__=='__main__':
    if sys.argv[1]=='scout':scout()
    else:encode()
