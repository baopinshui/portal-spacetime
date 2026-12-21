"""Compare specialized and general new-metric Hamilton flow on the actual GPU."""
from pathlib import Path
import sys,json
import numpy as np
R=Path(__file__).resolve().parents[1];E=R/'elastic-view';sys.path.insert(0,str(E))
sys.argv+=['--capture=newmetric-rel_entry']
test_main='''void main(){
 vec2 uv=(gl_FragCoord.xy-.5)/63.;float x=3.6*(uv.x-.5),y=3.6*(uv.y-.5),s=.58*(fract(uv.x*7.13+uv.y*3.71)-.5);
 vec4 z=vec4(1.3,x,y,s),p=vec4(.6+uv.x,.7-uv.y,.2+uv.x,-.8+uv.y);
 vec4 a,b,c,d;int chart=uv.x<.5?1:2;
 pgFlow(0,chart,z,p,a,b);pgFlowGeneral(0,chart,z,p,c,d);
 outColor=max(abs(a-c)/(1.+abs(c)),abs(b-d)/(1.+abs(d)));
}'''
source=(E/'render_native.py').read_text(encoding='utf8').split("start=time.perf_counter();print('Drawing'")[0]
source=source.replace("p,_,_=program(source)","source=(CAP/'solid.frag').read_text(encoding='utf8');source=source[:source.rfind('void main(){')]+test_main;p,_,_=program(source)")
source=source.replace("(ROOT/'examples'/'elastic-results'/data['asset'])","(Path(data['assetRoot'])/data['asset'])").replace("(ROOT/'examples'/'elastic-results'/data['asset'].replace('.psolid.gz','.lod.gz'))","(Path(data['assetRoot'])/data['asset'].replace('.psolid.gz','.lod.gz'))")
source=source.replace("data.get('resolution',(320,240))","(64,64)")
__file__=str(E/'render_native.py')
exec(compile(source,str(E/'render_native.py'),'exec'),globals())
results=[]
for light,roll in [(1.,False),(299792458.,False),(1.,True),(299792458.,True)]:
    beta=.4/light;g=1/np.sqrt(1-beta*beta)
    uniform('uInvC','uniform1f',[1/light]);uniform('uElasticOrbit','uniform4fv',[[g,beta*beta*g*g/(g+1),g*beta,g*.4/3]])
    uniform('uElasticGeometry','uniform4fv',[[3,-10,3,float(roll)]])
    if roll:uniform('uElasticOrbit','uniform4fv',[[1,0,0,.25]])
    draw(4,0,3);finish();out=np.empty((64,64,4),np.float32)
    F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,64,64,6408,5126,out.ctypes.data)
    assert np.isfinite(out).all() and out.max()<2e-6,(light,float(out.max()))
    results.append(dict(c=light,roll=roll,points=4096,maxRelativeDifference=float(out.max())))
(R/'rebuild-11/optical-formula-verification.json').write_text(json.dumps(results,indent=2));print(results)
