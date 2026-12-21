from pathlib import Path
import re
def get(name):return Path(__file__).with_name(name+'.glsl').read_text('utf-8')

def wave(s):
    s=s.replace('uniform float uInverseRuler;', 'uniform float uInverseRuler;\n'+get('wave'))
    s=s.replace('X.x=X.x*sca.y+sca.z;rayScale*=sca.x;', 'vec2 entered=intoCommon(m,X.x);X.x=entered.x;sca.y=1./entered.y;rayScale*=entered.y;')
    s=s.replace('vec4 sca=uScaleMap[m];x*=sca.x;rayScale*=sca.y;', 'vec4 sca=fromCommon(m,rayTime);x*=sca.x;rayScale/=sca.x;').replace('pmAt(m,rayTime*sca.x+sca.w)','pmAt(m,sca.y)')
    s=s.replace('float pmHit(vec3 x,',get('sweep')+'\nfloat pmHit(vec3 x,')
    s=s.replace('if(pmHitMouth==m)pmHitMouth=-1;', '''if(pmHitMouth==m)pmHitMouth=-1;
    if(uPulse[m].x>0.){mouthDim*=1.+uPulse[m].x;return waveHit(m,vec4(t,x),vec4(kt,v),cutoff);}''')
    # Convex support of a changing homothetic surface.
    s=s.replace('float d,float slope,float limit){\n vec4 bound=', 'float d,float slope,float limit,float radial){\n vec4 bound=')
    s=s.replace('return .95*pmSeparatedSpan(d,slope,1.02*M,limit);','M+=radial*(uPulse[m].y*tauSpeed*tauSpeed+tauSecond);return .95*pmSeparatedSpan(d,slope,1.02*M,limit);')
    s=s.replace('dot(diskN(event.yzw),localK.yzw),limit);','dot(diskN(event.yzw),localK.yzw),limit,0.);')
    s=s.replace('dot(measured.n,dk.yzw),limit));','dot(measured.n,dk.yzw),limit,0.));')
    s=s.replace('struct PC{vec3 a,w,ad,wd;};','struct PC{vec3 a,w,ad,wd;float H,Hd;};')
    s=s.replace('vec4 S=uScaleMap[m]; PC C=pgLocalControls(m,t*S.x+S.w);','vec4 S=fromCommon(m,t); PC C=pgLocalControls(m,S.y);')
    s=s.replace('C.ad*=S.x*S.x; C.wd*=S.x*S.x;return C;','C.ad=C.ad*(S.x*S.x)+C.a*S.z;C.wd=C.wd*(S.x*S.x)+C.w*S.z;C.H=S.z;C.Hd=S.w;return C;')
    s=s.replace('vec3 W=cross(w,rho);','vec3 W=cross(w,rho)+mix(A.H,B.H,f)*rho;')
    s=s.replace('PC A=pgControlA(pair,z.x),B=pgControlB(pair,z.x);\n vec3 a=', '''PC A=pgControlA(pair,z.x),B=pgControlB(pair,z.x);
 float H=mix(A.H,B.H,f),Ht=mix(A.Hd,B.Hd,f),Hs=(B.H-A.H)*df;
 vec3 a=''')
    s=s.replace('rotating=(uProperMotionBits[pair]&2)!=0;', 'rotating=(uProperMotionBits[pair]&6)!=0;')
    corr='if(uRayMix!=0.)dp+=H*(vec4(dot(p,dz),0.,0.,0.)-dz.x*p);'
    s=s.replace('dp.x=h*kt*dot(K,cross(wd,rho));','dp.x=h*kt*dot(K,cross(wd,rho)+Ht*rho);')
    s=s.replace('cross(dw,rho)));}', 'cross(dw,rho)));dp.yzw+=kt*(h*H*p.yzw+vec3(0.,0.,Hs*dot(K,rho)));}')
    s=s.replace('h*sg*a.z+dot(da,rho));return;', 'h*sg*a.z+dot(da,rho));'+corr+'return;')
    s=s.replace('float N=accelerated?1.+ar*r+a.z*T:1.,kt=', '''vec2 B0=vec2(rs*r+sb*T,(-sb*r+rs*T)/b);
 beta.xy+=H*B0;
 float N=accelerated?1.+ar*r+a.z*T:1.,kt=''')
    s=s.replace(' if(accelerated)dp-=lapse*vec4(h*(dot(ad.xy', ''' vec2 Bs=vec2(C*cb*r+h*(rs*rs+sb*sb),(C*cb*T-B0.y*S)/b);
 vec2 Bt=vec2(-S*sb*r-rs*h*b*sb+cb*T+sb*s*cb,(-cb*r+h*b*sb*sb-S*sb*T+rs*s*cb)/b);
 float D0=dot(p.yz,B0);
 dp.xyz+=kt*vec3(h*Ht*D0,Hs*D0+H*dot(p.yz,Bs),H*dot(p.yz,Bt));
 '''+corr+'''
 if(accelerated)dp-=lapse*vec4(h*(dot(ad.xy''')
    # dz and p use reciprocal thickness normalizations, dot(p,dz)
    # needs the metric norm in the local orthonormal frame.
    s=s.replace('vec4(dot(p,dz),0.,0.,0.)-dz.x*p','vec4(h*(dot(p.yzw/pgUnitGeometry.yzw,p.yzw/pgUnitGeometry.yzw)-N*N*kt*kt),0.,0.,0.)-dz.x*p')
    s=s.replace('bool steadyControls=uProperConstant','bool steadyControls=(uProperMotionBits[pair]&4)==0&&uProperConstant')
    s=s.replace('vec4 r=uProperRanges[m];if(r.y<2.)continue;\n        vec4 S=', '''vec4 r=uProperRanges[m];
        if(uPulse[m].x>0.){float mx=(1.+uPulse[m].x)*uScaleMap[m].x;
          h=min(h,min(.12/uPulse[m].y,uControlSpan[m])/(mx*abs(kt)));continue;}
        if(r.y<2.)continue;
        vec4 S=''')
    # Marker positions and dimensions are authored in units of mean radius.
    s=s.replace('mouthDim=uParams*uScaleMap[m].x;vec3 offset=', 'mouthDim=uParams*uScaleMap[m].x*(1.+uPulse[m].x);vec3 offset=')
    s=s.replace('if(pmMarkerTube(row,m,X,K,best,a,b)){lo=a;hi=b;', '''if(uPulse[m].x>0.&&uProperMeta[m].x<.5){
   vec3 ext=abs(offset)*uPulse[m].x+obj(row,5).xyz*1.8*(1.+uPulse[m].x);
   if(info.y>=2.&&pmMarkerTube(row,m,X,K,best,a,b)){lo=a;hi=b;}
   for(int j=0;j<2;j++){
    bool rest=info.y<2.;if(rest&&j==1)break;
    PM end=pmAt(m,rest?0.:info.z+float(j)*(info.y-1.)*info.w);
    vec4 x=pmInverse(end,X-end.z),k=pmInverse(end,K);
    if(!boxInterval(x.yzw-offset,k.yzw,ext,a,b))continue;
    if(!rest){
     float side=j==0?-1.:1.;
     if(k.x*side>0.)a=max(a,-x.x/k.x);
     else if(k.x*side<0.)b=min(b,-x.x/k.x);
     else if(x.x*side<0.)continue;
    }
    if(a<=b){lo=min(lo,a);hi=max(hi,min(best,b));}
   }
 }else if(pmMarkerTube(row,m,X,K,best,a,b)){lo=a;hi=b;''')
    s=s.replace('vec3 p=local.yzw-offset;PD measured=', '''vec2 R=atLocal(m,local.x);
   float ratio=R.x*uScaleMap[m].y,rateS=R.y/R.x;
   vec3 p=local.yzw/ratio-offset;PD measured=''')
    s=s.replace('float d=measured.d;', 'float d=measured.d*ratio;')
    s=s.replace('cross(P.w,local.yzw));float n2','cross(P.w,local.yzw)+rateS*local.yzw);float n2')
    s=s.replace('if(outer||obj(row,6).w<2.)advance=', 'if(uPulse[m].x>0.)advance=max(2.e-6,min(limit,.7*d/max(1.e-8,length(dk.yzw)+abs(dk.x)*uPulse[m].y*uPulse[m].x*(length(offset)+length(obj(row,5).xyz)*1.8))));else if(outer||obj(row,6).w<2.)advance=')
    return s
