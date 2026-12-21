uniform sampler2D uTransferX,uTransferK,uTransferMeta;
uniform vec2 uTransferSize;
uniform float uTransferTolerance;
uniform int uTransferDebug;
bool samePath(vec4 a,vec4 b){return a.x==b.x&&a.y==b.y&&a.w==b.w;}
vec4 transferFetch(sampler2D t,ivec2 p){return texelFetch(t,clamp(p,ivec2(0),ivec2(uTransferSize)-1),0);}
vec4 transferMix(sampler2D t,ivec2 p,vec2 f){return mix(mix(transferFetch(t,p),transferFetch(t,p+ivec2(1,0)),f.x),mix(transferFetch(t,p+ivec2(0,1)),transferFetch(t,p+ivec2(1)),f.x),f.y);}
void main(){
 /* CAMERA_RAY */
 vec2 uv=(gl_FragCoord.xy-uViewOrigin)/uResolution,grid=uv*uTransferSize-.5,f=fract(grid);ivec2 cell=ivec2(floor(grid));
 vec4 meta=transferFetch(uTransferMeta,cell),m10=transferFetch(uTransferMeta,cell+ivec2(1,0)),m01=transferFetch(uTransferMeta,cell+ivec2(0,1)),m11=transferFetch(uTransferMeta,cell+ivec2(1));
 bool canTransfer=meta.x==3.&&samePath(meta,m10)&&samePath(meta,m01)&&samePath(meta,m11);
 vec4 X=vec4(uCamTime,uCamQ),K=past;float pathLength=0.,rayScale=length(K.yzw);K/=rayScale;float hit=FAR;bool transferred=false,done=false;
 vec4 transferredX=vec4(0.),transferredK=vec4(0.);vec4 curvatureX=vec4(0.),curvatureK=vec4(0.);
 for(int phase=0;phase<uProperPasses;phase++){
  rayPair=0;hit=scene4(0,X.yzw,K.yzw,X.x,K.x);mouthUnresolvedDistance=FAR;float mouth=FAR;int index=0;
  for(int m=0;m<uMouthCount;m++){float next=pmHit(X.yzw,K.yzw,X.x,K.x,m,min(hit,mouth));if(next<mouth){mouth=next;index=m;}}
  if(mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=min(hit,mouth))discard;
  if(mouth>=hit||mouth>FAR*.5){done=true;break;}
  if(phase==1||!canTransfer)discard;
  uint code=uint(meta.y+.5)|(uint(meta.w+.5)<<16);if(int(code>>4)!=index)discard;
  int pair=index/2;if(uObjectHeads[1+2*pair]<uObjectCount||uObjectHeads[2+2*pair]<uObjectCount)discard;
  transferredX=transferMix(uTransferX,cell,f);transferredK=transferMix(uTransferK,cell,f);
  // Local second differences estimate interpolation error. Across a change
  // of path, use the complete per-pixel tracer instead of blending branches.
  vec4 x00=transferFetch(uTransferX,cell),k00=transferFetch(uTransferK,cell),x10=transferFetch(uTransferX,cell+ivec2(1,0)),k10=transferFetch(uTransferK,cell+ivec2(1,0)),x01=transferFetch(uTransferX,cell+ivec2(0,1)),k01=transferFetch(uTransferK,cell+ivec2(0,1));
  ivec2 left=cell-ivec2(1,0),below=cell-ivec2(0,1);
  if(!samePath(meta,transferFetch(uTransferMeta,left))||!samePath(meta,transferFetch(uTransferMeta,below)))discard;
  curvatureX=abs(transferFetch(uTransferX,left)+x10-2.*x00)+abs(transferFetch(uTransferX,below)+x01-2.*x00);
  curvatureK=abs(transferFetch(uTransferK,left)+k10-2.*k00)+abs(transferFetch(uTransferK,below)+k01-2.*k00);
  float causal=2.*uRayMix-uRayMix*uRayMix,speed=length(transferredK.yzw);if(!(speed>1.e-8))discard;
  transferredK.yzw*=sqrt(max(0.,transferredK.x*transferredK.x+causal))/speed;
  int target=int(code&15u);PM frame;vec4 local=pmLocate(target,transferredX,frame);float rho=length(local.yz),dr=max(0.,rho-uParams.x),d=length(vec2(dr,local.w));
  if(d>0.){float factor=uParams.y/d;local.yz*=rho>0.?(min(rho,uParams.x)+dr*factor)/rho:1.;local.w*=factor;}else local.w=0.;
  X=frame.z+frame.F*vec4(0.,local.yzw);K=transferredK;rayScale=length(K.yzw);K/=rayScale;pathLength=transferMix(uTransferMeta,cell,f).z;transferred=true;
 }
 if(!done)discard;
 if(transferred){float distance=hit<FAR*.5?max(hit,.01):1000.;vec3 endpoint=X.yzw+distance*K.yzw;float footprint=max(length(dFdx(endpoint)),length(dFdy(endpoint))),error=(length(curvatureX)+distance*length(curvatureK)/rayScale)*.125;if(error>uTransferTolerance*max(footprint,1.e-6))discard;}
 vec3 col;float sourceEnergy;if(nearestRow>=0)shadeObjectHit(K,rayScale,pathLength,hit,col,sourceEnergy);else{col=sky(K.yzw);sourceEnergy=max(1.e-8,-K.x*rayScale);}
 if(uRadiometry>0.){vec3 original=col;float D=1./max(sourceEnergy,1.e-8);if(uColorShift)col=shiftRGB(col,D);if(uDoppler)col*=clamp(D*D*D,uBrightnessRange.x,uBrightnessRange.y);col=mix(original,col,uRadiometry);}
 col=vec3(1.)-exp(-max(col,vec3(0.))*uExposure);outColor=uTransferDebug!=0?vec4(0.,1.,0.,1.):vec4(pow(clamp(col,0.,1.),vec3(1./2.2)),1.);
}
