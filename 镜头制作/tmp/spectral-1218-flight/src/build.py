from pathlib import Path
import re
here=Path(__file__).resolve().parent
def read(f):return (here/f).read_text('utf-8')
src=read('../../../portal_realtime_v3_3.html')
def change(s,x,y):
 if not x in s:raise Exception(x)
 return s.replace(x,y)
def region(s,x,y,r):
 i=s.index(x);return s[:i]+r+s[s.index(y,i+len(x)):]
def cpu(s):
 # Relative clocks: s = c/gamma, sigma = integral of d(tau)/lambda.
 s=change(s,'function local(s,t){','''function local(s,t){
  if(s.flight){
    const S=s.flight,u=t/S;
    if(u<=-10)return {l:1,t:t-(2+4*Math.SQRT2)*S,H:0};
    if(u>=-6)return {l:.5,t:t*2,H:0};
    const a=(u+10)*Math.PI/4;
    return {l:.75+.25*Math.cos(a),t:S*(-12-4*Math.SQRT2+8*Math.SQRT2/Math.PI*Math.atan2(Math.sin(a/2)/Math.SQRT2,Math.cos(a/2))),H:-Math.PI/16/S*Math.sin(a)};
  }''')
 s=change(s,'function common(s,t){','''function common(s,t){
  if(s.flight){
    const S=s.flight,u=t/S;
    if(u<=-12-4*Math.SQRT2)return {l:1,t:t+(2+4*Math.SQRT2)*S,H:0,Hd:0};
    if(u>=-12)return {l:.5,t:t/2,H:0,Hd:0};
    const a=(u+12+4*Math.SQRT2)*Math.PI/(8*Math.SQRT2),x=2*Math.atan2(Math.SQRT2*Math.sin(a),Math.cos(a)),w=Math.PI/4/S,l=.75+.25*Math.cos(x);
    return {l,t:x/w-10*S,H:-w*.25*Math.sin(x),Hd:-w*w*.25*l*Math.cos(x)};
  }''')
 s=change(s,'if(p.separation)return p.separation;', '''if(p.separation)return p.separation;
 if(g.mouths.length===2&&g.scales[1].e&&g.mouths[1].pulse.phase===90&&g.a===.048){
   const b=g.mouths[1],c=b.unitC,S=Math.sqrt(c*c-.36);
   if(![1.5,299792458].includes(c)||Math.abs(b.velocity[2]*c-.6)>1e-8||g.R!==2)throw Error('flight parameters');
   // Before the handover the two excluded solids have a gap. Afterwards
   // use v3.3's own certified constant-ratio continuation and its cut.
   const h=new PortalGeometry({R:g.R,a:g.a,h:g.h,mouths:[g.mouths[0],{...b,weylScale:.5,pulse:undefined}]});
   const check=prepare(h,original);
   if(!h.proper.cuts||!(-12*S < -10))throw Error('no flat overlap');
   g.scales[1].flight=S;p.cuts=h.proper.cuts;p.passage=h.proper.passage;p.passageFlags=new Int32Array(8);
   P.install(g);return p.separation=check;
 }''')
 s=change(s,'bi=g.scales[i].b,bj=g.scales[j].b;', 'bi=i?.5:1,bj=j?.5:1;')
 s=change(s,'if(p.cuts?.[i])return PassageWalk.hit(this,i,st.q,time,k,left,st.cutContact,this.intersectMouth4);','''if(p.cuts?.[i]){
    const E=this.localEvent(i,time,st.q),D=this.localFour(i,k),b=i?.5:1;
    let edge=(-3.5*this.mouths[0].unitC*b-E.time)/D[0];
    // Let a ray already inside the developed disk finish this chord.
    // A null chord needs at most 2*hypot(R,a) of common time in this slab.
    if(edge>0&&edge<left){
      const q=add(E.q,mul(D.slice(1),edge));
      if(Math.abs(q[2])<this.a*b&&Math.hypot(q[0],q[1])<this.R*b)edge+=2*Math.hypot(this.R,this.a)*b/(-D[0]);
    }
    if(edge>0){
      const h=PassageWalk.hit(this,i,st.q,time,k,Math.min(left,edge),st.cutContact,function(i,q,t,v,max){
        const e=this.localEvent(i,t,q),r=PortalMotion.discHit(e.q,D.slice(1),this.R*b,this.a*b,max);
        return r?{...r,i,localTime:e.time+D[0]*r.t,localK:D}:null;
      });
      if(h||edge>=left)return h;
    }
    const start=Math.max(0,edge),a=this.intersectMouth4(i,add(st.q,mul(k.slice(1),start)),time+k[0]*start,k,left-start);
    return a?{...a,t:a.t+start}:null;
   }''')
 s=change(s,'const recut=p.cuts?.[2*(st.pair||0)];','const recut=time>-3.5*this.mouths[0].unitC&&p.cuts?.[2*(st.pair||0)];')
 return s
def gpu(s):
 # A static arc advances ct by at most .28*quality metres per step.
 # Only use the conserved static momentum when the entire remaining
 # budget is contained in the flat-scale part of the common clock.
 s=change(s,'if(uProperPairs[rayPair]==0&&chart==3){',
  'if(chart==3&&(uProperPairs[rayPair]==0||rayTime+flightEpoch()-.28*pow(uStep/.1,.2)*float(uBudget-iter)>-12.*flightSecond())){')
 s=region(s,'vec2 atLocal(int m,float t){','uniform float uControlSpan',read('scale.glsl')+'\n')
 i=s.index('float cutHit(');j=s.index('void flatExit(',i)
 p=s[i:j].replace('uScaleMap[m].x','(m==0?1.:.5)')
 p=change(p,'float atlasHit(', 'float lateHit(')
 p=change(p,'float hit=pmHit(Y.yzw,K.yzw,Y.x,K.x,m,b-a);','''mouthDim=uParams*(m==0?1.:.5);
  float hit=mouthHitLocal(mouthLocalEvent(m,Y).yzw,mouthLocalFour(m,K).yzw,b-a);''')
 p=change(p,'void crossCut(','''float atlasHit(int m,vec4 X,vec4 K,float limit,out int piece){
  float b=m==0?1.:.5;
  float edge=(-3.5*b/uInvC-(mouthLocalEvent(m,X).x+flightEpoch()))/mouthLocalFour(m,K).x;
  if(edge>0.&&edge<limit){
    vec3 q=mouthLocalEvent(m,X+edge*K).yzw;
    if(abs(q.z)<b*uParams.y&&length(q.xy)<b*uParams.x)edge+=2.*length(uParams.xy)*b/(-mouthLocalFour(m,K).x);
  }
  if(edge>0.){
    float late=lateHit(m,X,K,min(edge,limit),piece);
    if(late<FAR*.5||edge>=limit)return late;
  }
  float d=max(0.,edge);vec4 Y=X+d*K;
  piece=0;float before=mouthUnresolvedDistance;mouthUnresolvedDistance=FAR;
  float a=pmHit(Y.yzw,K.yzw,Y.x,K.x,m,limit-d);
  mouthUnresolvedDistance=min(before,d+mouthUnresolvedDistance);
  return d+a;
 }
void crossCut(''')
 p=change(p,'vec4 a=uScaleMap[m],b=uScaleMap[j];','vec4 a=m==0?vec4(1.):vec4(.5,2.,0.,0.),b=m==0?vec4(.5,2.,0.,0.):vec4(1.);')
 p=change(p,'X.x+=uCutClock[m];','X.x+=flightEpoch()*(b.x*a.y-1.);')
 p=change(p,'a=uScaleMap[m];','a=m==0?vec4(1.,1.,0.,0.):vec4(.5,2.,flightEpoch(),0.);')
 s=s[:i]+p+s[j:]
 s=change(s,'uCut[2*rayPair].x!=0.&&uWindow[2*rayPair]==0.', 'rayTime+flightEpoch()>-3.5/uInvC&&uCut[2*rayPair].x!=0.&&uWindow[2*rayPair]==0.')
 return s
def instrument(a):
 a=change(a,'let unit=this.scaled?(input.ruler??1):1;', 'let logE=0,unit=this.scaled?(input.ruler??1):1;')
 a=change(a,'if(st.chart===0){const hit=this.mouths.map((_,i)=>{if(p.thin', '''if(st.chart===0){
   if(this.capture){
    const speed=norm(k.slice(1));
    logE+=Math.log2(speed)-2*Math.log2(unit)-(carried?Math.log2(Math.abs(md(vs.at(-1),vs.at(-1)))):0);
    if(carried)vs[vs.length-1]=[1,0,0,0];
    unit=1;k=mul(k,1/speed);k[0]=-1;
    this.capture(st,time,k,logE,false);
   }
   const hit=this.mouths.map((_,i)=>{if(p.thin''')
 a=change(a,'time+=k[0]*h;left-=h;travelled+=h;if(!hit)break;if(hit.kind)', '''time+=k[0]*h;left-=h;travelled+=h;
   if(this.capture){
    this.capture(st,time,k,logE,true,hit);
    if(hit?.i===0&&time<=0&&time>=-6*this.R&&this.mouths[0].unitC>100){
      const r=capAdvance(this,st,time,k,hit,logE);
      if(r){time=r.T;k=r.k;logE=r.logE;hit.kind=3;this.capture(st,time,k,logE,r);}
    }
   }
   if(!hit)break;if(hit.kind)''')
 return a
def render():
 s=instrument(cpu(src)).replace('const label=p[1]>0;', 'const label=p[1]>0;if(!label)continue;').replace('[10,512,384,12]','[10,2048,384,12]');u=s.index('<script id="passageShader"');v=s.index('</script>',u)
 s=s[:u]+gpu(s[u:v])+s[v:]
 s=change(s,'unitsEpoch=geometry.proper?.cuts&&passageCone()[3]>0?0:camera.coordinateTime;', 'unitsEpoch=lightC()>100?0:camera.coordinateTime;')
 s=change(s,'[.19*S,.25*S,.05*S]', '[.19*S,.25*S,.018*S]')
 s=change(s,'bindReturnFlow(source,k,Math.asinh(sh),R,h,geometry.h*a,markers&&.95*h<.095*R?.09:0,markers&&.95*h<.05*R?.18:0);','bindReturnFlow(1,.5,Math.atanh(.6/lightC()),R,h,geometry.h*a,0,0);')
 return s.replace('</body>','<script>'+read('scene.js')+'</script></body>')
def html():
 a=src[src.index('<script>/* Exact atlas'):src.index('<script>/* UI and WebGL2 host')]
 a=cpu('\n'.join(re.findall(r'<script[^>]*>([\s\S]*?)</script>',a)))
 # Observe the completed face step in common coordinates, without changing
 # its length, interpolation at chart boundaries or the ray's momentum.
 a=change(a,'time=r.z[0];st.q=r.z.slice(1);const end=metric(this,st,time);',
   '''if(this.faceStep&&st.chart!==3)this.faceStep(z,r.z,st.chart);
  time=r.z[0];st.q=r.z.slice(1);const end=metric(this,st,time);''')
 return instrument(a)
if __name__=='__main__':
 import sys
 if 'gpu' in sys.argv:sys.stdout.buffer.write(render().encode())
 elif 'cpu' in sys.argv:sys.stdout.buffer.write((html()+'\n'+read('scene.js')).encode())
 else:
  body=read('viewer.htm').replace('/*SCENE*/',read('scene.js')).replace('/*ENGINE*/',html()+'\n'+read('scene.js')+'\n'+read('fold.js')).replace('/*UI*/',read('view.js'))
  (here.parent/'光路时空图.html').write_text(body,'utf8')


