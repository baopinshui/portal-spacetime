uniform vec4 inkAnchor, inkBasis;
uniform float inkOpacityCamera, openPaper;
in float inkMeridian;

float triangleCoverage(vec2 p,float apex,float base,float halfWidth){
  vec2 edge=normalize(vec2(base-apex,-halfWidth));
  float distance=max(dot(vec2(abs(p.x),p.y-apex),edge),p.y-base);
  float aa=max(.5*fwidth(distance),.00001);
  return 1.-smoothstep(-aa,aa,distance);
}

vec4 cameraOnPaper(vec3 paper,float alpha,float diffuse){
  if(inkOpacityCamera<=0. || !(kind==2 || (kind==1 && leaf>.99)))return vec4(paper,alpha);
  float c=cos(winding.y),s=sin(winding.y);
  vec2 localXY=mat2(c,-s,s,c)*unscaledPaper.xy;
  if(kind==2)localXY/=mix(.004,1.,openPaper);
  vec2 spine=vec2(clamp(localXY.x,-stock.x,stock.x),0.);
  vec2 normal=normalize(localXY-spine);
  float t=kind==2?inkMeridian:length(localXY-spine)-1.;
  // Unroll the meridian at the observer. On the flat leaf this reduces to
  // its own XY coordinates, including the rounded ends of the stadium.
  vec2 delta=spine+normal*(inkAnchor.z+t-inkAnchor.w)-inkAnchor.xy;
  vec2 forward=inkBasis.xy,side=vec2(-forward.y,forward.x);
  vec2 p=vec2(dot(delta,side),dot(delta,forward))/1.40;
  float outer=triangleCoverage(p,0.,.18,.21);
  float inner=triangleCoverage(p,.04,.155,.143);
  float coverage=outer*inkOpacityCamera*step(.25,dot(normal,inkBasis.zw))*step(abs(t-inkAnchor.w),.55);
  vec3 pigment=mix(vec3(.060,.080,.088),vec3(.975,.937,.828),inner)*diffuse;
  float resultAlpha=alpha+coverage*(1.-alpha);
  return vec4(mix(paper*alpha,pigment,coverage)/resultAlpha,resultAlpha);
}
