precision highp sampler2DArray;
uniform sampler2DArray uTransferX,uTransferK,uTransferMeta;
uniform int uTransferHops;int transferLayer=0;
uniform vec2 uTransferSize;
uniform float uTransferTolerance;
uniform int uTransferDebug;
bool samePath(vec4 a,vec4 b){return floor(a.x)==floor(b.x)&&a.y==b.y&&a.w==b.w;}
vec4 transferFetch(sampler2DArray t,ivec2 p){return texelFetch(t,ivec3(clamp(p,ivec2(0),ivec2(uTransferSize)-1),transferLayer),0);}
vec4 transferMix(sampler2DArray t,ivec2 p,vec2 f){return mix(mix(transferFetch(t,p),transferFetch(t,p+ivec2(1,0)),f.x),mix(transferFetch(t,p+ivec2(0,1)),transferFetch(t,p+ivec2(1)),f.x),f.y);}
void main(){
 /* CAMERA_RAY */
 vec2 uv=(gl_FragCoord.xy-uViewOrigin)/uResolution,grid=uv*uTransferSize-.5,f=fract(grid);ivec2 cell=ivec2(floor(grid));
 vec4 X=vec4(uCamTime,uCamQ),K=past;float pathLength=0.,rayScale=length(K.yzw);K/=rayScale;float hit=FAR;bool transferred=false,done=false;
 vec4 transferredX=vec4(0.),transferredK=vec4(0.);vec4 curvatureX=vec4(0.),curvatureK=vec4(0.);
 uint traversedCode=0u;
 for(int phase=0;phase<=uTransferHops;phase++){
  rayPair=0;hit=scene4(0,X.yzw,K.yzw,X.x,K.x);mouthUnresolvedDistance=FAR;float mouth=FAR;int index=0;
  for(int m=0;m<uMouthCount;m++){float next=pmHit(X.yzw,K.yzw,X.x,K.x,m,min(hit,mouth));if(next<mouth){mouth=next;index=m;}}
  if(mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=min(hit,mouth))discard;
  if(mouth>=hit||mouth>FAR*.5){done=true;break;}
  if(phase==uTransferHops)discard;
  int pair=index/2;
  // A flat face in an inertial pair is exactly straight in its local frame.
  // Resolve that transfer at the actual pixel, including mouths moving at
  // different velocities. The swept object bounds must certify it is empty;
  // occupied faces and rim crossings retain the grid/full-trace paths below.
  if(!transferred&&uBudget>=2*uTransferHops+1&&uProperPairs[pair]==0){
   int chart=0;vec3 q=X.yzw+mouth*K.yzw,v=K.yzw;float time=X.x+mouth*K.x,kt=K.x,scale=rayScale,L=HALFPI*uParams.z;
   externalToThroat4(chart,q,v,time,kt,scale,index);
   if(chart==1||chart==2){
    float end=abs(v.z)>1.e-12?max(((v.z>0.?L:-L)-q.z)/v.z,0.):FAR;
    float a=dot(v.xy,v.xy),b=dot(q.xy,v.xy),c=min(dot(q.xy,q.xy)-uParams.x*uParams.x,0.);
    float rim=a>1.e-20?max((-b+sqrt(max(b*b-a*c,0.)))/a,0.):FAR;
    if(end<FAR*.5&&end<=rim&&emptyFaceSegment(chart,q,q+v*end)){
     q+=v*end;time+=kt*end;int target=2*pair+(v.z>0.?1:0);throatToExternal4(chart,q,v,time,kt,scale,target%2);
     X=vec4(time,q);K=vec4(kt,v);rayScale=scale;pathLength+=mouth+end;
     traversedCode=(traversedCode<<8)|(uint(index)<<4)|uint(target);continue;
    }
   }
  }
  if(any(lessThan(cell,ivec2(1)))||any(greaterThanEqual(cell+ivec2(2),ivec2(uTransferSize))))discard;transferLayer=phase;
 vec4 meta=transferFetch(uTransferMeta,cell),m10=transferFetch(uTransferMeta,cell+ivec2(1,0)),m01=transferFetch(uTransferMeta,cell+ivec2(0,1)),m11=transferFetch(uTransferMeta,cell+ivec2(1));
 bool canTransfer=floor(meta.x)==float(2*phase+3)&&samePath(meta,m10)&&samePath(meta,m01)&&samePath(meta,m11);
  if(!canTransfer)discard;
  uint code=uint(meta.y+.5)|(uint(meta.w+.5)<<16);if(int((code>>4)&15u)!=index||(code>>8)!=traversedCode)discard;traversedCode=code;
  if(uObjectHeads[1+2*pair]<uObjectCount||uObjectHeads[2+2*pair]<uObjectCount)discard;
  transferredX=transferMix(uTransferX,cell,f);transferredK=transferMix(uTransferK,cell,f);
  // Local second differences estimate interpolation error. Across a change
  // of path, use the complete per-pixel tracer instead of blending branches.
  vec4 x00=transferFetch(uTransferX,cell),k00=transferFetch(uTransferK,cell),x10=transferFetch(uTransferX,cell+ivec2(1,0)),k10=transferFetch(uTransferK,cell+ivec2(1,0)),x01=transferFetch(uTransferX,cell+ivec2(0,1)),k01=transferFetch(uTransferK,cell+ivec2(0,1));
  ivec2 left=cell-ivec2(1,0),below=cell-ivec2(0,1);
  bool leftOK=samePath(meta,transferFetch(uTransferMeta,left)),belowOK=samePath(meta,transferFetch(uTransferMeta,below));
  if(!leftOK)left=cell+ivec2(2,0);if(!belowOK)below=cell+ivec2(0,2);
  if(!samePath(meta,transferFetch(uTransferMeta,left))||!samePath(meta,transferFetch(uTransferMeta,below)))discard;
  curvatureX=abs(transferFetch(uTransferX,left)+(leftOK?x10-2.*x00:x00-2.*x10))+abs(transferFetch(uTransferX,below)+(belowOK?x01-2.*x00:x00-2.*x01));
  curvatureK=abs(transferFetch(uTransferK,left)+(leftOK?k10-2.*k00:k00-2.*k10))+abs(transferFetch(uTransferK,below)+(belowOK?k01-2.*k00:k00-2.*k01));
  float causal=2.*uRayMix-uRayMix*uRayMix,speed=length(transferredK.yzw);if(!(speed>1.e-8))discard;
  transferredK.yzw*=sqrt(max(0.,transferredK.x*transferredK.x+causal))/speed;
  int target=int(code&15u);PM frame;vec4 local=pmLocate(target,transferredX,frame);float rho=length(local.yz),dr=max(0.,rho-uParams.x),d=length(vec2(dr,local.w));
  if(d>0.){float factor=uParams.y/d;local.yz*=rho>0.?(min(rho,uParams.x)+dr*factor)/rho:1.;local.w*=factor;}else local.w=0.;
  X=frame.z+frame.F*vec4(0.,local.yzw);K=transferredK;rayScale=length(K.yzw);K/=rayScale;pathLength=transferMix(uTransferMeta,cell,f).z;transferred=true;
 }
 if(!done)discard;
 if(transferred){float distance=hit<FAR*.5?max(hit,.01):1000.;vec3 endpoint=X.yzw+distance*K.yzw;float footprint=max(length(dFdx(endpoint)),length(dFdy(endpoint))),error=(length(curvatureX)+distance*length(curvatureK)/rayScale)*.125;if(error>uTransferTolerance*max(footprint,1.e-6))discard;}
 vec3 col;float sourceEnergy;if(nearestRow>=0)shadeObjectHit(K,rayScale,pathLength,hit,col,sourceEnergy);else{col=sky(K.yzw);sourceEnergy=max(1.e-8,-K.x*rayScale);}
 float endpoint=frequencyLimitColor(sourceEnergy);if(uTransferDebug==0&&endpoint>=0.){outColor=vec4(vec3(endpoint),1.);return;}
 if(uRadiometry>0.){vec3 original=col;float D=1./max(sourceEnergy,1.e-8);if(uColorShift)col=shiftRGB(col,D);if(uDoppler)col*=clamp(D*D*D,uBrightnessRange.x,uBrightnessRange.y);col=mix(original,col,uRadiometry);}
 col=vec3(1.)-exp(-max(col,vec3(0.))*uExposure);
 vec3 displayRGB=pow(clamp(col,0.,1.),vec3(1./2.2));
 outColor=uTransferDebug!=0?vec4(0.,1.,0.,1.):vec4(displayCurve(displayRGB),1.);
}
