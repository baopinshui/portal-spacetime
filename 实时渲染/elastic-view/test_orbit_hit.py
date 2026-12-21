"""Independent float64 dense root isolation versus the production GPU solver."""
import pathlib,json,ctypes as C,time,sys
import numpy as np
if '--angle' in sys.argv:
    from angle_gl import context,fn,program
else:
    from native_gl import context,fn,program
HERE=pathlib.Path(__file__).resolve().parent
g=1/np.sqrt(.84);beta=.4;rate=beta/3
rng=np.random.default_rng(42117)

def field(X,K,l):
    T=X[...,0]+l*K[...,0];p=X[...,1:]+l[...,None]*K[...,1:]
    angle=rate*T
    for _ in range(9):
        cs=np.cos(angle);sn=np.sin(angle)
        radial=p[...,0]*cs-p[...,2]*sn;tangent=p[...,0]*sn+p[...,2]*cs
        angle-=(angle-rate*(T+beta*tangent))/(1-rate*beta*radial)
    cs=np.cos(angle);sn=np.sin(angle)
    radial=p[...,0]*cs-p[...,2]*sn;tangent=p[...,0]*sn+p[...,2]*cs
    tangentV=K[...,1]*sn+K[...,3]*cs;radialV=K[...,1]*cs-K[...,3]*sn
    angular=rate*(K[...,0]+beta*tangentV)/(1-rate*beta*radial)
    x=3-radial;y=p[...,1];z=-tangent/g
    dx=-radialV+tangent*angular;dy=K[...,2];dz=-(tangentV+radial*angular)/g
    rho=np.hypot(x,y);dr=np.maximum(rho-2,0)
    f=dr*dr+z*z-.09
    df=2*(np.where(rho>2,dr*(x*dx+y*dy)/np.maximum(rho,1e-30),0)+z*dz)
    return f,df

def reference(X,K,hi=24.):
    answer=np.full(len(X),1e20);depth=np.full(len(X),1e20)
    for start in range(0,len(X),128):
        x=X[start:start+128];k=K[start:start+128]
        # Much finer independent isolation than the GPU's angular intervals.
        l=np.broadcast_to(np.linspace(0,hi,1025),(len(x),1025))
        f,d=field(x[:,None],k[:,None],l)
        crossing=(f[:,:-1]>0)&(f[:,1:]<=0)
        minimum=(d[:,:-1]<0)&(d[:,1:]>0)
        row,col=np.where(crossing|minimum)
        if not len(row):continue
        a=l[row,col].copy();b=l[row,col+1].copy();xx=x[row];kk=k[row]
        ismin=minimum[row,col]&~crossing[row,col]
        aa=a[ismin].copy();bb=b[ismin].copy()
        for _ in range(38):
            mid=(aa+bb)/2;_,dd=field(xx[ismin],kk[ismin],mid)
            aa=np.where(dd<0,mid,aa);bb=np.where(dd>=0,mid,bb)
        b[ismin]=(aa+bb)/2
        fb,_=field(xx,kk,b);fa,_=field(xx,kk,a);valid=(fb<0)&(fa>0)
        np.minimum.at(depth,start+row,fb)
        aa=a[valid];bb=b[valid];xx=xx[valid];kk=kk[valid]
        for _ in range(42):
            mid=(aa+bb)/2;ff,_=field(xx,kk,mid)
            aa=np.where(ff>0,mid,aa);bb=np.where(ff<=0,mid,bb)
        np.minimum.at(answer,start+row[valid],(aa+bb)/2)
    return answer,depth

def cases():
    n=8192;X=np.empty((n,4));K=np.empty((n,4))
    X[:,0]=rng.uniform(-15,15,n);X[:,1:]=rng.uniform([-9,-5,-9],[9,5,9],(n,3))
    target=np.column_stack([3*np.cos(rate*X[:,0]),rng.uniform(-2,2,n),-3*np.sin(rate*X[:,0])])
    v=target-X[:,1:]+rng.normal(0,1.3,(n,3));v/=np.linalg.norm(v,axis=1)[:,None]
    K[:,0]=np.resize([-1.,0.,1.,-1.3],n);K[:,1:]=v
    # Rays starting exactly on outgoing faces and rims: the old solver stalls
    # here. Include both signs of the clock tangent and grazing directions.
    count=2048;tau=rng.uniform(-9,9,count);theta=g*rate*tau;cs=np.cos(theta);sn=np.sin(theta)
    phi=rng.uniform(0,2*np.pi,count);b=rng.uniform(-np.pi/2,np.pi/2,count)
    q=np.column_stack([(2+.3*np.cos(b))*np.cos(phi),(2+.3*np.cos(b))*np.sin(phi),.3*np.sin(b)])
    radial=np.column_stack([-cs,np.zeros(count),sn]);normal=np.column_stack([-g*sn,np.zeros(count),-g*cs])
    p=np.column_stack([3*cs,np.zeros(count),-3*sn])+q[:,0,None]*radial+q[:,2,None]*normal;p[:,1]+=q[:,1]
    xx=np.column_stack([g*tau+g*beta*q[:,2],p]);vel=rng.normal(size=(count,3));vel/=np.linalg.norm(vel,axis=1)[:,None]
    kk=np.column_stack([np.resize([-1.,0.,1.,-1.3],count),vel])
    # Move a resolvable distance away from the surface in either direction;
    # exact contact itself needs a side convention, not a floating point sign.
    xx[:,1:]+=rng.choice([-1,1],count)[:,None]*2e-4*vel
    return np.vstack([X,xx]).astype('f4'),np.vstack([K,kk]).astype('f4')

X,K=cases();np.savez(HERE/'orbit-hit-rays.npz',X=X,K=K)
tick=time.perf_counter();truth,depth=reference(X.astype('f8'),K.astype('f8'));print('REFERENCE',time.perf_counter()-tick,flush=True)
context();source=(HERE/'shaders/solid.frag').read_text(encoding='utf8');source=source[:source.index(' struct PB{')]
source=source.replace('vec3 eoValue(', 'int eoEvaluations=0;vec3 eoValue(').replace(' PM P;vec4 e=pmLocate(1,X+l*K,P)', ' eoEvaluations++;PM P;vec4 e=pmLocate(1,X+l*K,P)')
source+='''\nuniform highp sampler2D testX,testK;
void main(){ivec2 pixel=ivec2(gl_FragCoord.xy);vec4 X=texelFetch(testX,pixel,0),K=texelFetch(testK,pixel,0);float hit=eoHit(X,K,24.);outColor=vec4(hit,hit<24.?eoValue(X,K,hit).x:0.,float(eoEvaluations),eoValue(X,K,0.).x);}
'''
p,_,_=program(source);F=lambda n,r,a:fn(n,r,a)
F('glUseProgram',None,[C.c_uint])(p)
loc=F('glGetUniformLocation',C.c_int,[C.c_uint,C.c_char_p])
def uni(name,value,kind='f'):
    l=loc(p,name.encode())
    if l<0:return
    a=np.asarray(value,dtype='i4' if kind=='i' else 'f4');count=a.size
    F('glUniform'+str(count)+kind+'v',None,[C.c_int,C.c_int,C.c_void_p])(l,1,a.ctypes.data)
uni('uElasticOrbit',[g,g-1,g*beta,g*rate]);uni('uInvC',[1]);uni('uEpochSeconds',[0]);uni('testX',[0],'i');uni('testK',[1],'i')
uni('uProperStages',[4],'i');uni('uProperLimits',[10,512,384,12],'i')
W=128;H=(len(X)+127)//128
def texture(unit,values):
    a=np.zeros((H*W,4),'f4');raw=np.asarray(values,dtype='f4').reshape(-1,4);a[:len(raw)]=raw
    tex=C.c_uint();F('glGenTextures',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(tex))
    F('glActiveTexture',None,[C.c_uint])(33984+unit);F('glBindTexture',None,[C.c_uint,C.c_uint])(3553,tex.value)
    for k,v in [(10241,9728),(10240,9728)]:F('glTexParameteri',None,[C.c_uint,C.c_uint,C.c_int])(3553,k,v)
    F('glTexImage2D',None,[C.c_uint,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(3553,0,34836,W,H,0,6408,5126,a.ctypes.data)
    return tex.value
texture(0,X);texture(1,K);target=texture(2,np.zeros((H,W,4),'f4'))
fb=C.c_uint();F('glGenFramebuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(fb));F('glBindFramebuffer',None,[C.c_uint,C.c_uint])(36160,fb.value)
F('glFramebufferTexture2D',None,[C.c_uint,C.c_uint,C.c_uint,C.c_uint,C.c_int])(36160,36064,3553,target,0)
vao=C.c_uint();F('glGenVertexArrays',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(vao));F('glBindVertexArray',None,[C.c_uint])(vao.value)
F('glViewport',None,[C.c_int]*4)(0,0,W,H);F('glDrawArrays',None,[C.c_uint,C.c_int,C.c_int])(4,0,3)
result=np.zeros((H,W,4),'f4');F('glReadPixels',None,[C.c_int]*4+[C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5126,result.ctypes.data);result=result.reshape(-1,4)[:len(X)]
assert F('glGetError',C.c_uint,[])()==0
valid=truth<24;gpu=result[:,0]<24
wrong=np.where(valid!=gpu)[0];both=valid&gpu;delta=np.abs(result[both,0]-truth[both])
report={'rays':len(X),'classificationMismatch':wrong.tolist(),'mismatchDetails':[[int(i),float(truth[i]),float(result[i,0]),float(depth[i])] for i in wrong[:40]],'maxRootError':float(delta.max()),'rootErrorP99':float(np.quantile(delta,.99)),'meanEquationEvaluations':float(result[:,2].mean()),'maxResidual':float(np.max(np.abs(result[valid&gpu,1])))}
f0,_=field(X.astype('f8'),K.astype('f8'),np.zeros(len(X)))
# Both drivers use float32, but differ in trigonometric contraction/rounding.
# Restrict the ambiguity allowance to an origin contact within a few spatial
# ULPs; a later missed entry is never excused by a small surface residual.
ambiguousContact=(np.abs(f0[wrong])<5.e-7)&(np.minimum(truth[wrong],result[wrong,0])<2.e-6)
report['ambiguousOriginResiduals']=f0[wrong].tolist()
report['floatContactAmbiguities']=int(np.sum(ambiguousContact))
assert ambiguousContact.all(),report
assert delta.max()<2.e-4 and np.quantile(delta,.99)<1.e-5,report
name='orbit-hit-test-angle' if '--angle' in sys.argv else 'orbit-hit-test'
report['backend']='ANGLE D3D11' if '--angle' in sys.argv else 'native OpenGL'
np.savez(HERE/(name+'.npz'),truth=truth,depth=depth,result=result)
(HERE/(name+'.json')).write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps({**report,'classificationMismatch':report['classificationMismatch'][:40]}),flush=True)

