// PROPER_CLOCK_UPGRADE
out vec4 outColor;
uniform vec3 uEye,uRight,uUp,uForward;
uniform float uTime,uStep,uLookback;
uniform int uBudget,uDebug,uCameraChart,uCameraPair;
uniform int uRefine,uReject;
uniform vec4 uCameraZ;
uniform mat4 uCameraFrame;
uniform bool uDoppler,uColorShift,uBody,uSkin;
uniform int uBodyPair,uHistoryCount;
uniform sampler2D uHistory;
uniform vec3 uHistoryInfo; // first time, sample interval, capacity
uniform float uBodyRadius,uTidalScale;
vec4 history(int id,float t,int offset){float index=clamp((t-uHistoryInfo.x)/uHistoryInfo.y,0.,float(max(0,uHistoryCount-1)));int j=clamp(int(floor(index)),0,max(0,uHistoryCount-2));float f=index-float(j);vec2 size=vec2(16.,float(max(2,uHistoryCount)));return mix(texture(uHistory,(vec2(float(id+offset),float(j))+.5)/size),texture(uHistory,(vec2(float(id+offset),float(min(j+1,uHistoryCount-1)))+.5)/size),f);}
float capsule(vec3 p,vec3 a,vec3 b,float r){vec3 ab=b-a;float t=clamp(dot(p-a,ab)/max(dot(ab,ab),1e-12),0.,1.);return length(p-a-t*ab)-r;}
// Distance in the local tangent metric; finite body visualization is a small-body approximation.
float triangleDistance(vec3 p,vec3 a,vec3 b,vec3 c){vec3 ba=b-a,pa=p-a,cb=c-b,pb=p-b,ac=a-c,pc=p-c,n=cross(ba,ac);float outside=sign(dot(cross(ba,n),pa))+sign(dot(cross(cb,n),pb))+sign(dot(cross(ac,n),pc));if(outside<2.){vec3 d1=ba*clamp(dot(ba,pa)/max(dot(ba,ba),1e-15),0.,1.)-pa,d2=cb*clamp(dot(cb,pb)/max(dot(cb,cb),1e-15),0.,1.)-pb,d3=ac*clamp(dot(ac,pc)/max(dot(ac,ac),1e-15),0.,1.)-pc;return sqrt(min(dot(d1,d1),min(dot(d2,d2),dot(d3,d3))));}return abs(dot(n,pa))/sqrt(max(dot(n,n),1e-15));}
float bodyDistance(vec4 z,mat3 Q,out vec3 color,out vec3 velocity){color=vec3(1.);velocity=vec3(0.);if(!uBody||uHistoryCount<2||z.x<uHistoryInfo.x||z.x>uHistoryInfo.x+float(uHistoryCount-1)*uHistoryInfo.y+.001)return 1e5;
 vec3 p[8];float best=1e5,tid=0.,lighting=1.;int nearId=0;for(int i=0;i<uCounts.x;i++){vec4 h=history(i,z.x,0);p[i]=Q*(h.xyz-z.yzw);float d=length(p[i])-uBodyRadius;if(d<best){best=d;nearId=i;tid=h.w;}}
 // All 28 elastic links are simulated; the twelve cube edges are drawn.
 for(int i=0;i<uCounts.x;i++)for(int bit=0;bit<uCounts.y;bit++){int j=i^(1<<bit);if(j>i){float d=capsule(vec3(0),p[i],p[j],uBodyRadius*.28);if(d<best){best=d;nearId=i;tid=history(i,z.x,0).w;}}}
 if(uSkin){for(int axis=0;axis<uCounts.y;axis++)for(int side=0;side<uCounts.z;side++){int b=side<<axis,ax=(axis+1)%3,ay=(axis+2)%3,i0=b,i1=b|(1<<ax),i2=b|(1<<ax)|(1<<ay),i3=b|(1<<ay);float d=min(triangleDistance(vec3(0),p[i0],p[i1],p[i2]),triangleDistance(vec3(0),p[i0],p[i2],p[i3]))-.008;if(d<best){best=d;nearId=i0;tid=history(i0,z.x,0).w;lighting=.4+.6*abs(dot(normalize(cross(p[i1]-p[i0],p[i2]-p[i0])),normalize(vec3(.3,.8,.5))));}}}
 float f=1.-exp(-tid*uTidalScale);color=mix(vec3(.27,.8,1.),vec3(1.,.15,.06),f)*lighting;velocity=history(nearId,z.x,8).xyz;return best;
}
mat3 tangentMap(Geo G){float lu=length(G.E[1].xyz),lv=length(G.E[2].xyz);vec3 U=G.E[1].xyz/lu,V=G.E[2].xyz/lv,N=cross(U,V);float su=dot(G.E[3].xyz,U),sv=dot(G.E[3].xyz,V),sn=dot(G.E[3].xyz,N),w=G.E[3].w;return mat3(lu,0.,0.,0.,lv,0.,su,sv,sqrt(sn*sn+w*w));}
void enterMouth(int i,inout vec4 z,inout vec4 k,out int chart){if(i==7){vec4 e=properLocal(z);k=properLocalK(e,k);z.x=e.x;vec3 r=e.yzw;float rho=length(r.xy);if(rho<=R()){chart=r.z>=0.?1:2;z.yzw=vec3(r.xy,LL());}else{chart=3;z.yzw=vec3(atan(r.z,rho-R()),atan(r.y,r.x),LL());}Base b=bas(z,chart,false);k.yzw=inverse(mat3(b.du,b.dv,b.ds))*k.yzw;return;}vec3 r=localPoint(i,z.yzw,z.x),v=ry(k.yzw-mouthVel(i,z.x)*k.x,-angle(i,z.x))-rate(i,z.x)*jj(r)*k.x;float kap=i%2==0?-1.:1.,rho=length(r.xy);if(rho<=R()){chart=r.z>=0.?1:2;z.yzw=vec3(r.xy,kap*LL());}else{chart=3;z.yzw=vec3(atan(r.z,rho-R()),atan(r.y,r.x),kap*LL());}Base b=bas(z,chart,false);k.yzw=inverse(mat3(b.du,b.dv,b.ds))*v;}
void leaveMouth(int pair,int chart,inout vec4 z,inout vec4 k){int side=z.w>0.?1:0,i=pair*2+side;z.w=(side==1?1.:-1.)*LL();Base b=bas(z,chart,false);if(i==7){vec4 e=vec4(z.x,b.y),K=vec4(k.x,b.du*k.y+b.dv*k.z+b.ds*k.w);k=properWorldK(e,K);z=properWorld(e);z+=.0002/max(length(k.yzw),1e-6)*k;return;}vec3 v=b.du*k.y+b.dv*k.z+b.ds*k.w+rate(i,z.x)*jj(b.y)*k.x;z.yzw=center(i,z.x)+ry(b.y,angle(i,z.x));k.yzw=ry(v,angle(i,z.x))+mouthVel(i,z.x)*k.x;float ep=.0002/ max(length(k.yzw),1e-6);z+=ep*k;}
float seamFraction(vec4 z,vec4 Z,int chart){float f=1.;if(Z.w>LL())f=min(f,(LL()-z.w)/(Z.w-z.w));if(Z.w< -LL())f=min(f,(-LL()-z.w)/(Z.w-z.w));if(chart==3){if(Z.y>PI*.5)f=min(f,(PI*.5-z.y)/(Z.y-z.y));if(Z.y< -PI*.5)f=min(f,(-PI*.5-z.y)/(Z.y-z.y));}else if(length(Z.yz)>R()){vec2 d=Z.yz-z.yz;float A=dot(d,d),B=dot(z.yz,d),C=dot(z.yz,z.yz)-R()*R();f=min(f,(-B+sqrt(max(0.,B*B-A*C)))/max(A,1e-20));}return clamp(f,0.,1.);}
vec3 radiate(vec3 c,float energy){float D=1./max(energy,.03);if(uColorShift){float lum=dot(c,vec3(.2126,.7152,.0722));vec3 shift=vec3(pow(D,-1.2),1.,pow(D,1.2));c*=shift;c*=lum/max(dot(c,vec3(.2126,.7152,.0722)),1e-6);}if(uDoppler)c*=clamp(pow(D,3.),.05,12.);return c*1.5/(1.+c*.35);}
void main(){vec2 uv=(gl_FragCoord.xy*2.-uResolution)/uResolution.y;vec3 dir=normalize(uForward+uFov*(uv.x*uRight+uv.y*uUp));vec4 z=vec4(uTime,uEye),k=vec4(-1.,dir);int chart=uCameraChart,pair=uCameraPair;float travel=0.,error=0.,cachedScene=-1.;int events=0,steps=0;vec3 col=vec3(0.),cachedColor;bool done=false;int status=0,lastMouth=-1;
 if(chart>0){vec3 d=normalize(vec3(uv*uFov,1.));z=uCameraZ;k=-uCameraFrame[0]+d.x*uCameraFrame[1]+d.y*uCameraFrame[2]+d.z*uCameraFrame[3];}
 for(int it=0;it<uBudget;it++){steps=it+1;if(chart>0&&uTime-z.x>uLookback){status=2;break;}if(any(isnan(z))||any(isinf(z))||any(isnan(k))||any(isinf(k))||k.x>=0.){status=3;break;}
 if(chart==0){float energy=max(abs(k.x),1e-6),dl=1e5;vec3 v=k.yzw/energy;float speed=length(v);if(abs(speed-1.)>.025){status=4;break;}v/=max(speed,1e-9);k.yzw=v*energy;
 if(cachedScene<0.)cachedScene=scene(z.yzw,v,z.x,cachedColor);vec3 sceneColor=cachedColor;float sceneHit=cachedScene;
 float nearest=1e5,frameDist=1e5;int hit=-1,frameId=0;bool possible=false;
 for(int i=0;i<uCounts.x;i++){vec3 bound=z.yzw-center(i,0.);float rad=R()+aa()+.2+(i==7?uMotion.y:0.),b=dot(bound,v),cc=dot(bound,bound)-rad*rad;if(cc>0.&&(b>0.||b*b<cc))continue;possible=true;vec3 r=localPoint(i,z.yzw,z.x);float sd=length(vec2(max(length(r.xy)-R(),0.),r.z))-aa();float vmax=i%2==0?0.:(i<6?uMotion.x*(R()+aa()+.15):uMotion.y*uMotion.z);float boundSpeed=i==7?(1.+vmax)*inversesqrt(1.-vmax*vmax):1.+vmax;float safe=max(0.,sd)/boundSpeed;if(safe<nearest){nearest=safe;hit=i;}float fr=length(vec2(length(r.xy)-(R()+aa()+.12),r.z))-.045;fr=max(0.,fr)/boundSpeed;if(fr<frameDist){frameDist=fr;frameId=i;}}
 if(!possible&&!uBody){col=radiate(sceneHit<1e4?sceneColor:sky(v),energy);done=true;break;}
 if(frameDist<.002){col=radiate(tint(frameId/2)*(frameId%2==1?1.6:.8),energy);done=true;break;}
 if(nearest<.00008&&hit>=0){vec3 r=localPoint(hit,z.yzw,z.x),lv=ry(v+mouthVel(hit,z.x),-angle(hit,z.x))+rate(hit,z.x)*jj(r);float rho=length(r.xy);vec3 n=normalize(vec3(r.xy*(rho>R()?(rho-R())/max(rho,1e-9):0.),r.z));if(hit==7)lv=properLocalK(properLocal(z),k).yzw;if(dot(n,lv)<-.00001){pair=hit/2;enterMouth(hit,z,k,chart);events++;lastMouth=hit;continue;}nearest=.002;}
 float bd=1e5;vec3 bc,bv;vec4 bz;
 if(uBody){for(int side=0;side<uCounts.z;side++){int i=2*uBodyPair+side;vec3 r=localPoint(i,z.yzw,z.x);float kap=side==1?1.:-1.;vec4 q=vec4(i==7?properLocal(z).x:z.x,r.xy,kap*LL()+kap*(r.z-aa()));if(r.z>=aa()-.002&&length(r.xy)<R()+1.5){vec3 C,V;float d=bodyDistance(q,mat3(1.),C,V);if(d<bd){bd=d;bc=C;bv=V;bz=q;}}}
 if(bd<.006){Geo G=geo(uBodyPair,bz,1,true);vec4 U=vec4(1.,bv),kk=k;int side=bz.w>0.?1:0,i=2*uBodyPair+side;vec3 r=localPoint(i,z.yzw,z.x),lv=ry(k.yzw-mouthVel(i,z.x)*k.x,-angle(i,z.x))-rate(i,z.x)*jj(r)*k.x;if(i==7){vec4 e=properLocal(z);kk=properLocalK(e,k);lv=kk.yzw;}kk.yzw=vec3(lv.xy,(side==1?1.:-1.)*lv.z);float en=metricDot(G,kk,U)/sqrt(max(-metricDot(G,U,U),1e-6));col=radiate(bc,en);done=true;break;}}
 dl=min(min(nearest,frameDist),sceneHit);dl=min(dl,bd*.25);dl=clamp(dl,.00005,12.);
 if(sceneHit<=dl+.00001){col=radiate(sceneColor,energy);done=true;break;}
 z+=k*(dl/energy);travel+=dl;cachedScene-=dl;if(length(z.yzw)>100.&&dl>4.){col=radiate(sky(v),energy);done=true;break;}
 }else{cachedScene=-1.;Geo G=geo(pair,z,chart,false);float en=abs(k.x);vec4 tangent=G.E*k;float nm=abs(dot(tangent,tangent)-G.L*G.L*k.x*k.x)/max(en*en,1e-8);error=max(error,nm);if(nm>.04){status=5;break;}
 float bd=1e5;vec3 bc,bv;if(uBody&&pair==uBodyPair&&chart==1){bd=bodyDistance(z,tangentMap(G),bc,bv);if(bd<.006){vec4 U=vec4(1.,bv);float e=metricDot(G,k,U)/sqrt(max(-metricDot(G,U,U),1e-6));col=radiate(bc,e);done=true;break;}}
 float quality=sqrt(uStep/.06),stiffness=pair==0?1.+abs(G.m.x)*abs(G.f.y):pair==1?1.+PI*abs(G.f.y):1.;float dl=min(uStep/max(en,1e-7),.06*quality/max(abs(k.w)*stiffness,1e-7));dl=min(dl,.055*quality*hh()/max(abs(k.w),1e-7));if(chart==3)dl=min(dl,.08*quality/max(max(abs(k.y),abs(k.z)),1e-7));dl=min(dl,max(.001,bd*.2)/max(en,1e-7));
 vec4 Z=z,K=k;float lo=0.,hi=dl;int rejected=0,bisected=0;bool refining=false,finalTrial=false;
 // One RK call site serves error rejection and seam bisection. Besides reducing
 // instructions, it avoids pathological inlining in Windows shader compilers.
 for(int attempt=0;attempt<uReject+uRefine+3;attempt++){
  rk4(pair,z,k,chart,dl,Z,K);if(finalTrial)break;
  float fraction=seamFraction(z,Z,chart);
  if(!refining){Geo trial=geo(pair,Z,chart,false);vec4 tangentEnd=trial.E*K;float drift=abs(dot(tangentEnd,tangentEnd)-trial.L*trial.L*K.x*K.x)/max(K.x*K.x,1e-9);if(drift>=nm+.00008*pow(uStep/.06,2.)&&rejected<uReject){dl*=.5;rejected++;continue;}if(fraction>=.999999)break;refining=true;hi=dl;lo=0.;dl*=.5;}
  else{if(fraction<.999999)hi=dl;else lo=dl;bisected++;if(bisected>=uRefine){dl=hi;finalTrial=true;}else dl=(lo+hi)*.5;}
 }
 Geo accepted=geo(pair,Z,chart,false);vec4 ak=accepted.E*K;float preProjection=abs(dot(ak,ak)-accepted.L*accepted.L*K.x*K.x)/max(K.x*K.x,1e-9);error=max(error,preProjection);if(preProjection>.02){status=5;break;}z=Z;k=nullProject(accepted,K);travel+=dl*en;
 if(abs(z.w)>=LL()-.000001&&z.w*k.w>0.){leaveMouth(pair,chart,z,k);chart=0;events++;continue;}
 if(chart==3&&abs(z.y)>=PI*.5-.000001&&z.y*k.y>0.){float sig=sign(z.y),cp=cos(z.z),sp=sin(z.z),b=aa()-hh()*cos(z.w/hh());vec2 radial=-sig*b*k.y*vec2(cp,sp),azimuth=R()*k.z*vec2(-sp,cp);z.yz=R()*vec2(cp,sp)*(1.-.000001);k.yz=radial+azimuth;chart=sig>0.?1:2;events++;}
 else if(chart!=3&&length(z.yz)>=R()-.000001&&dot(z.yz,k.yz)>0.){float sig=chart==1?1.:-1.,ph=atan(z.z,z.y),b=aa()-hh()*cos(z.w/hh()),rad=dot(z.yz,k.yz)/max(length(z.yz),1e-9),az=(-sin(ph)*k.y+cos(ph)*k.z)/R();z.yz=vec2(sig*(PI*.5-.000001),ph);k.yz=vec2(-sig*rad/b,az);chart=3;events++;}
 }
 }
 if(!done){if(status>=3)col=vec3(1.,.03,.55);else if(status==2)col=mix(vec3(.13,.17,.22),vec3(.3,.35,.4),step(.5,fract((gl_FragCoord.x+gl_FragCoord.y)/12.)));else col=mix(vec3(.14,.07,.23),vec3(.47,.19,.58),step(.5,fract((gl_FragCoord.x-gl_FragCoord.y)/14.)));}
 if(uDebug==1)col=vec3(float(steps)/float(uBudget),float(events)/10.,min(error*1000.,1.));if(uDebug==2)col=vec3(clamp(error*10000.,0.,1.),.15,done?.3:0.);if(uDebug==3)col=vec3(float(done?0:status==0?1:status)/255.,float(min(steps,255))/255.,float(min(events,255))/255.);
 vec3 displayRGB=uDebug==3?col:pow(max(col,vec3(0.)),vec3(1./2.2));
 outColor=vec4(uDebug==0&&done?displayCurve(min(displayRGB,1.)):displayRGB,1.);
}
