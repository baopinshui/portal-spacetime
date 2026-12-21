from pathlib import Path
import sys,json
sys.path.insert(0,'../chapter-eight-desk-fade')
from scene import pose,ease,local,world,np
from layout import look
def view(k):
    t=min(1.,max(0.,(k-154)/240))
    j=min(k,394)-240*(2.5*t**4-3*t**5+t**6)
    m=pose(859+j)
    x,y,z=local(m['eye'])
    a=ease(k,4,210)
    f=ease(k,143,319)
    e=world(x-.03*a,y+.035*a,z+.535*a)
    target=world(-.08-.107*a,.12*a,1.65+.168*a+.122*f)
    return dict(m,hfov=66-8*a,time=pose(859)['time']+k/60,eye=e.tolist(),basis=look(e,target))
def build():
    s=Path('../chapter-eight-spacelike/take.html').read_text('utf8')
    def sub(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    def file(f):return Path(f+'.glsl').read_text('utf-8-sig')
    sub('  slab(.65,1,.030,1288/138,936/138,.025,0,[.91,.885,.80],13,.018);','')
    sub('void main(){\n vec2 xy=(2.*gl_FragCoord.xy-size)/size.y;',file('wire')+'\nvoid main(){\n vec2 xy=(2.*gl_FragCoord.xy-size)/size.y;')
    sub(' Hit h=trace(eye,dir);',file('ray'))
    sub(' color=vec4(c+.012',file('shade')+' color=vec4(c+.012')
    sub(' drawView(w*ss,h*ss,view);',' gl.useProgram(program);gl.uniform3fv(gl.getUniformLocation(program,"study"),params.study);drawView(w*ss,h*ss,view);')
    Path('take.html').write_text(s,'utf8')
    def sample(k):
        t=k%1000
        mode=k//1000
        return [dict(view(t),study=[0 if mode==1 else 1,int(mode==2),int(mode==3)])]
    Path('samples.json').write_text(json.dumps([sample(k) if k%1000<=394 else [] for k in range(3395)]))
if __name__=='__main__':build()
