uniform highp sampler2D uSolidPrevious;
uniform int uSolidPeel;
uniform float uSolidDepthFar;
uniform mat3 uCamRest;
uniform vec4 uCamRight,uCamUp,uCamForward;
flat in vec4 ra,rb,rc,rd,re,rf,rz0,rz1;
flat in ivec3 rmeta;
layout(location=0) out vec4 outColor;
void main(){
 vec2 pixel=(2.*gl_FragCoord.xy-uResolution)/uResolution.x;
 vec3 n=normalize(vec3(pixel*uTanHalfFov,1.)),spatial=n.x*uCamRight.yzw+n.y*uCamUp.yzw+n.z*uCamForward.yzw;
 float speed=sqrt(max(dot(spatial,spatial),1.e-30));vec3 direction=spatial/speed;
 vec4 X=vec4(uCamQ,uSolidTime.z/uSolidTime.y),K=vec4(direction,(-(1.-uRayMix)/speed)*uInvC/uSolidTime.y);
 float best=FAR,previous=uSolidPeel==0?-1.:texelFetch(uSolidPrevious,ivec2(gl_FragCoord.xy),0).x;
 if(previous>FAR*.5)discard;
 // Test all simplex hits independently: a later simplex may survive peeling
 // even when an earlier intersection of this same prism does not.
 for(int part=0;part<uSolidWork.x;part++){
  vec4 a=ra,b=part==2?rd:rb,c=part==0?rc:re,d=rf;
  vec4 z=part==0?vec4(rz0.xyz,rz1.y):part==1?vec4(rz0.xy,rz1.xy):vec4(rz0.xw,rz1.xy);
  float hit;vec4 weights;vec3 normal;
  if(!esSimplex(part,X,K,a,b,c,d,best,hit,weights,normal)||hit<=previous+3.e-5)continue;
  float s=dot(z,weights),L=HALFPI*uParams.z;
  if(rmeta.z==0&&s> -L+2.e-6||rmeta.z==1&&s<L-2.e-6)continue;
  best=hit;
 }
 if(best>FAR*.5)discard;
 gl_FragDepth=best/uSolidDepthFar;outColor=vec4(best,vec3(rmeta));
}
