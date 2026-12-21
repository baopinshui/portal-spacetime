# Include the shooting geometry only, without saved UI or diagnostics.
film_data=json.dumps(json.loads(read('film-scenes.json')),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
before(17080,'const filmScenes='+film_data+';\n'+read('film.js'))
# Stop the recorded free fall in proper time, before the accumulation event.
# An explicit resume continues the live observer.
after(16649,"""  const duration=settings.tour?.duration;
  if(duration&&camera.mode==='free'&&camera.properTime<duration*lightC()){
   const remaining=duration-camera.properTime/lightC();
   if(remaining<=dt*settings.timeScale){
    advanceFlight(remaining,input);changeTimeScale(0);return;
   }
  }""")
edit(16650,'let elapsed=Math.max(0,Math.min(dt,.08))*PortalStudioCore.timeScale(settings.timeScale);',"""advanceFlight(Math.max(0,Math.min(dt,.08))*PortalStudioCore.timeScale(settings.timeScale),input);
}
function advanceFlight(elapsed,input){""")

# A lift is chart metadata, like the existing return cut. Carry its index
# through chart switches and scene snapshots, not through the ray integrator.
before(14172,read('development.js'))
edit(14165,'PortalScale.prepare(g);','PortalScale.prepare(g);g.development=PortalDevelopment.prepare(g);')
before(17080,read('development-bind.js'))
edit(16487,'if(p?.cuts)',"if(geometry.development)return 'passageFast';\n if(p?.cuts)")
after(16431,"  if(passLocations.uLift)bindDevelopment();")
edit(16723,'state:{','state:{...(camera.state.lift?{lift:{...camera.state.lift}}:{}),')
edit(14302,'const out=(ok,reason=',"let lift=input.lift;const out=(ok,reason=")
edit(14302,'if(this.scaled){','if(lift)st.lift=lift;\n   if(this.scaled){')
edit(14302,'const install=r=>{','const install=r=>{if(this.development&&r.state.chart===0){this.development.exit(r,time,r.side,lift?.n??0);lift=r.state.lift;}')
edit(14267,'return r;', 'if(this.development)r.side=side;return r;')
edit(14304,'const hit=this.mouths.map','const hit=this.development?this.development.hit(st,time,k,left):this.mouths.map')
edit(14304,'if(!hit)break;', 'if(!hit)break;if(hit.n!==undefined)lift={n:hit.n};')
edit(14266,'r.gain=1/T.l;', 'r.gain=(hit.scale??1)/T.l;')
edit(14305,'if(!p.pairs[st.pair||0])','if(this.development||!p.pairs[st.pair||0])')
edit(16736,'if(state.chart===0)for',"""if(state.chart===0&&geometry.development){
   if(geometry.development.contains(state,eventTime))throw Error('相机位置位于展开门的挖除区域。');
  }else if(state.chart===0)for""")

def developed_passage(html):
    # Add the two analytic developments to the fixed inertial passage kernel.
    # Leave the common throat, seam, object and radiometry code intact.
    i=html.index('<script id="passageFastShader"')
    j=html.index('</script>',i)
    s=html[i:j]
    def replace(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError(('development',a,s.count(a)))
        s=s.replace(a,b)
    declarations,body=read('development.glsl').split('void liftCandidate',1)
    replace('void externalToThroat4(',declarations+'\nvoid externalToThroat4(')
    replace('void main(){','void liftCandidate'+body+'''
void main(){
  inDevelopment=uLift.w>0.;liftEntry=uLiftEntry;''')
    replace('float speed=length(K.yzw);q=X.yzw;rayTime=X.x;', '''if(uLift.x>0.){
          inDevelopment=m==1;
          if(inDevelopment){
            float factor=liftEntry.y/sca.x;
            X.yzw=liftOrigin(liftEntry)+(X.yzw-center(1))*factor;
            X.x=(rayTime-liftEntry.z/uInvC)*liftEntry.y;rayScale/=factor;
          }
        }
        float speed=length(K.yzw);q=X.yzw;rayTime=X.x;''')
    replace('int row=nextRow;', 'int row=nextRow;if(uLift.x>0.&&row>=uObjectCount-int(uLift.z))break;')
    replace('shadeK=frame;float ts=chart>=3?FAR:scene4(','''shadeK=frame;
    if(chart==0&&inDevelopment){
      bool marker;float hit=liftHit(q,v,frame,marker);
      if(hit>=FAR*.5){outColor=vec4(0.,0.,0.,1.);return;}
      if(marker){
       rayScale*=liftEntry.w;shadeDistance=hit/liftEntry.y;shadeLength=lengthRay/liftEntry.y;
       done=true;break;
      }
      float factor=liftEntry.y/uScaleMap[1].x;
      q=center(1)+(q+v*hit-liftOrigin(liftEntry))/factor;
      float localTime=liftEntry.z/uInvC+(rayTime+rayDT*hit)/liftEntry.y;
      rayTime=0.;lengthRay+=hit;rayScale*=factor;
      externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,1,false);
      rayTime=localTime;if(chart==3)p=v*rimScale(q);
      events++;continue;
    }
    float ts=chart>=3?FAR:scene4(''')
    replace('float tp=FAR;int hitMouth=0,cutPiece=0;', '''if(uLift.x>0.){
        mouthDim=uPairShape[0]*uScaleMap[0].x;
        float hit=mouthHitLocal(transpose(basis(0))*(q-center(0)),transpose(basis(0))*v,ts);
        if(hit>=ts||hit>=FAR*.5){
          if(nearestRow<0){col=sky(v);sourceEnergy=-rayDT*rayScale;}
          done=true;break;
        }
        q+=hit*v;rayTime+=rayDT*hit;lengthRay+=hit;
        externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,0,false);
        if(chart==3)p=v*rimScale(q);events++;continue;
      }
      float tp=FAR;int hitMouth=0,cutPiece=0;''')
    return html[:i]+s+html[j:]
