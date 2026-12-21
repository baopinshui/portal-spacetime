from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'src'))
import build
from build import change as rep,region
sys.path.insert(0,str(here.parent/'grow'))
from build_growth import pol
import numpy as np
from scipy.integrate import cumulative_simpson
def read(f):return (here/f).read_text('utf-8')

def brake():
    x=np.linspace(0,1,8193)
    b=(.2/1.5)*(1-x**3*(10-15*x+6*x*x))
    p=13*np.sqrt(1-b[0]**2)+2*cumulative_simpson(np.sqrt(1-b*b),x=x,initial=0)
    return read('brake.glsl').replace('STOPP',pol(x,p,'x')).replace('STOPX',pol(p,x,'b')).replace('STOP',str(p[-1]))

def shader(s):
    s=region(s,'// One half-period of contraction','uniform float uControlSpan',read('clocks.glsl')+'\n'+brake()+'\n')
    s=rep(s,'PM pmAt(int m,float t){PM P;', '''PM pmAt(int m,float t){PM P;
 if(m==1){
   float beta;
   P.z=stopCentre(t,beta);
   P.F=mat4(boostZ(vec4(1.,0.,0.,0.),beta),vec4(0.,-1.,0.,0.),vec4(0.,0.,1.,0.),boostZ(vec4(0.,0.,0.,-1.),beta));
   P.a=vec3(0.,0.,-properAccel(t).x);P.w=vec3(0.);return P;
 }''')
    s=rep(s,'P=pmAt(m,t);return vec4(t,pmInverse(P,X-P.z).yzw);','''if(m==1){
   float beta;vec4 E=properEvent(X,beta);P=pmAt(1,E.x);return E*vec4(1.,-1.,1.,-1.);
 }
 P=pmAt(m,t);return vec4(t,pmInverse(P,X-P.z).yzw);''')
    s=rep(s,'vec3(0.);vec4 info=uProperRanges[m];if(info.y<2.)return C;', '''vec3(0.);vec4 info=uProperRanges[m];
 if(m==1){vec2 aa=properAccel(t);C.a.z=-aa.x;C.ad.z=-aa.y;return C;}
 if(info.y<2.)return C;''')
    s=rep(s,'accelerated=(uProperMotionBits[pair]&1)!=0,rotating=(uProperMotionBits[pair]&6)!=0','accelerated=true,rotating=true')
    i=s.index('float cutHit(');j=s.index('void flatExit(',i)
    cut=s[i:j].replace('m==0?1.:.5','m==0?1.:Q').replace('vec4(.5,2.,','vec4(Q,1./Q,').replace('-3.5*b/uInvC','-START*b/uInvC')
    s=s[:i]+read('aperture.glsl')+'\n'+cut+s[j:]
    s=rep(s,'float a=pmHit(Y.yzw,K.yzw,Y.x,K.x,m,limit-d);','float a=m==1?localAperture(Y,K,limit-d,false):pmHit(Y.yzw,K.yzw,Y.x,K.x,m,limit-d);')
    s=rep(s,'rayScale*=speed;chart=0;', '''rayScale*=speed;chart=0;
  if(separated(m,sca.y))moveBank(bank(m,X),q,v,rayTime,rayDT,rayScale);''')
    s=rep(s,'float B=uParams.y*(uPulse[m]', '''if(separated(m,tau)){
     if(z>0.){best=limit=s;piece=1;}continue;
   }
   float B=uParams.y*(uPulse[m]''')
    s=rep(s,'if(last==4&&H.z==0.', 'if(last==4&&!separated(m,P.x)&&H.z==0.')
    s=rep(s,'return best;\n}\n// The old disk solver', '''if(last!=6&&D.w!=0.){
    float l=-P.w/D.w;
    if(l>0.&&l<limit&&separated(m,P.x+l*D.x)){
      vec2 q=P.yz+l*D.yz;
      if(dot(q,q)<R*R){best=l;piece=6;}
    }
  }
 return best;
}
// The old disk solver''')
    s=rep(s,'if(hit>=b-a)continue;', 'if(hit>=b-a||separated(m,mouthLocalEvent(m,Y+hit*K).x))continue;')
    s=rep(s,'if(piece==2)X.w=', 'if(piece==6)X.w=0.;if(piece==2)X.w=')
    # Evaluate labels in their own lifts, including the proper unit conversion.
    s=rep(s,'float nearestAttachedGlyph=0.;','float nearestAttachedGlyph=0.;float labelUnit=1.;')
    s=rep(s,'sourceEnergy=emitterFrequency(K,nearestAttached?nearestAttachedU:obj(row,1),rayScale)/obj(row,11).z;', 'sourceEnergy=emitterFrequency(K,nearestAttached?nearestAttachedU:obj(row,1),rayScale)/obj(row,11).z*(nearestAttached?labelUnit:1.);')
    s=rep(s,'void pmMarkerHit(int row,vec4 X,vec4 K,inout float best){',read('label.glsl')+'''
void pmMarkerHit(int row,vec4 X,vec4 K,inout float best){
 if(obj(row,13).y>.5){dynamicLabel(row,X,K,best);return;}
 ''')
    s=rep(s,'nearestAttachedU=U/sqrt(n2);best=l;', 'nearestAttachedU=U/sqrt(n2);labelUnit=1.;best=l;')
    s=rep(s,'if(chart==3)p=v*rimScale(q);\n  vec3 col=', '''if(chart==3)p=v*rimScale(q);
  // Rebase the camera across the cylindrical cuts at r=2,6,18 m.
  if(uCamTime>0.)for(int j=0;j<3;j++){
    if(length(q.xy)<=2.)break;
    moveBank(1,q,v,rayTime,rayDT,rayScale);
  }
  vec3 col=''')
    s=rep(s,'rayTime+flightEpoch()>-3.5/uInvC&&uCut[2*rayPair]', 'abs(rayTime)*uInvC<START&&uCut[2*rayPair]')
    s=rep(s,'if(chart==3&&(uProperPairs[rayPair]==0||rayTime+flightEpoch()', 'if(chart==3&&abs(rayTime)<START/uInvC&&(uProperPairs[rayPair]==0||rayTime+flightEpoch()')
    s=rep(s,'>-12.*flightSecond()', '>-A0/Q*flightSecond()')
    s=rep(s,'if(mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=min(ts,tp)){','''float earlier=min(tp,ts),dd=earlier;
      collarHit(vec4(rayTime,q),vec4(rayDT,v),dd,hitMouth,cutPiece);
      if(dd<earlier)tp=dd;
      if(mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=min(ts,tp)){''')
    s=rep(s,'if(cutPiece==1||cutPiece==2||cutPiece==5){','if(cutPiece==1||cutPiece==2||cutPiece==5||cutPiece==6){')
    s=rep(s,'if(cutPiece==3)innerEntry','''if(cutPiece>=9){
        moveBank(10-cutPiece,q,v,rayTime,rayDT,rayScale);pmHitMouth=-1;cutPiece=0;
      }
      if(cutPiece==3)innerEntry''')
    return s
def generate():
    text=rep(build.render(),'unitsEpoch=lightC()>100?0:camera.coordinateTime;','unitsEpoch=0;')
    text=rep(text,'if(view){gl.enable(gl.SCISSOR_TEST);gl.scissor(...view.rect);}', 'if(view){gl.viewport(0,0,...view.size);gl.enable(gl.SCISSOR_TEST);gl.scissor(...view.rect);}')
    text=rep(text,'bindReturnFlow(1,.5,Math.atanh(.6/lightC()),','bindReturnFlow(1,1/3,Math.atanh(.2/lightC()),')
    text=rep(text,build.read('scene.js'),read('camera.js'))
    text=rep(text,'c=b.unitC,S=Math.sqrt(c*c-.36);','c=b.unitC,S=Math.sqrt(c*c-.2**2);')
    text=rep(text,'b.velocity[2]*c-.6','b.velocity[2]*c-.2')
    text=rep(text,'...b,weylScale:.5,pulse:undefined','...b,weylScale:1/3,pulse:undefined')
    text=rep(text,'bi=i?.5:1,bj=j?.5:1;','bi=i?1/3:1,bj=j?1/3:1;')
    i=text.index('<script id="passageShader"')
    j=text.index('</script>',i)
    return text[:i]+shader(text[i:j])+text[j:]
if __name__=='__main__':sys.stdout.buffer.write(generate().encode('utf8'))
