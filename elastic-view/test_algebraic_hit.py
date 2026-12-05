"""GPU algebraic intersection against independent double precision convex minimization."""
import pathlib,ctypes as C,time,json
import numpy as np
from scipy.optimize import minimize_scalar,brentq
from native_gl import context,fn,program
ROOT=pathlib.Path(__file__).resolve().parent.parent
context();F=fn
base=(ROOT/'elastic-view/shaders/fragmentShader.frag').read_text(encoding='utf8');base=base[:base.index('void main(){')]
src=base+'''uniform highp sampler2D uTest;void main(){ivec2 p=ivec2(gl_FragCoord.xy);vec3 x=texelFetch(uTest,ivec2(2*p.x,p.y),0).xyz,v=texelFetch(uTest,ivec2(2*p.x+1,p.y),0).xyz;float h=uDebug>=8?pmSteadyHit(x,vec4(uRayMix,v),uDebug==8?vec3(0.,0.,.7):vec3(.2,.4,.7),12.):mouthHitLocal(x,v,12.);outColor=vec4(h,mouthUnresolvedDistance,diskF(x+h*v),1.);}'''
p,seconds,_=program(src);F('glUseProgram',None,[C.c_uint])(p)
gen=F('glGenTextures',None,[C.c_int,C.POINTER(C.c_uint)]);bind=F('glBindTexture',None,[C.c_uint,C.c_uint]);tex=F('glTexImage2D',None,[C.c_uint,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p]);param=F('glTexParameteri',None,[C.c_uint,C.c_uint,C.c_int]);active=F('glActiveTexture',None,[C.c_uint]);loc=F('glGetUniformLocation',C.c_int,[C.c_uint,C.c_char_p]);
def texture(unit,w,h,a):
 t=C.c_uint();gen(1,C.byref(t));active(33984+unit);bind(3553,t);param(3553,10241,9728);param(3553,10240,9728);tex(3553,0,34836,w,h,0,6408,5126,a.ctypes.data);return t
W,H=32,16;rng=np.random.default_rng(61723);out=np.zeros((H,W,4),np.float32);target=texture(30,W,H,out)
fbo=C.c_uint();F('glGenFramebuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(fbo));F('glBindFramebuffer',None,[C.c_uint,C.c_uint])(36160,fbo);F('glFramebufferTexture2D',None,[C.c_uint,C.c_uint,C.c_uint,C.c_uint,C.c_int])(36160,36064,3553,target,0)
vao=C.c_uint();F('glGenVertexArrays',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(vao));F('glBindVertexArray',None,[C.c_uint])(vao);F('glViewport',None,[C.c_int]*4)(0,0,W,H);F('glUniform1i',None,[C.c_int,C.c_int])(loc(p,b'uTest'),29)
reports=[]
for a in [.3,.02,.0001]:
 rays=[]
 for i in range(W*H):
  if i<W*H//2:
   x=rng.normal(size=3);x*=rng.uniform(3,7)/np.linalg.norm(x);v=rng.uniform([-2.4,-2.4,-.3],[2.4,2.4,.3])-x;v/=np.linalg.norm(v)
  else:
   alpha=rng.uniform(-1.4,1.4);n=np.array([np.cos(alpha),0,np.sin(alpha)]);v=np.array([-np.sin(alpha),rng.uniform(-2,2),np.cos(alpha)]);v/=np.linalg.norm(v);q=np.array([2+a*np.cos(alpha),0,a*np.sin(alpha)]);epsilon=rng.choice([-1,1])*10**rng.uniform(-8,-2);x=q-5*v+epsilon*n
  rays.append([x,v])
 rays=np.asarray(rays,np.float32);data=np.zeros((H,W*2,4),np.float32);data[:,:,:3]=rays.reshape(H,W*2,3);texture(29,W*2,H,data)
 F('glUniform3f',None,[C.c_int,C.c_float,C.c_float,C.c_float])(loc(p,b'uParams'),2,a,.4*a)
 F('glUniform1i',None,[C.c_int,C.c_int])(loc(p,b'uDebug'),0)
 F('glDrawArrays',None,[C.c_uint,C.c_int,C.c_int])(4,0,3)
 F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5126,out.ctypes.data)
 mismatch=[];errors=[];ambiguous=0;unresolved=0
 for i,(x,v) in enumerate(rays.astype(float)):
  def gap(t):
   q=x+t*v;return np.hypot(max(np.hypot(q[0],q[1])-2,0),q[2])-a
  minimum=minimize_scalar(gap,bounds=(0,12),method='bounded',options={'xatol':1e-13});dmin=minimum.fun;hit=brentq(gap,0,minimum.x,xtol=1e-13) if dmin<0 and gap(0)>0 else None
  gpu,flag=out.reshape(-1,4)[i,:2]
  if flag<5e18:unresolved+=1
  if abs(dmin)<2e-6:ambiguous+=1;continue
  if (gpu<5e18)!=(hit is not None):mismatch.append({'residual':float(out.reshape(-1,4)[i,2]),'i':i,'minimum':dmin,'cpu':hit,'gpu':float(gpu),'p':x.tolist(),'v':v.tolist()})
  elif hit is not None:errors.append(abs(float(gpu)-hit))
 report={'a':a,'rays':len(rays),'unresolved':unresolved,'nearTangent':ambiguous,'maxParameterError':max(errors,default=0),'mismatches':mismatch};reports.append(report);print({k:(len(v) if k=='mismatches' else v) for k,v in report.items()},flush=True)
 assert not mismatch and max(errors,default=0)<1.e-4,report
 reference=out.copy()
 for debug,kt in [(8,-1.),(8,0.),(8,1.25),(9,0.)]:
  F('glUniform1i',None,[C.c_int,C.c_int])(loc(p,b'uDebug'),debug);F('glUniform1f',None,[C.c_int,C.c_float])(loc(p,b'uRayMix'),kt)
  F('glDrawArrays',None,[C.c_uint,C.c_int,C.c_int])(4,0,3)
  F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5126,out.ctypes.data)
  assert np.array_equal(reference[:,:,:2],out[:,:,:2]),(a,debug,kt)
 report['axialRollAndFrozenTimeMatches']=True
(ROOT/'elastic-view/hit-algebraic-verification.json').write_text(json.dumps(reports,indent=2))
