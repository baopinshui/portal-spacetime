# A separate, prebuilt direct kernel keeps the ordinary path
# byte-identical for scenes that do not require re-cutting.
from shader import change,scaled
from dynamic import wave
import re
def inertial_kernel(s):
    # Fixed-radius inertial pairs have no exterior pose table, moving labels,
    # face integrator, or annular window. Strip these before GLSL compilation.
    def region(a,b,v=''):
        nonlocal s
        i=s.index(a)
        s=s[:i]+v+s[s.index(b,i+len(a)):]
    region('// Proper-clock trajectories.', 'void externalToThroat4(')
    region('PM portalFrame;vec4 local,tangent;', 'vec4 X=glueFour(m,local,true)',
        'vec4 local=mouthLocalEvent(m,vec4(rayTime,q)),tangent=mouthLocalFour(m,vec4(rayDT,v));')
    region('PM portalFrame=pmAt(m,rayTime', 'float speed=length(K.yzw);q=X.yzw;',
        '''vec4 X=mouthWorldFour(m,glueFour(m,vec4(rayTime*sca.x+sca.w-mouthClock(m),x),false));
        X.yzw+=center(m);vec4 K=mouthWorldFour(m,glueFour(m,vec4(rayDT,w),false));
        ''')
    region('float mouthHit(vec3 worldP','// The inertial rim has')
    region('float pgDenseTurn(', 'void pgStaticStep(')
    region('// Thickness-normalized transport:', 'uniform float uSingEps;')
    region('struct PD{','float scene4(')
    s=change(s,'if(repeatData.x<0.){nextRow=following;copy=-1;pmMarkerHit(row,X,K,best);continue;}','')
    region('uniform float uWindow[','uniform float uCutClock[')
    s=s.replace('uWindow[m]>0.?uWindow[m]:','').replace('&&uProperRanges[m].y<2.&&uWindow[m]==0.','')
    s=s.replace('&&uWindow[m]==0.','').replace('&&uWindow[2*rayPair]==0.','')
    region('float tau=P.x+s*D.x;', 'if(z>B)', 'float B=uParams.y*uScaleMap[m].x;')
    region('// An axially moving rim','for(int side=0;side<2;side++){','}\n ')
    region('float hit=pmHit(Y.yzw,', 'mouthUnresolvedDistance=min(previous,',
        'mouthDim=uParams*uScaleMap[m].x;float hit=mouthHitLocal(mouthLocalEvent(m,Y).yzw,mouthLocalFour(m,K).yzw,b-a);\n  ')
    region('PM F;vec4 X=glueFour(m,pmLocate', 'vec2 er=normalize(X.yz)',
        '''vec4 X=glueFour(m,mouthLocalEvent(m,vec4(t,q)),true);
 vec4 K=glueFour(m,mouthLocalFour(m,vec4(kt,v)),true),a=uScaleMap[m];
 ''')
    region('if(uWindow[m]>0.){','q=vec3(-s*k*X.w')
    region('vec4 a=fromCommon(m,t);','float speed=length(K.yzw);',
        '''vec4 a=uScaleMap[m];
 vec4 X=mouthWorldFour(m,glueFour(m,vec4(t*a.x+a.w-mouthClock(m),a.x*vec3(q.xy,k*q.z)),false));X.yzw+=center(m);
 vec4 K=mouthWorldFour(m,glueFour(m,vec4(kt,v.xy,k*v.z),false));
 ''')
    region('// Locate the subdisk boundary','// The unfolded outgoing line')
    region('pmHitMouth=-1;','shadeK=vec4(0.);shadeDistance=')
    region('if(chart!=0&&(chart==3||uProperPairs', 'vec3 sc=pgStaticScale(q)', 'if(chart==3){\n       ')
    region('}else{\n\n      PG M=pgMetric', 'float ts=chart>=3?', '}\n    shadeK=frame;')
    region('if(uDebug==8){PM F;vec4 E=pmLocate', 'q+=v*tp;', '''if(uDebug==8){vec4 E=mouthLocalEvent(hitMouth,vec4(rayTime+rayDT*tp,q+v*tp));outColor=vec4(tp,E.x,length(E.yz),E.w);return;}
      if(uDebug==9){outColor=vec4(1.,uParams.y,0.,float(hitMouth));return;}''')
    s=s.replace('uProperPairs[rayPair]==0&&','').replace('||uProperPairs[rayPair]!=0','')
    return s
def passage_shader(name,solid,fast=False):
    body=re.search('<script id="'+name+'"[^>]*>(.*?)</script>',src,re.S)[1]
    s=scaled(body)
    if not fast:s=wave(s)
    s=change(s,'void main(){',read('passages.glsl')+'\nvoid main(){\n lastBank=uCutContact.x;lastPiece=uCutContact.y;')
    if not solid:s=change(s,'void main(){',read('return-flow.glsl')+'\nvoid main(){')
    s=change(s,'float tp=FAR;int hitMouth=0;', 'float tp=FAR;int hitMouth=0,cutPiece=0;')
    # A certified outer hit cannot be on the removed face. Reclassifying a
    # thin radial strip as face would immediately send it back to the same rim.
    s=change(s,'inout float rayScale,int m){\n  rayPair=m/2;', 'inout float rayScale,int m,bool outerRim){\n  rayPair=m/2;')
    s=change(s,'if(rho<=uParams.x*(1.+2.e-6)){','if(!outerRim&&rho<=uParams.x*(1.+2.e-6)){')
    lim='tp' if solid else 'min(ts,tp)'
    s=change(s,'float tm=pmHit(q,v,rayTime,rayDT,m,'+lim+');if(tm<tp){tp=tm;hitMouth=m;}', '''int piece;
      float tm=atlasHit(m,vec4(rayTime,q),vec4(rayDT,v),'''+lim+''',piece);
      if(tm<tp){tp=tm;hitMouth=m;cutPiece=piece;}''')
    s=change(s,'externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);','''
      lastBank=-1;lastPiece=0;
      if(cutPiece==1||cutPiece==2||cutPiece==5){
        if(uRayMix>0.&&emptyLaps(hitMouth,cutPiece,vec4(rayTime,q),vec4(rayDT,v))){
          col=vec3(0.);sourceEnergy=1.;energyExponent=0.;nearestRow=-1;done=true;break;
        }
        crossCut(hitMouth,cutPiece,q,v,rayTime,rayDT,rayScale);
        events++;continue;
      }
      if(cutPiece==3)innerEntry(hitMouth,chart,q,v,rayTime,rayDT,rayScale);
      else externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth,cutPiece==4&&uWindow[hitMouth]==0.);''')
    s=s.replace('rimToFace(chart,q,v,sign(q.y));events++;continue;', '''rimToFace(chart,q,v,sign(q.y));
          if(uCut[2*rayPair].x!=0.&&uWindow[2*rayPair]==0.)flatExit(chart,q,v,rayTime,rayDT,rayScale);
          events++;continue;''')
    for arg in ('q.x','q[si]'):
        a='throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,'+arg+'>0.?1:0);'
        s=change(s,a,'lastBank=2*rayPair+('+arg+'>0.?1:0);lastPiece=4;'+a)
    s=change(s,'int pgStepCount=1;', '''if((chart==1||chart==2)&&uCut[2*rayPair].x!=0.&&uWindow[2*rayPair]==0.){
        flatExit(chart,q,v,rayTime,rayDT,rayScale);lastBank=-1;continue;
      }
      int pgStepCount=1;''')
    s=change(s,'shadeK=(Z-vec4(rayTime,q))', '''if(chart!=3&&uWindow[2*rayPair]>0.&&windowExit(chart,q,v,rayTime,rayDT,rayScale,Z)){
         events++;iter+=pgStepCount-1;continue;
       }
       shadeK=(Z-vec4(rayTime,q))''')
    s=s[:s.index('// A=0 charts use the signed')] + s[s.index('void rimToFace('):]
    s=s[:s.index('struct Cone {')] + s[s.index('vec3 rimScale('):]
    if not solid:
        s=change(s,'      if(cutPiece==1||cutPiece==2||cutPiece==5){','''      bool batched=uCapFlow.x>0.&&advanceReturn(hitMouth,cutPiece,q,v,rayTime,rayScale);
      if(cutPiece==1||cutPiece==2||cutPiece==5){''')
    if fast:
        s=inertial_kernel(s.replace('cutPiece==4&&uWindow[hitMouth]==0.', 'cutPiece==4'))
        s=change(s,'void main(){',read('empty-laps.glsl')+'\nvoid main(){')
        s=change(s,'        crossCut(hitMouth,cutPiece,q,v,rayTime,rayDT,rayScale);','''        if(!batched&&uRayMix==0.&&uLap.x>0.&&float(hitMouth+1)==uEmptyCone.x){
          int laps=advanceLaps(hitMouth,cutPiece,q,v,rayTime,rayDT,rayScale,lengthRay,min(96,uBudget-iter-1));
          events+=laps;
        }
        crossCut(hitMouth,cutPiece,q,v,rayTime,rayDT,rayScale);
        if(cutPiece==2&&uRayMix==0.&&uLap.x>0.&&float((hitMouth^1)+1)==uEmptyCone.x){
          int extra=expandLaps(hitMouth^1,q,v,rayTime,rayScale,lengthRay,min(16,uBudget-iter-1));
          events+=extra;iter+=extra;
        }''')
        return s
    # In a matched pair all six control components agree, including their
    # derivatives. For axial translation on the rim only N = 1 + A*s*sin(beta)
    # survives. Keep dA/dt and temporal momentum, including spacelike probes.
    s=s.replace('PC A=pgControlA(pair,z.x),B=pgControlB(pair,z.x);',
        'PC A=pgControlA(pair,z.x),B=A;if((uPassageFlags[pair]&1)==0)B=pgControlB(pair,z.x);')
    s=change(s,'PG pgMetric(int pair,int chart,vec4 z){','uniform int uPassageFlags[8];\nPG pgMetric(int pair,int chart,vec4 z){')
    s=change(s,'void pgUnitFlow(int pair,int chart,vec4 z,vec4 p,out vec4 dz,out vec4 dp){','''void pgUnitFlow(int pair,int chart,vec4 z,vec4 p,out vec4 dz,out vec4 dp){
 if(chart==3&&(uPassageFlags[pair]&2)!=0){
  PC A=pgControlA(pair,z.x);
  float h=uParams.z,S=sin(z.y),C=cos(z.y),sb=sin(z.z),cb=cos(z.z);
  float b=uParams.y/h-C,r=uParams.x+h*b*cb,s=h*z.y,T=s*sb;
  float N=1.+A.a.z*T,kt=uRayMix==0.?-length(p.yzw/vec3(1.,b,r))/N:-p.x/(N*N);
  vec3 k=p.yzw/vec3(1.,b*b,r*r);
  pgUnitGeometry=vec4(N,1.,b,r);
  dz=vec4(h*kt,k.xy,h*k.z);
  dp=vec4(0.,b*S*k.y*k.y+h*r*S*cb*k.z*k.z,-h*r*b*sb*k.z*k.z,0.)
     -N*kt*kt*vec4(h*A.ad.z*T,h*A.a.z*sb,A.a.z*s*cb,0.);
  return;
 }''')
    return s[:s.index('float ptDiscriminant(')] + s[s.index('uniform float uSingEps;'):]
before(7330,'<script id="passageFastShader" type="x-shader/x-fragment">'+passage_shader('fragmentShader',False,True)+'</script>')
for name,key in [('fragmentShader','passage'),('solidFragmentShader','passageSolid')]:
    before(7330,'<script id="'+key+'Shader" type="x-shader/x-fragment">'+passage_shader(name,key=='passageSolid')+'</script>')
edit(14900,"sim:'simfragmentShader'", "passageFast:'passageFastShader',passage:'passageShader',passageSolid:'passageSolidShader',sim:'simfragmentShader'")
edit(16491,"['sim','simFixed'", "['passageFast','passage','passageSolid','sim','simFixed'")
edit(16487,"if(p?.thin)", "if(p?.cuts)return p.moving||geometry.pulsing?'passage':'passageFast';\n if(p?.thin)")
edit(15701,'if(geometry.scaled){','if(geometry.scaled||geometry.proper.cuts){')
edit(15701,'const p=properPrograms.simSolid;', 'const p=geometry.proper.cuts?properPrograms.passageSolid:properPrograms.simSolid;')
after(16431,"  if(passLocations['uCut[0]'])bindPassage(passLocations);")
before(14172,read('return-flow.js')+'\n'+read('passages.js')+'\n'+read('passage-walk.js'))
# Keep the fixed point representable when successive dilations send ct
# from a large camera epoch to a fraction of the mouth thickness.
edit(14850,'unitsEpoch=camera.coordinateTime;', 'unitsEpoch=geometry.proper?.cuts&&passageCone()[3]>0?0:camera.coordinateTime;')
edit(12428,'scales(st){','metricScales(st){')
edit(12435,'this.scales(st)','this.metricScales(st)')
after(16360,'  updatePassageStatus();')
# Use the same GJK / motion envelopes to identify candidate holes. Invalid
# frames or data are never treated as a geometrical overlap.
edit(14565,'for(let i=0;i<data.tracks.length;i++)for(let j=i+1;j<data.tracks.length;j++){', '''for(let i=0;i<data.tracks.length;i++)for(let j=i+1;j<data.tracks.length;j++)clearance=Math.min(clearance,validatePair(g,data,i,j));
 return {ok:true,clearance,allTimes:true,method:'proper-worldtube-lipschitz-certificate'};
}
function validatePair(g,data,i,j){const r=g.R+g.a;let clearance=Infinity;''')
edit(14565,'continue;', 'return clearance;',2)
L[14567]=' return clearance;'
edit(14569,'P.validate=validate;', 'P.validatePair=validatePair;P.validate=g=>PortalPassage.prepare(g,validate);')
edit(14304,'return this.intersectMouth4(i,st.q,time,k,left);', '''if(p.cuts?.[i])return PassageWalk.hit(this,i,st.q,time,k,left,st.cutContact,this.intersectMouth4);
    return this.intersectMouth4(i,st.q,time,k,left);''')
edit(14304,'st.q=add(st.q,','delete st.cutContact;st.q=add(st.q,')
edit(14304,'if(!hit)break;if(p.thin)', 'if(!hit)break;if(hit.kind){install(PassageWalk.enter(this,hit,st,time,k,vs));transitions++;}else if(p.thin)')
before(14305,'''  const recut=p.cuts?.[2*(st.pair||0)];
  if(recut&&!recut.inset&&st.chart!==3){install(PassageWalk.exit(this,st,time,k,vs,st.chart===1?1:-1));transitions++;continue;}''')
for n in [12513,12621]:edit(n,'use(this.rimToFace','if(options.stopAtInner)return {...result(true),innerSide:side};use(this.rimToFace')
edit(14305,'{stopAtExit:true}', '{stopAtExit:true,stopAtInner:!!recut}')
edit(14305,'r.ok&&!r.exitSide?', 'r.ok&&!r.exitSide&&!r.innerSide?')
edit(14305,'if(r.exitSide){','if(r.innerSide){install(PassageWalk.exit(this,st,time,k,vs,r.innerSide));transitions++;}else if(r.exitSide){')
edit(14310,'const r=this.rimToFace', 'if(recut&&!recut.inset){install(PassageWalk.exit(this,st,time,k,vs,Math.sign(st.q[1])));transitions++;continue;}const r=this.rimToFace')
before(14335,'''  if(recut?.inset&&st.chart!==3){
    const event=PassageWalk.windowExit(this,st,time,k,vs,h);
    if(event){install(event);left-=event.distance;travelled+=event.distance;transitions++;continue;}
  }''')
edit(14267,'return r;', 'if(this.proper.cuts?.[i])r.state.cutContact={i,kind:4};return r;')
edit(16723,'params:{...params},','params:{...params},...(geometry.proper?.passage?{passage:structuredClone(geometry.proper.passage)}:{}),')
edit(16723,'thinContact:camera.', 'cutContact:camera.state.cutContact,thinContact:camera.')
edit(16648,"geometry.scaled&&camera.mode", "(geometry.scaled||geometry.proper?.cuts)&&camera.mode")
edit(16247,'if(camera.state.chart','ProperPortal.validate(target);if(camera.state.chart')
L[16296]='' # setCamera below checks the event in the actual atlas.
for n,g,i,x,t in [(16249,'target','j','camera.state.q','camera.coordinateTime'),(16736,'geometry','m','state.q','eventTime'),(16911,'geometry','i','q','s.coordinateTime')]:
    edit(n,'Math.hypot(Math.max(0,Math.hypot(p[0],p[1])-params.R),p[2])<params.a-'+g+'.eps',f'PortalPassage.removed({g},{i},{x},{t},p)')
before(17080,read('bind-flow.js')+'\n'+read('return-region.js')+'\n'+read('passage-editor.js'))
after(16431,"  if(passLocations['uReturnRegion[0]'])uniform('uReturnRegion[0]','uniform4fv',returnRegions());")
