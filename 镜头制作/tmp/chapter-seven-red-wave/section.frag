uniform float waveShot,section,backgroundDim,drawGelMesh,drawRockMesh,warning,initialized;
uniform sampler2D fields;

vec3 colors(float u){
  const vec3 blue=vec3(.035,.075,.46),cyan=vec3(.035,.70,.87);
  const vec3 yellow=vec3(1.,.85,.18),red=vec3(.91,.12,.055);
  if(u<.36)return mix(blue,cyan,clamp(u/.36,0.,1.));
  if(u<.72)return mix(cyan,yellow,(u-.36)/.36);
  return mix(yellow,red,clamp((u-.72)/.28,0.,1.));
}
vec3 sectionInk(BoxHit h,bool left){
  vec3 p=(h.origin+h.entry*h.dir)/extent+.5;
  vec4 field=initialized*texture(fields,vec2(clamp(p.z,0.,1.),.25));
  bool stress=left?p.x<.5:p.x>=.5;
  float u=left?(stress?field.g:field.r):(stress?field.a:field.b);
  vec3 ink=colors(u);
  if(!left&&stress&&field.a>.999/255.&&warning>0.){
    // A second row contains the signed tensile-limit test. Compressive
    // bands have the same magnitude colour but are never flashed.
    float failed=texture(fields,vec2(clamp(p.z,0.,1.),.75)).r;
    ink=mix(ink,vec3(1.,.96,.80),warning*failed);
  }
  float edge=min(min(p.x,1.-p.x),min(p.z,1.-p.z));
  ink=mix(ink,left?vec3(.55,.84,.25):vec3(.87,.44,.20),1.-smoothstep(.008,.012,edge));
  return mix(ink,vec3(.96,.96,.94),1.-smoothstep(.0015,.004,abs(p.x-.5)));
}
vec3 castBody(vec3 bg,vec3 rd,bool left,vec3 center,mat2 rot){
  vec3 delta=eye-center;
  vec3 o=vec3(rot*delta.xy,delta.z)-vec3(0,0,extent.z*.5);
  vec3 d=vec3(rot*rd.xy,rd.z);
  vec3 lo=extent*vec3(-.5,-.5+.5*section,-.5);
  vec3 hi=extent*vec3(.5,.5,.5);
  BoxHit h=bounds(o,d,lo,hi);
  if(!valid(h))return bg;
  vec3 color=appearance(bg,h,left,rd,rot);
  if(section>0.&&h.face.y<-.5)color=mix(color,sectionInk(h,left),smoothstep(0.,.50,section));
  return color;
}
void main(){
  if(waveShot<.5){originalPair();return;}
  vec2 uv=gl_FragCoord.xy/resolution,ndc=2.*uv-1.;
  vec3 rd=normalize(forward+lens*(ndc.x*(16./9.)*rightDir+ndc.y*up));
  mat2 leftRot=rotateToBody(azimuth+leftTurn),rightRot=rotateToBody(azimuth);
  float a=1.-shadeGroundAt(rd,leftBase,leftRot),b=1.-shadeGroundAt(rd,rightBase,rightRot);
  vec3 bg=texture(deskImage,uv).rgb*(1.-max(a*1.36,b*.95))*(1.-backgroundDim);
  vec3 color=bg;
  if(drawGelMesh<.5)color=castBody(color,rd,true,leftBase,leftRot);
  if(drawRockMesh<.5)color=castBody(color,rd,false,rightBase,rightRot);
  outColor=vec4(color,1.);
}
