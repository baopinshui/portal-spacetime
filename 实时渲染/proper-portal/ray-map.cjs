// Separate ordinary shading from the floating-point transfer pass. In particular,
// the transfer kernel never compiles the material/clock/radiometry functions.
const fs=require('fs'),path=require('path'),prune=require('./prune-shader.cjs');
module.exports=function(parts){
 const header=`uniform int uProperMapHop;uniform float uProperScreenAspect;
precision highp sampler2DArray;
uniform sampler2DArray uTransferX,uTransferK,uTransferMeta;
uint properPathCode=0u;int properPathDepth=0;
void properRecord(int m){properPathCode=(properPathCode<<4)|uint(m);properPathDepth++;}
`;
 const debug=source=>source.replace('    q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;', '    if(uDebug==8){PM F;vec4 E=pmLocate(hitMouth,vec4(rayTime+rayDT*tp,q+v*tp),F);outColor=vec4(tp,E.x,length(E.yz),E.w);return;}if(uDebug==9){outColor=vec4(float(uProperSteady[hitMouth]),uParams.y,uProperRanges[hitMouth].y,float(hitMouth));return;}q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;');
 const map=source=>{
  source=source.replace('out vec4 outColor;', 'layout(location=0) out vec4 outColor;\nlayout(location=1) out vec4 properOutK;\nlayout(location=2) out vec4 properOutMeta;\n'+header);
  source=source.replace('(2.*(gl_FragCoord.xy-uViewOrigin)-uResolution)/uResolution.x','(2.*(gl_FragCoord.xy-uViewOrigin)-uResolution)/uResolution*vec2(1.,uProperScreenAspect)');
  source=source.replace('  rayPair=m/2;','  properRecord(m);rayPair=m/2;');
  source=source.replace('m+=2*rayPair;float kap=', 'm+=2*rayPair;properRecord(m);float kap=');
  source=source.replace(' PM frame;vec4 worldEvent=', ' properRecord(m);PM frame;vec4 worldEvent=');
  source=source.replace('int target=2*pair+targetSide;PM outFrame=', 'int target=2*pair+targetSide;properRecord(target);PM outFrame=');
  source=source.replace('    totalSteps=iter+1;', '    if(properPathDepth>=2*uProperMapHop&&chart==0){done=true;shadeLength=lengthRay;nearestRow=-1;break;}totalSteps=iter+1;');
  const end=source.indexOf('  if(done&&nearestRow>=0)shadeObjectHit');if(end<0)throw Error('Transfer output anchor');
  source=source.slice(0,end)+`  outColor=vec4(rayTime,q);properOutK=vec4(rayDT,v)*rayScale;
  properOutMeta=vec4(done&&!failed&&!singular&&!unresolvedMouth&&chart==0&&properPathDepth==2*uProperMapHop?float(properPathDepth+1)+float(totalSteps)/8192.:-1.,float(properPathCode&65535u),shadeLength,float(properPathCode>>16));
}\n`;
  source=source.replaceAll('if(nearestRow<0){col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}','');
  // A transfer is a property of the geometry. External occlusion is resolved
  // at the actual pixel; interior objects already reject this transfer there.
  // Do not run the scene/label/material query inside the coarse geodesic loop.
  source=source.replace('float ts=chart>=3?FAR:scene4(chart,q,shadeK.yzw,rayTime,shadeK.x);','float ts=FAR;nearestRow=-1;');
  source=source.replace('  for(int iter=0;',`  int previousSteps=0;
  if(uProperMapHop>1){
    ivec3 cell=ivec3(ivec2(gl_FragCoord.xy),uProperMapHop-2);
    vec4 meta=texelFetch(uTransferMeta,cell,0);
    if(floor(meta.x)!=float(2*uProperMapHop-1)){outColor=vec4(0.);properOutK=vec4(0.);properOutMeta=vec4(-1.);return;}
    vec4 X=texelFetch(uTransferX,cell,0),K=texelFetch(uTransferK,cell,0);
    q=X.yzw;rayTime=X.x;rayScale=length(K.yzw);v=K.yzw/rayScale;rayDT=K.x/rayScale;chart=0;
    lengthRay=meta.z;properPathCode=uint(meta.y+.5)|(uint(meta.w+.5)<<16);properPathDepth=2*uProperMapHop-2;
    previousSteps=int(fract(meta.x)*8192.+.5);
  }
  for(int iter=previousSteps;`);
  return prune(source);
 };
 const prefix=parts.finite.slice(0,parts.finite.indexOf('void main(){'));
 const camera=parts.finite.slice(parts.finite.indexOf('void main(){')+'void main(){'.length,parts.finite.indexOf('  vec3 v=unit(past.yzw)'));
 const resolver=prune(prefix+fs.readFileSync(path.join(__dirname,'ray-resolve.glsl'),'utf8').replace('/* CAMERA_RAY */',camera));
 const thin=parts.thin.replace('#version 300 es','#version 300 es\n#define THIN_PROGRAM');
 const mapFinite=map(parts.finite);
 // The ray kernel has no derivatives or fragment-only operations. Run one
 // vertex per grid sample and capture its three vec4 results directly. This
 // avoids ANGLE's late native compilation for a three-RGBA32F MRT layout.
 const mapVertex=mapFinite
  .replace(/layout\(location=\d\) out/g,'out')
  .replaceAll('gl_FragCoord','properSampleCoord')
  .replace('void main(){',`vec4 properSampleCoord;
void main(){
 gl_Position=vec4(0.,0.,0.,1.);gl_PointSize=1.;
 int width=int(uResolution.x);
 properSampleCoord=vec4(vec2(gl_VertexID%width,gl_VertexID/width)+.5,0.,1.);
 outColor=vec4(0.);properOutK=vec4(0.);properOutMeta=vec4(-1.);
`);
 if(/\b(?:gl_FragCoord|discard|dFdx|dFdy|fwidth)\b/.test(mapVertex))throw Error('Fragment-only operation in transfer vertex kernel');
 return {finite:debug(parts.finite),thin:debug(thin),mapFinite,mapVertex,mapThin:map(thin),resolver};
};
