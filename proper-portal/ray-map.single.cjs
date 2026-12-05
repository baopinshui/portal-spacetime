// Keep the integrator single-sourced. Its extra MRT outputs store the outgoing
// event and four-tangent, never a low-resolution shaded image.
const fs=require('fs'),path=require('path'),prune=require('./prune-shader.cjs');
module.exports=function(parts){
 const header=`uniform int uProperMapPass;
uniform float uProperScreenAspect;
uint properPathCode=0u;int properPathDepth=0;
void properRecord(int m){properPathCode=(properPathCode<<4)|uint(m);properPathDepth++;}
`;
 const capture=`  if(uProperMapPass!=0){
    outColor=vec4(rayTime,q);properOutK=vec4(rayDT,v)*rayScale;
    properOutMeta=vec4(done&&!failed&&!singular&&!unresolvedMouth&&chart==0&&properPathDepth<=8?float(properPathDepth+1):-1.,float(properPathCode&65535u),shadeLength,float(properPathCode>>16));return;
  }
`;
 const add=source=>{
  source=source.replace('out vec4 outColor;', 'layout(location=0) out vec4 outColor;\nlayout(location=1) out vec4 properOutK;\nlayout(location=2) out vec4 properOutMeta;\n'+header);
  source=source.replace('(2.*(gl_FragCoord.xy-uViewOrigin)-uResolution)/uResolution.x','(2.*(gl_FragCoord.xy-uViewOrigin)-uResolution)/uResolution*vec2(1.,uProperScreenAspect)');
  source=source.replace('  rayPair=m/2;','  properRecord(m);rayPair=m/2;');
  source=source.replace('m+=2*rayPair;float kap=', 'm+=2*rayPair;properRecord(m);float kap=');
  source=source.replace(' PM frame;vec4 worldEvent=', ' properRecord(m);PM frame;vec4 worldEvent=');
  source=source.replace('int target=2*pair+targetSide;PM outFrame=', 'int target=2*pair+targetSide;properRecord(target);PM outFrame=');
  source=source.replace('    q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;', '    if(uDebug==8){PM F;vec4 E=pmLocate(hitMouth,vec4(rayTime+rayDT*tp,q+v*tp),F);outColor=vec4(tp,E.x,length(E.yz),E.w);return;}if(uDebug==9){outColor=vec4(float(uProperSteady[hitMouth]),uParams.y,uProperRanges[hitMouth].y,float(hitMouth));return;}q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;');
  source=source.replace('  if(done&&nearestRow>=0)shadeObjectHit',capture+'  if(done&&nearestRow>=0)shadeObjectHit');
  return source;
 };
 const prefix=parts.finite.slice(0,parts.finite.indexOf('void main(){'));
 const camera=parts.finite.slice(parts.finite.indexOf('void main(){')+'void main(){'.length,parts.finite.indexOf('  vec3 v=unit(past.yzw)'));
 const resolver=prune(prefix+fs.readFileSync(path.join(__dirname,'ray-resolve.glsl'),'utf8').replace('/* CAMERA_RAY */',camera));
 return {finite:add(parts.finite),thin:add(parts.thin),resolver};
};
