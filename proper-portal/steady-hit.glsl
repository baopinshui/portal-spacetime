// Work in the fixed inertial rest frame of a uniformly spinning centre.
// Along X+lK the Fermi time is affine and the rest-frame straight ray only
// needs one Rodrigues rotation per trial, not a trajectory/table lookup.
float pmSteadyHit(vec3 p,vec4 rest,vec3 omega,float cutoff){
 float radius=uParams.x+uParams.y,w=length(omega),speed=length(rest.yzw),kt=rest.x,rate=w*kt;vec3 axis=w>0.?omega/w:vec3(0.,0.,1.);
 // Axial roll preserves the entire circular mouth as a set. Likewise a ray
 // with zero rest-frame time component sees one fixed orientation. Only the
 // hit FRAME rotates; finding the boundary requires no rotation or search.
 if(rate==0.||(omega.x==0.&&omega.y==0.)){
  if(uParams.y>0.)return mouthHitLocal(p,rest.yzw,cutoff);
  float hit=FAR;
  if(rest.w!=0.)hit=-p.z/rest.w;
  else if(abs(p.z)<1.e-7){float a=dot(rest.yz,rest.yz),b=dot(p.xy,rest.yz),c=dot(p.xy,p.xy)-uParams.x*uParams.x,D=b*b-a*c;if(a>0.&&b<0.&&c>0.&&D>=0.)hit=c/(-b+sqrt(D));}
  return hit>2.e-5&&hit<cutoff&&dot((p+hit*rest.yzw).xy,(p+hit*rest.yzw).xy)<=uParams.x*uParams.x?hit:FAR;
 }
 float lo=0.,hi=cutoff,A=dot(rest.yzw,rest.yzw),B=dot(p,rest.yzw),C=dot(p,p)-radius*radius;
 if(A>0.){float disc=B*B-A*C;if(disc<0.)return FAR;float root=sqrt(disc);lo=max(0.,(-B-root)/A);hi=min(hi,(-B+root)/A);if(hi<lo)return FAR;}else if(C>0.)return FAR;
 if(uParams.y==0.){
  float cp=axis.z*dot(axis,p),cv=axis.z*dot(axis,rest.yzw);bool coplanar=rate==0.?(p.z==0.&&rest.w==0.):cp==0.&&cv==0.&&p.z==0.&&rest.w==0.&&cross(axis,p).z==0.&&cross(axis,rest.yzw).z==0.;
  if(coplanar){float disc=B*B-A*C;if(!(A>0.&&B<0.&&C>0.&&disc>=0.))return FAR;float t=C/(-B+sqrt(disc));return t>2.e-5&&t<cutoff?t:FAR;}
 }
 float M=2.*w*speed*abs(kt)+w*w*radius*kt*kt,maxSpeed=speed+w*radius*abs(kt),l=lo,previousZ=0.,previousD=0.,previousL=lo;
 for(int j=0;j<uProperLimits.y;j++){
  if(l>hi)break;vec3 q=pmRotate(p+l*rest.yzw,axis,-rate*l),v=pmRotate(rest.yzw,axis,-rate*l)-cross(omega,q)*kt;float rho=length(q.xy),d=diskF(q),eps=max(2.e-7*radius,min(2.e-5,.002*uParams.z));
  bool crossedFace=uParams.y>0.&&j>0&&previousZ*q.z<0.&&rho<=uParams.x;
  bool candidate=crossedFace|| (uParams.y==0.?(l>2.e-5&&(abs(q.z)<2.e-6*max(1.,radius)||j>0&&previousZ*q.z<0.)&&rho<=uParams.x+4.e-6):(d<=eps&&dot(diskN(q),v)<-1.e-7&&(d>=-eps||j>0&&previousD>=0.)));
  if(candidate){float root=l;
   for(int refine=0;refine<uProperStages;refine++){vec3 r=pmRotate(p+root*rest.yzw,axis,-rate*root),velocity=pmRotate(rest.yzw,axis,-rate*root)-cross(omega,r)*kt;float f=crossedFace?r.z-sign(previousZ)*uParams.y:uParams.y==0.?r.z:diskF(r),slope=crossedFace||uParams.y==0.?velocity.z:dot(diskN(r),velocity);if(abs(slope)<1.e-12)break;root=clamp(root-f/slope,max(0.,previousL-2.e-5),hi);}
   vec3 r=pmRotate(p+root*rest.yzw,axis,-rate*root);if(uParams.y>0.||root>2.e-5&&length(r.xy)<=uParams.x+2.e-6)return root;
  }
  float remaining=hi-l,step=max(2.e-6,min(remaining,abs(d)/max(2.*maxSpeed,1.e-8))),sep=abs(q.z)-uParams.y;
  // Use the tangent support of the RIM too, not just the two flat faces.
  // q'' is bounded by M over the enclosing sphere, for every ray causal type.
  if(d>=0.)step=max(step,.95*pmSeparatedSpan(d,dot(diskN(q),v),M,remaining+2.e-6));
  if(sep>=0.){float b=sign(q.z)*v.z,safe;if(M==0.)safe=b<0.?sep/-b:(sep>0.||b>0.?remaining:0.);else{float root=sqrt(b*b+2.*M*sep);safe=b>0.?(root+b)/M:(root-b>0.?2.*sep/(root-b):0.);}step=max(step,.9*min(remaining+2.e-6,safe));}
  previousZ=q.z;previousD=d;previousL=l;l+=step;if(j==uProperLimits.y-1)mouthUnresolvedDistance=min(mouthUnresolvedDistance,lo);
 }
 return FAR;
}
