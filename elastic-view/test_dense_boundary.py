"""GPU seam dense output vs 16-times smaller Hamilton steps, all causal types."""
import pathlib,sys,json
HERE=pathlib.Path(__file__).resolve().parent
source=(HERE/'render_native.py').read_text(encoding='utf8');source=source[:source.index("start=time.perf_counter();print('Drawing'")]
kernel='''
void main(){
 vec2 uv=gl_FragCoord.xy/uResolution;int chart=uCamChart;
 float causal=uRayMix,L=HALFPI*uParams.z;
 vec4 z=chart==3?vec4(.1,L-.004,uv.x*2.-1.,uv.y*6.):vec4(.1,uv.x*2.-1.,uv.y*2.-1.,L-.004);
 vec3 v=normalize(vec3(uv.x-.5,uv.y-.5,1.));if(chart==3)v=v.zxy;
 if(uCamPair==1){
  if(chart==3){z=vec4(.1,(uv.x-.5)*.2,HALFPI-.004,uv.y*6.);v=normalize(vec3(uv.x-.5,1.,uv.y-.5));}
  else{float angle=uv.y*6.;vec2 n=vec2(cos(angle),sin(angle));z=vec4(.1,(uParams.x-.004)*n,(uv.x-.5)*.2);v=normalize(vec3(n,uv.x-.5));}
 }
 vec4 frame=vec4(causal,v);PG M=pgMetric(0,chart,z);vec4 k=pgCoord(M,frame),p=pgMomentum(M,k);
 bool crossed=false;
 for(int step=0;step<512;step++){
  float dt=(uCamPair==1&&chart==3?.0006:.006)/uStep;vec4 Z,P,meanK;pgHRK(0,chart,z,p,dt,Z,P,meanK);PG G=pgMetric(0,chart,Z);vec4 K=pgRaise(G,P);
  if(!pgInside(chart,Z.yzw)){
   vec4 A=3.*meanK-2.*k-K,B=k+K-2.*meanK;
   float lo=0.,hi=1.;for(int j=0;j<16;j++){float mid=(lo+hi)*.5;if(pgInside(chart,(z+dt*mid*(k+mid*(A+mid*B))).yzw))lo=mid;else hi=mid;}
   vec4 hit=z+dt*hi*(k+hi*(A+hi*B));
   K=k+hi*(2.*A+3.*hi*B);
   z=hit;k=K;crossed=true;break;
  }
  z=Z;k=K;p=P;
 }
 outColor=!crossed?vec4(1.e10):uDebug==6?z:uDebug==7?pgFrame(pgMetric(0,chart,z),k):vec4(0.);
}
'''
source=source.replace('p,_,_=program(source)',"source=source[:source.rfind('void main(){')]+kernel;p,_,_=program(source)")
if '--varying' in sys.argv:
 controls='''PC pmControls(int m,float t){PC C;float s=m==0?1.:-1.;C.a=s*vec3(.02*sin(t),.01*cos(.7*t),.015*sin(.5*t));C.ad=s*vec3(.02*cos(t),-.007*sin(.7*t),.0075*cos(.5*t));C.w=s*vec3(.05*cos(t),.12*sin(.8*t),.03*cos(.3*t));C.wd=s*vec3(-.05*sin(t),.096*cos(.8*t),-.009*sin(.3*t));return C;}'''
 source=source.replace("source=source[:source.rfind('void main(){')]+kernel;", "source=source.replace('PC pmControls(', 'PC unusedControls(');source=source.replace('vec3 pmRotate(',controls+'\\nvec3 pmRotate(');source=source[:source.rfind('void main(){')]+kernel;")
exec(compile(source,str(HERE/'render_native.py'),'exec'),globals())
report=[];pixels=np.empty((H,W,4),np.float32)
for chart,side in [(chart,side) for chart in [1,2,3] for side in [0,1]]:
 for causal in [0.,-1.,-1.25]:
  uniform('uCamChart','uniform1i',[chart]);uniform('uCamPair','uniform1i',[side]);uniform('uRayMix','uniform1f',[causal]);results=[]
  for step in [1.,16.]:
   uniform('uStep','uniform1f',[step]);r=[]
   for debug in [6,7]:
    uniform('uDebug','uniform1i',[debug]);draw(4,0,3)
    F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5126,pixels.ctypes.data)
    r.append(pixels.copy())
   results.append(r)
  a,b=np.asarray(results[0]),np.asarray(results[1]);assert np.isfinite(a).all() and np.abs(a).max()<1e9
  position=float(np.max(np.linalg.norm(a[0]-b[0],axis=2)));tangent=float(np.max(np.linalg.norm(a[1]-b[1],axis=2)))
  norm=float(np.max(np.abs(-a[1,:,:,0]**2+np.sum(a[1,:,:,1:]**2,axis=2)-(1-causal**2))))
  item={'chart':chart,'side':side,'timeComponent':causal,'maxEventError':position,'maxFrameTangentError':tangent,'maxNormError':norm,'rays':W*H};report.append(item);print(item,flush=True)
  assert position<3e-5 and tangent<3e-4 and norm<5e-4
(HERE/('hit-dense-boundary-general-verification.json' if '--varying' in sys.argv else 'hit-dense-boundary-verification.json')).write_text(json.dumps(report,indent=2))
