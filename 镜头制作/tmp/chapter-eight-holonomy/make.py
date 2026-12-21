from pathlib import Path
import sys,math,json,base64
from PIL import Image
import numpy as np
from scipy.optimize import least_squares
w=Path(__file__).resolve().parent
root=w.parents[1]
from solid import extrusion
def fit():
    deg=lambda x:x/180*math.pi
    # Clock centres and seams in the user's 1912 x 994 viewport, relative to viewport origin.
    az=deg(199.7)
    def reference(cam):
        yaw,pitch,roll=cam
        right=np.array([math.sin(yaw),-math.cos(yaw),0])
        view=np.array([math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch)])
        up=np.cross(right,view)
        r=right*math.cos(roll)+up*math.sin(roll)
        u=np.cross(r,view)
        eye=np.array([7.03*math.cos(az),7.03*math.sin(az),2.52])
        a=[]
        for phi,d,z,x,y in [(67.5,9,3.25,620,550),(337.5,9,3.25,1130,541),(292.5,9,3.25,1464,514),(180,1,3.25,876,510),(90,9,5.1,440,441),(45,9,5.1,770,486),(315,9,5.1,1259,450)]:
            P=np.array([d*math.cos(deg(phi)),d*math.sin(deg(phi)),z])-eye
            M=956/math.tan(deg(61.5))/(view@P)
            a.extend([956+M*(r@P)-x,497-M*(u@P)-y])
        return a
    sol=least_squares(reference,[.235,.13,0])
    print('angles',sol.x,sol.fun.round(2))
    return sol.x.tolist()
def masks():
    # Use the previous shot's mathtext paths and paper coordinates.
    sys.path.insert(0,str(w.parent/'chapter-eight-size'))
    import film
    film.desk=np.zeros_like(film.desk)
    def stamp(im,tex,x,y,size,color,*args):
        g=Image.fromarray(film.glyph(tex,size))
        x=(x-316)*3-g.width//2;y=(y-72)*3-g.height//2
        ink.paste(g, (x,y))
    ink=Image.new('L',(1288*3,936*3))
    film.label=stamp
    film.weyl(None,3160)
    ink.save(w/'math.png')
def replace(s,k,v):
    assert s.count(k)==1,k
    return s.replace(k,v)
def build():
    extrusion()
    if not (w/'math.png').exists():masks()
    room=(root/'Weyl-3+1D.html').read_text(encoding='utf8')
    room=replace(room,'  const chairStart=data.length;',"""  slab(.65,1,.030,1288/138,936/138,.025,0,[.91,.885,.80],13,.018);
  contacts.push([.65,1,1288/138,936/138,0]);
  const chairStart=data.length;""")
    room=replace(room,'uniform int seatRoot;',"""uniform highp sampler2D sheetArt;
uniform float light;
uniform float pullTime;
uniform vec2 viewJitter;
uniform int seatRoot;""")
    room=replace(room,'    if(material==1){',"""    if(material==13){albedo*=.993+.014*noisePaper(p.xy*26.);gloss=10.;spec=.014;}
    if(material==1){""")
    room=replace(room,'    return deskColor;',"""    if(material==13 && n.z>.98){
       float ink=texture(sheetArt,vec2(uv.x,1.-uv.y)).r;
       vec3 tint=uv.y<.42?vec3(0.,112.,146.):vec3(29.,44.,50.);
       deskColor=mix(deskColor,tint/255.,ink);
    }
    return deskColor;""")
    room=replace(room,' c*=1.-.075*dot(xy,xy)/(1.+dot(xy,xy));',""" if(h.id==WALL||h.id==TOP||h.id==FLOOR)c*=light;
 c*=1.-.075*pullTime*dot(xy,xy)/(1.+dot(xy,xy));""")
    room=replace(room,'vec2 xy=(2.*gl_FragCoord.xy-size)/size.y;', 'vec2 xy=(2.*(gl_FragCoord.xy+viewJitter)-size)/size.y;')
    room=replace(room,' color=vec4(c+.012*(grain-.5),1.);',' color=vec4(clamp(c+.012*(grain-.5),0.,1.),1.);')
    room=replace(room,'const equipped=o.tool?.lift>0;','const equipped=!!window.solidChapter||o.tool?.lift>0; if(window.startExposure)window.startExposure(w,h);')
    room=replace(room,'drawPicker(w,h,o);','if(o.tool?.lift>0){drawPicker(w,h,o);}else{window.solidChapter(w,h,o);}')
    t=(w/'type.js').read_text()+'\n'+(w/'exposure.js').read_text()+'\n'+(w/'flight.js').read_text()+'\n'+(w/'shot.js').read_text()
    t=replace(t,'FIT_CAMERA',json.dumps(fit()))
    for k,name in [('INK','math.png'),('MESH','mesh.bin')]:
        t=replace(t,'ASSET_'+k,base64.b64encode((w/name).read_bytes()).decode('ascii'))
    room=replace(room,' publishAPI(deskStats,offline);',t+'\n publishAPI(deskStats,offline);')
    (w/'shot.html').write_text(room,'utf8')
if __name__=='__main__':build()