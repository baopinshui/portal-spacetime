"""Execute the actual GLSL intersection functions on software Vulkan only."""
from pathlib import Path
import ctypes as C,gzip,struct,json,importlib.util,sys,re,subprocess
import numpy as np
from software_vulkan import context,program,texture,target,draw,fn
HERE=Path(__file__).resolve().parent

def uniform(p,name,value,kind='f'):
    loc=fn('glGetUniformLocation',C.c_int,[C.c_uint,C.c_char_p])(p,name.encode())
    if loc<0:return
    a=np.asarray(value,dtype='i4' if kind=='i' else 'f4').ravel();ctype=C.c_int if kind=='i' else C.c_float
    fn('glUniform'+str(len(a))+kind,None,[C.c_int]+[ctype]*len(a))(loc,*a)

def bind_packet(p,arrays,roots,T,first,last,g,cache=None):
    if cache is None: cache={}
    def upload(unit,data):
        if unit not in cache:cache[unit]=texture(unit,data)
    if fn('glGetUniformLocation',C.c_int,[C.c_uint,C.c_char_p])(p,b'uRimSlices')>=0:
        if 13 not in cache:
            js="""const fs=require('fs'),vm=require('vm'),b=fs.readFileSync(0),a=JSON.parse(process.argv[1]),data=b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
            for(const name of ['planes','slices','grid'])vm.runInThisContext(fs.readFileSync(name+'.js','utf8'));
            const tree=new Float32Array(data,0,a.n),q=new Float32Array(data,4*a.n),s=materialSlices(tree,materialLeafBounds(q,tree),a.roots,Math.PI*a.h/2);
            const grid=materialGrid(q,tree,a.roots,s);process.stdout.write(Buffer.concat([Buffer.from(s.data.buffer),Buffer.from(grid.buffer)]));process.stderr.write(JSON.stringify([s.bins,s.data.byteLength]));"""
            tree=np.asarray(arrays['tree'],dtype='f4')
            packed=subprocess.run(['node','-e',js,json.dumps(dict(n=tree.size,roots=roots,h=g['h']))],input=tree.tobytes()+np.asarray(arrays['position'],dtype='f4').tobytes(),capture_output=True,cwd=HERE,check=True)
            bins,split=json.loads(packed.stderr);upload(13,np.frombuffer(packed.stdout[:split],'f4'));cache['bins']=bins
            upload(12,np.frombuffer(packed.stdout[split:],'f4'))
        uniform(p,'uRimSlices',[13],'i');uniform(p,'uRimBins',[cache['bins']],'i');uniform(p,'uRimGrid',[12],'i')
    if fn('glGetUniformLocation',C.c_int,[C.c_uint,C.c_char_p])(p,b'uRimPlanes')>=0:
        if 11 not in cache:
            js="const fs=require('fs'),vm=require('vm'),b=fs.readFileSync(0);vm.runInThisContext(fs.readFileSync('planes.js','utf8'));const out=materialPlanes(new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length)));process.stdout.write(Buffer.from(out.buffer));"
            packed=subprocess.run(['node','-e',js],input=np.asarray(arrays['position'],dtype='f4').tobytes(),stdout=subprocess.PIPE,cwd=HERE,check=True)
            upload(11,np.frombuffer(packed.stdout,'f4'))
        uniform(p,'uRimPlanes',[11],'i')
    for unit,key,name in [(5,'position','uSolidQ'),(6,'labels','uSolidStress'),(7,'material','uSolidMaterial'),(8,'fields','uSolidError'),(10,'tree','uSolidFine')]:upload(unit,arrays[key]);uniform(p,name,[unit],'i')
    uniform(p,'uRimNodes',[arrays['tree'].size//12],'i');uniform(p,'uRimRootCount',[len(roots)],'i');uniform(p,'uRimEnabled',[1],'i')
    r=np.full(80,-1,'i4');r[:len(roots)]=roots;loc=fn('glGetUniformLocation',C.c_int,[C.c_uint,C.c_char_p])(p,b'uRimRoots[0]');fn('glUniform1iv',None,[C.c_int,C.c_int,C.POINTER(C.c_int)])(loc,80,r.ctypes.data_as(C.POINTER(C.c_int)))
    uniform(p,'uParams',[g['R'],g['a'],g['h']]);uniform(p,'uRimTime',[T,first,last]);uniform(p,'uInvC',[1/299792458]);uniform(p,'uSolidRange',[1,1]);uniform(p,'uSolidColor',[4],'i')

def run():
    renderer=context();curve=(HERE/'curve.glsl').read_text(encoding='utf8')
    source='#version 300 es\nprecision highp float;precision highp int;out vec4 color;uniform highp sampler2D inputData;\n'+curve+'\nvoid main(){vec4 p=texelFetch(inputData,ivec2(gl_FragCoord.xy),0);vec3 r;int n=matRoots(p,r);color=vec4(r,n);}'
    p=program(source);W=64;H=16;rng=np.random.default_rng(411);polys=[];known=[]
    for i in range(W*H):
        if i%4==0:r=np.array([rng.uniform(.05,.2),rng.uniform(.4,.55),rng.uniform(.8,.95)]);v=np.poly(r)[::-1]
        elif i%4==1:r=np.array([rng.uniform(.1,.4),rng.uniform(.7,.95)]);v=np.r_[np.poly(r)[::-1],0.]
        elif i%4==2:r=np.array([rng.uniform(.1,.9)]);v=np.r_[np.poly(r)[::-1],0.,0.]
        else:r=np.array([rng.uniform(.1,.9)]);v=np.polymul(np.poly(r),[1,0,1])[::-1]
        polys.append(v);known.append(r)
    texture(1,np.array(polys,'f4'));uniform(p,'inputData',[1],'i');target(W,H)
    # The input texture above is a single row; fetch by flattened pixel ID.
    source=source.replace('ivec2(gl_FragCoord.xy)','ivec2(int(gl_FragCoord.x)+64*int(gl_FragCoord.y),0)');p=program(source);uniform(p,'inputData',[1],'i')
    values=draw(W,H).reshape(-1,4);worst=0.
    for value,r in zip(values,known):
        got=np.sort(value[:int(value[3])]);assert len(got)==len(r),(got,r)
        worst=max(worst,float(np.max(np.abs(got-r))))
    assert worst<2e-5,worst
    # Actual 4D simplex routine: curved path, known intersection and barycentrics.
    src='#version 300 es\nprecision highp float;precision highp int;out vec4 color;\n'+curve+'''
    void main(){matLength=1.;matC1=vec4(0.,0.,-1.,.1);matC2=vec4(0.,0.,.4,0.);matC3=vec4(0.,0.,.2,0.);float hit;vec4 w;vec3 n;bool yes=matSimplex(0,vec4(.25,.5,.25,.2),vec4(0.),vec4(1.,0.,0.,0.),vec4(0.,1.,0.,0.),vec4(0.,0.,0.,1.),1.,hit,w,n);color=vec4(hit,w.x,w.y,yes?1.:0.);}'''
    p=program(src);target(1,1);hit=draw(1,1)[0,0];reference=min(r.real for r in np.roots([.2,.4,-1,.25]) if abs(r.imag)<1e-10 and 0<r.real<1)
    assert hit[3]==1 and abs(hit[0]-reference)<2e-6 and abs(hit[1]-.25)<1e-6 and abs(hit[2]-.25)<1e-6,hit
    # Two layers on a curved accepted segment. Resolve the transparent front
    # plane, then the opaque rear plane, preserving the original endpoint.
    src='#version 300 es\nprecision highp float;precision highp int;out vec4 color;\n'+curve+'''
    const float FAR=1.e19;const int uBudget=16;const float uRadiometry=0.;const bool uColorShift=false,uDoppler=false;const vec2 uBrightnessRange=vec2(0.,10.);
    bool solidNearest=false;int nearestRow=-1;float solidRayLimit,solidOpacity,solidTransmission=1.;vec3 solidAccum=vec3(0.);
    bool esDataColor(){return true;}vec3 shiftRGB(vec3 c,float d){return c;}void esShade(vec4 k,float scale,out vec3 color,out float energy){color=vec3(1.,0.,0.);energy=1.;}
    float scene4(int chart,vec3 q,vec3 k,float t,float dt){matPrepare(1.);float best=FAR;solidNearest=false;for(int plane=0;plane<2;plane++){float x=plane==0?.25:.75;vec3 roots;int count=matRoots(vec4(q.x-x,matC1.x,matC2.x,matC3.x),roots);for(int i=0;i<3;i++){if(i>=count)break;float h=roots[i]*matLength;if(h>1.e-6&&h<best&&h<solidRayLimit){best=h;solidNearest=true;solidOpacity=plane==0?.25:1.;}}}return best;}
    '''+(HERE/'segment.glsl').read_text(encoding='utf8')+'''
    void main(){matCurve=true;matLength=1.;matStart=vec4(0.);matEnd=vec4(-1.,1.,0.,0.);matD0=vec4(-1.,1.2,0.,0.);matD1=vec4(-1.,.8,0.,0.);vec4 K;float hit=materialSegment(3,vec3(0.),vec3(1.,0.,0.),0.,-1.,1.,1.,K);color=vec4(hit,solidAccum.x,matEnd.y,K.y);}
    '''
    p=program(src);target(1,1);layers=draw(1,1)[0,0];layer_ref=(1.2-np.sqrt(1.44-.6))/.4
    assert abs(layers[0]-layer_ref)<2e-6 and abs(layers[1]-.25)<1e-6 and layers[2]==1 and abs(layers[3]-(1.2-.4*layer_ref))<2e-6,layers
    # The full material shader's query on an actual paused 64^3 solver frame.
    shader=(HERE/'validation/material.frag').read_text(encoding='utf8');prefix=shader[:shader.rindex('void main(){')]
    main='''uniform vec3 testOrigin,testDirection;uniform int testChart,testCurve;void main(){rayPair=0;matCurve=testCurve!=0;matLength=.08;matStart=vec4(0.,testOrigin);matEnd=vec4(-.08,testOrigin+.08*testDirection);matD0=vec4(-1.,testDirection);matD1=matD0;if(matCurve){matD0.z+=.5;matD1.z-=.5;}float best=FAR;rmQuery(testChart,testOrigin,testDirection,0.,-1.,best);outColor=vec4(best,solidU.x,solidColor.r,solidNearest?1.:0.);}'''
    p=program(prefix+main);target(1,1)
    folder=HERE/'validation/checkpoint';meta=json.loads((folder/'result.material.json').read_text(encoding='utf8'));raw=gzip.decompress((folder/meta['packets'][0]['file']).read_bytes());n=struct.unpack('<I',raw[8:12])[0];packet=json.loads(raw[12:12+n]);arrays={}
    for k,a in packet['arrays'].items():arrays[k]=np.frombuffer(raw,dtype='i4' if a['dtype']=='int32' else 'f4',offset=12+n+a['offset'],count=a['bytes']//4).reshape(a['shape'])
    bind_packet(p,arrays,packet['roots'],.008,0.,.016666666666666666,meta)
    samples=[]
    for origin,direction,expected in [([-2.7,0,3],[0,0,-1],2.56),([-2.7,2,0],[0,-1,0],1.56),([-2.7,0,-3],[0,0,1],2.56),([-2.7,0,3],[0,0,1],None)]:
        uniform(p,'testOrigin',origin);uniform(p,'testDirection',direction);uniform(p,'testChart',[0],'i');uniform(p,'testCurve',[0],'i');v=draw(1,1)[0,0]
        assert (v[3]==0 if expected is None else v[3]==1 and abs(v[0]-expected)<2e-5),v;samples.append(v.tolist())
    # A straddling rim primitive is mapped into (s, theta, phi), then hit by a
    # Hermite curve. No geodesic integration function is called by this test.
    spec=importlib.util.spec_from_file_location('exporter',HERE/'export.py');ex=importlib.util.module_from_spec(spec);spec.loader.exec_module(ex)
    g={k:meta[k] for k in ['R','a','h']};s=.02;theta=np.array([-.3,.3,0]);phi=np.array([-.02,-.02,.02]);b=g['a']-g['h']*np.cos(s/g['h']);r=g['R']+b*np.cos(theta)
    q=np.stack([r*np.cos(phi),r*np.sin(phi),b*np.sin(theta),np.full(3,g['h']*np.sin(s/g['h']))],axis=1);fields=np.array([[.5,0,1,0]])
    rec=ex.atlas_records(q,q,np.array([[0,1,2]]),np.zeros((3,3)),fields,fields,np.array([0]),g,0.,.1,[[-6,0,0],[0,0,0]])
    tree,order,roots=ex.hierarchy(rec[0],rec[4]);arrays={k:rec[i][order] for i,k in enumerate(['position','labels','material','fields'])};arrays['tree']=tree
    bind_packet(p,arrays,roots,.05,0.,.1,g);uniform(p,'testOrigin',[-.04,0,0]);uniform(p,'testDirection',[1,0,0]);uniform(p,'testChart',[3],'i');uniform(p,'testCurve',[1],'i')
    rim=draw(1,1)[0,0];assert rim[3]==1 and abs(rim[0]-.06)<2e-5,rim
    report=dict(backend=renderer,hardwareGPUUsed=False,polynomialCases=W*H,maxRootError=worst,curvedSimplexError=float(abs(hit[0]-reference)),transparentLayers=layers.tolist(),actualCheckpointExteriorRays=samples,rimCurvedHit=rim.tolist(),scope='GLSL intersection correctness; not browser presentation or hardware FPS')
    (HERE/'validation/shader-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    if '--full-loop' not in sys.argv and '--baseline' not in sys.argv:
        print(json.dumps(report,indent=2));return
    if '--baseline' in sys.argv:
        official=(HERE.parent/'portal_realtime_v3_3.html').read_text(encoding='utf8');shader=re.search(r'<script id="fragmentShader"[^>]*>([\s\S]*?)</script>',official)[1]
    # Link and draw the DELIVERED full ray-loop shader, including live sampler
    # validation and the bridge from geodesic transport into material query.
    p=program(shader);target(1,1)
    dummy=texture(0,np.zeros((1,4),'f4'));integer=C.c_uint();fn('glGenTextures',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(integer));fn('glActiveTexture',None,[C.c_uint])(33984+9);fn('glBindTexture',None,[C.c_uint,C.c_uint])(3553,integer)
    param=fn('glTexParameteri',None,[C.c_uint,C.c_uint,C.c_int]);param(3553,10241,9728);param(3553,10240,9728);zeros=np.zeros(4,'i4')
    fn('glTexImage2D',None,[C.c_uint,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(3553,0,0x8D82,1,1,0,0x8D99,5124,zeros.ctypes.data)
    count=C.c_int();fn('glGetProgramiv',None,[C.c_uint,C.c_uint,C.POINTER(C.c_int)])(p,0x8B86,C.byref(count))
    for i in range(count.value):
        text=C.create_string_buffer(1024);length=C.c_int();size=C.c_int();kind=C.c_uint();fn('glGetActiveUniform',None,[C.c_uint,C.c_uint,C.c_int,C.POINTER(C.c_int),C.POINTER(C.c_int),C.POINTER(C.c_uint),C.c_char_p])(p,i,len(text),C.byref(length),C.byref(size),C.byref(kind),text)
        if kind.value in (0x8B5E,0x8DCA):uniform(p,text.value.decode(),[9 if kind.value==0x8DCA else 0],'i')
    bind_packet(p,arrays,roots,.05,0.,.1,g)
    for name,value in {'uResolution':[1,1],'uCamU':[1,0,0,0],'uCamRight':[0,0,1,0],'uCamUp':[0,0,0,1],'uCamForward':[0,1,0,0],'uCamQ':[-.04,0,0],'uTanHalfFov':[.5],'uStep':[.1],'uExposure':[1],'uSceneScale':[2],'uFogDistance':[170],'uGround':[-4]}.items():uniform(p,name,value)
    for name,value in {'uBudget':512,'uCamChart':3,'uRootSteps':18,'uProperStages':4}.items():uniform(p,name,[value],'i')
    rendered=draw(1,1)[0,0];assert rendered[3]==1 and np.all(rendered[:3]>.1) and np.all(rendered[:3]<.9),rendered
    report=dict(backend=renderer,hardwareGPUUsed=False,polynomialCases=W*H,maxRootError=worst,curvedSimplexError=float(abs(hit[0]-reference)),actualCheckpointExteriorRays=samples,rimCurvedHit=rim.tolist(),fullRayLoopRimPixel=rendered.tolist(),scope='GLSL intersection and full ray-loop smoke checks; not browser presentation or hardware FPS')
    (HERE/'validation/shader-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report,indent=2))

if __name__=='__main__':run()
