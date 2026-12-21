// h=0, a>0: the two rounded boundary surfaces are identified directly.
// Tangential momentum and local energy are continuous; the outward normal
// reverses. This is one Householder reflection, including the curved rim.
bool pcCross(inout vec3 x,inout vec3 v,inout float time,inout float kt,inout float scale,int mouth){
 vec4 event=glueFour(mouth,mouthLocalEvent(mouth,vec4(time,x)),true);
 vec4 k=glueFour(mouth,mouthLocalFour(mouth,vec4(kt,v)),true);
 float rho=length(event.yz);vec3 normal;
 if(rho<=uParams.x)normal=vec3(0.,0.,sign(event.w));
 else normal=normalize(vec3(event.yz*((rho-uParams.x)/rho),event.w));
 k.yzw-=2.*dot(normal,k.yzw)*normal;
 // The rounded cutout is convex in its inertial frame. After an outward
 // crossing this straight exterior segment cannot hit the same mouth again.
 int target=mouth^1;collapsedContact=target;PM frame=pmAt(target,event.x);
 vec4 outEvent=frame.z+frame.F*vec4(0.,glueFour(target,event,false).yzw);
 k=frame.F*glueFour(target,k,false);float speed=length(k.yzw);
 x=outEvent.yzw;time=outEvent.x;v=k.yzw/speed;kt=k.x/speed;scale*=speed;return true;
}
