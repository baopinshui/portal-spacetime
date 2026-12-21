from pathlib import Path
import sys
import numpy as np
from scipy.integrate import cumulative_simpson
from numpy.polynomial import Polynomial
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here.parent/'src'))
import build
from build import change as rep
def read(f):return (here/f).read_text('utf-8')
def pol(x,y,u):
    p=Polynomial.fit(x,y,15)
    assert np.max(abs(p(x)-y))<1.e-7
    z='(('+u+')*'+str(p.mapparms()[1])+'+'+str(p.mapparms()[0])+')'
    a='0.'
    for c in p.coef[::-1]:
        a='('+str(c)+'+'+z+'*'+a+')'
    return a
def clocks():
    x=np.linspace(0,1,8193)
    b=.4*(1-x**3*(10-15*x+6*x*x))
    p=9*np.sqrt(.84)+2*cumulative_simpson(np.sqrt(1-b*b),x=x,initial=0)
    return read('motion.glsl').replace('STOPP',pol(x,p,'x')).replace('STOPX',pol(p,x,'b')).replace('STOP',str(p[-1]))
def patch(s):
    s=rep(s,'float flightEpoch()',clocks()+'\nfloat flightEpoch()')
    s=rep(s,'if(u>=-6.)return vec2(.5,0.);','if(u>=-6.)return bore(t);')
    s=rep(s,'if(u>=-6.)return vec2(t*2.+e,.5);','if(u>=-6.)return opening(t);')
    s=rep(s,'if(u>=-12.)return vec4(.5,.5*(t-e),0.,0.);','if(u>=-12.)return aperture(t);')
    s=rep(s,'PM pmAt(int m,float t){PM P;', '''PM pmAt(int m,float t){PM P;
 if(m==1&&t>=tc(8.)){
   float beta;
   P.z=stopCentre(t,beta);
   P.F=mat4(boostZ(vec4(1.,0.,0.,0.),beta),vec4(0.,-1.,0.,0.),vec4(0.,0.,1.,0.),boostZ(vec4(0.,0.,0.,-1.),beta));
   P.a=vec3(0.,0.,-properAccel(t).x);P.w=vec3(0.);return P;
 }''')
    s=rep(s,'P=pmAt(m,t);return vec4(t,pmInverse(P,X-P.z).yzw);','''if(m==1&&t>=tc(7.)){
   float beta;vec4 E=properEvent(X,beta);P=pmAt(1,E.x);return E*vec4(1.,-1.,1.,-1.);
 }
 P=pmAt(m,t);return vec4(t,pmInverse(P,X-P.z).yzw);''')
    s=rep(s,'vec3(0.);vec4 info=uProperRanges[m];if(info.y<2.)return C;', '''vec3(0.);vec4 info=uProperRanges[m];
 if(m==1){vec2 aa=properAccel(t);C.a.z=-aa.x;C.ad.z=-aa.y;return C;}
 if(info.y<2.)return C;''')
    s=rep(s,'accelerated=(uProperMotionBits[pair]&1)!=0,rotating=(uProperMotionBits[pair]&6)!=0','accelerated=true,rotating=true')
    s=rep(s,'rayScale*=speed;chart=0;', '''rayScale*=speed;chart=0;
  if(separated(m,sca.y)){
    int j=bank(m,X);moveBank(j,q,v,rayTime,rayDT,rayScale);
  }''')
    s=rep(s,'float cutHit(',read('hit.glsl')+'\nfloat cutHit(')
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
    s=rep(s,'void pmMarkerHit(int row',read('label.glsl')+'\nvoid pmMarkerHit(int row')
    s=rep(s,'vec4 info=uProperRanges[m];if(uPulse[m].x>0.&&uProperMeta[m].x<.5){','''vec4 info=uProperRanges[m];
 if(m==1)lateLabel(row,X,K,best);
 if(uPulse[m].x>0.&&uProperMeta[m].x<.5){''')
    s=rep(s,'if(d<2.e-5){if(steady)P=pmAt','if(d<2.e-5){if(m==1&&local.x>=tc(9.)/qGamma())return; if(steady)P=pmAt')
    s=rep(s,'float emitterFrequency(vec4 K,vec4 U,float rayScale){','''float emitterFrequency(vec4 K,vec4 U,float rayScale){
    if(abs(mdot4(U,U)+1.)>.01)return rayScale*mdot4(K,U);''')
    s=rep(s,'if(chart==3)p=v*rimScale(q);\n  vec3 col=', '''if(chart==3)p=v*rimScale(q);
  if(uCamTime>0.)for(int id=0;id<2;id++){if(length(q.xy)<=2.)break;moveBank(1,q,v,rayTime,rayDT,rayScale);}
  vec3 col=''')
    s=rep(s,'rayTime+flightEpoch()>-3.5/uInvC&&uCut[2*rayPair]', 'rayTime<=tc(8.)&&rayTime+flightEpoch()>-3.5/uInvC&&uCut[2*rayPair]')
    s=rep(s,'if(chart==3&&(uProperPairs[rayPair]==0||rayTime+flightEpoch()', 'if(chart==3&&rayTime<tc(8.)&&(uProperPairs[rayPair]==0||rayTime+flightEpoch()')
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
    i=text.index('<script id="passageShader"')
    j=text.index('</script>',i)
    return text[:i]+patch(text[i:j])+text[j:].replace('</body>','<script>'+read('camera.js')+'</script></body>')
if __name__=='__main__':sys.stdout.buffer.write(generate().encode('utf8'))



