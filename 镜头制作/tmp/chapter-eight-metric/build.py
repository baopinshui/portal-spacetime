from pathlib import Path
import base64,io
from PIL import Image
from matplotlib import mathtext,rcParams
from matplotlib.font_manager import FontProperties
d=Path(__file__).resolve().parent
title=d.parent/'chapter-eight-holonomy'
def sub(s,x,y):
    assert s.count(x)==1,x[:70]
    return s.replace(x,y)
def data(b):return base64.b64encode(b).decode('ascii')
rcParams.update({'mathtext.fontset':'cm','font.family':'serif'})
def formula():
    b=io.BytesIO()
    mathtext.math_to_image(r'$\nabla_{\lambda}g_{\mu\nu}=0$',b,dpi=216,format='png',prop=FontProperties(size=90))
    shape=Image.open(b).convert('L').point(lambda v:255-v)
    a=Image.new('L',(1288*3,936*3))
    a.paste(shape,((a.width-shape.width)//2,(a.height-shape.height)//2))
    a.save(d/'metric.png')
    old=Image.open(title/'math.png').convert('L')
    Image.merge('RGB',(old,a,Image.new('L',a.size))).save(d/'sheet.png')
def build():
    formula()
    src=(title/'shot.html').read_text('utf8')
    src=sub(src,data((title/'math.png').read_bytes()),data((d/'sheet.png').read_bytes()))
    src=sub(src,'uniform highp sampler2D sheetArt;', 'uniform highp sampler2D sheetArt;\nuniform float newLine;')
    src=sub(src,'float ink=texture(sheetArt,vec2(uv.x,1.-uv.y)).r;', '''vec2 textInk=texture(sheetArt,vec2(uv.x,1.-uv.y)).rg;
       float ink=mix(textInk.r,textInk.g,newLine);''')
    # The camera and solids are now exposed together. Keep the shared
    # target constructor and the color summation pass.
    src=sub(src,' if(window.startExposure)window.startExposure(w,h);','')
    src=sub(src,'   if(pose.samples)return resolveExposure(w,h,o);','')
    average=src[src.index(' const average=build('):src.index(' const mixdown=build(')]
    surface=src[src.index(' function surface(w,h,format,zSlot,colorSlot)'):src.index(' window.startExposure=')]
    i=src.index(' // While the camera is stationary')
    j=src.index(' const finalView=',i)
    src=src[:i]+average+surface+(d/'move.js').read_text('utf8')+'\n'+src[j:]
    src=sub(src,'uniform vec3 extent;', 'uniform vec3 extent;uniform vec2 lensJitter;')
    src=sub(src,'   vec3 u=normalize(surface/extent);','   gl_Position.xy-=gl_Position.w*lensJitter;\n   vec3 u=normalize(surface/extent);')
    src=sub(src,"'extent'].map(k=>[k,gl.getUniformLocation(solidProgram,k)]","'extent','lensJitter'].map(k=>[k,gl.getUniformLocation(solidProgram,k)]")
    src=sub(src,'   gl.uniform3fv(typeLoc.orbit,pose.orbit);','   gl.uniform2f(typeLoc.lensJitter,2*pose.jx/w,2*pose.jy/h);\n   gl.uniform3fv(typeLoc.orbit,pose.orbit);')
    i=src.index(' const locked=181;')
    j=src.index(' publishAPI(deskStats,offline);',i)
    src=src[:i]+(d/'return.js').read_text('utf8')+'\n'+src[j:]
    (d/'return.html').write_text(src,'utf8')
    js=(title/'render.cjs').read_text('utf8').replace("'shot.html'","'return.html'").replace('k>4&&k<80','k>5&&k<108')
    (d/'render.cjs').write_text(js,'utf8')
if __name__=='__main__':build()
