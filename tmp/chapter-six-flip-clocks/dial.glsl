float handStroke(vec2 p,vec2 direction,float start,float end,float root,float tip,float aa){
  float along=dot(p,direction);
  float width=mix(root,tip,clamp((along-start)/(end-start),0.,1.));
  float across=abs(dot(p,vec2(-direction.y,direction.x)))-width;
  float boundary=max(across,max(start-along,along-end));
  return 1.-smoothstep(-aa,aa,boundary);
}
float dialTicks(float angle,float radius,float count,float width,float low,float high,float aa){
  float pitch=6.28318530718/count;
  float lateral=abs(fract(angle/pitch+.5)-.5)*pitch*radius;
  float edge=max(lateral-width,max(low-radius,radius-high));
  return 1.-smoothstep(-aa,aa,edge);
}
vec3 analogDial(vec2 p,float seconds){
  float radius=length(p),aa=.60*max(fwidth(p.x),fwidth(p.y)),theta=atan(p.x,p.y);
  vec3 face=mix(vec3(1.,.962,.831),vec3(.97,.904,.724),.28*radius+.12*(1.-p.y));
  vec3 ink=vec3(.205,.142,.101),hand=vec3(.55,.206,.095);
  float marks=max(dialTicks(theta,radius,60.,.008,.847,.919,aa),dialTicks(theta,radius,12.,.014,.756,.927,aa));
  marks=max(marks,dialTicks(theta,radius,4.,.023,.704,.931,aa));
  face=mix(face,ink,marks);
  float shortAngle=6.28318530718*seconds/3600.,longAngle=6.28318530718*seconds/60.;
  vec2 shortDir=vec2(sin(shortAngle),cos(shortAngle)),longDir=vec2(sin(longAngle),cos(longAngle));
  face=mix(face,ink,handStroke(p,shortDir,-.105,.48,.042,.026,aa));
  face=mix(face,hand,handStroke(p,longDir,-.14,.80,.037,.017,aa));
  face=mix(face,ink,1.-smoothstep(.069-aa,.069+aa,radius));
  return mix(face,vec3(.98,.736,.31),1.-smoothstep(.036-aa,.036+aa,radius));
}
