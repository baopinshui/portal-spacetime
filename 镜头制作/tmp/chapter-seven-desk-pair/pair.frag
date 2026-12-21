uniform vec3 leftBase,rightBase,innerMin,innerMax;
uniform float materialMix,leftTurn;
uniform sampler2D slimeMap,glassMap;
#ifdef RED_STONE
uniform sampler2D rockSideMap,rockTopMap,rockBottomMap;
#endif

struct BoxHit {
  vec3 origin,dir,face;
  float entry,exitT;
};
vec3 axisNormal(vec3 distances,vec3 signs){
  if(distances.x>max(distances.y,distances.z))return vec3(signs.x,0.,0.);
  if(distances.y>distances.z)return vec3(0.,signs.y,0.);
  return vec3(0.,0.,signs.z);
}
BoxHit bounds(vec3 o,vec3 d,vec3 lo,vec3 hi){
  vec3 inv=mix(vec3(-1.),vec3(1.),greaterThanEqual(d,vec3(0.)))/max(abs(d),vec3(1.e-7));
  vec3 a=(lo-o)*inv,b=(hi-o)*inv;
  vec3 front=min(a,b),back=max(a,b);
  return BoxHit(o,d,axisNormal(front,-sign(inv)),
                max(front.x,max(front.y,front.z)),min(back.x,min(back.y,back.z)));
}
BoxHit intersectBox(vec3 center,vec3 rd,mat2 rot){
  vec3 delta=eye-center;
  vec3 o=vec3(rot*delta.xy,delta.z)-vec3(sway*delta.z,0.,extent.z*.5);
  vec3 d=vec3(rot*rd.xy,rd.z)-vec3(sway*rd.z,0.,0.);
  return bounds(o,d,-extent*.5,extent*.5);
}
bool valid(BoxHit h){return h.entry>0.&&h.exitT>h.entry;}
vec3 normalAt(BoxHit h,mat2 rot){
  return normalize(vec3(transpose(rot)*h.face.xy,h.face.z-sway*h.face.x));
}
// In desk coordinates, +x is east, +y north and +z up. Texture images
// are uploaded with UNPACK_FLIP_Y, hence v grows towards the top here.
vec2 faceUV(vec3 p,vec3 n){
  if(n.x>.5)return p.yz;
  if(n.x<-.5)return vec2(1.-p.y,p.z);
  if(n.y>.5)return vec2(1.-p.x,p.z);
  if(n.y<-.5)return p.xz;
  if(n.z>.5)return p.xy;
  return vec2(p.x,1.-p.y);
}
vec3 texturedFace(vec3 bg,BoxHit h,sampler2D tex){
  vec3 p=(h.origin+h.entry*h.dir)/extent+.5;
  vec4 paint=texture(tex,faceUV(p,h.face));
  float shade=dot(abs(h.face),vec3(.66,.83,1.));
  return mix(bg,paint.rgb*shade,paint.a);
}
vec3 appearance(vec3 bg,BoxHit h,bool isLeft,vec3 rd,mat2 rot){
  vec3 original=bg,finish=bg;
  if(materialMix<1.){
    vec3 n=normalAt(h,rot);
    float key=max(dot(n,normalize(vec3(-.70,.32,1.13))),0.);
    original=gelAppearance(bg,rd,h.origin,h.dir,h.entry,h.exitT,n,key);
  }
  if(materialMix>0.){
    if(isLeft){
      BoxHit inner=bounds(h.origin,h.dir,(innerMin-.5)*extent,(innerMax-.5)*extent);
      if(valid(inner))finish=texturedFace(finish,inner,slimeMap);
      finish=texturedFace(finish,h,slimeMap);
    }else{
#ifdef RED_STONE
      if(h.face.z>.5)finish=texturedFace(finish,h,rockTopMap);
      else if(h.face.z<-.5)finish=texturedFace(finish,h,rockBottomMap);
      else finish=texturedFace(finish,h,rockSideMap);
#else
      finish=texturedFace(finish,h,glassMap);
#endif
    }
  }
  return mix(original,finish,materialMix);
}
void main(){
  vec2 uv=gl_FragCoord.xy/resolution,ndc=2.*uv-1.;
  vec3 rd=normalize(forward+lens*(ndc.x*(16./9.)*rightDir+ndc.y*up));
  mat2 leftRot=rotateToBody(azimuth+leftTurn),rightRot=rotateToBody(azimuth);
  BoxHit a=intersectBox(leftBase,rd,leftRot),b=intersectBox(rightBase,rd,rightRot);
  float shadowA=1.-shadeGroundAt(rd,leftBase,leftRot),shadowB=1.-shadeGroundAt(rd,rightBase,rightRot);
  float lift=leftBase.z-base.z;
  vec3 bg=texture(deskImage,uv).rgb*(1.-max(shadowA*(1.+.36*materialMix),shadowB*(1.-.65*materialMix))*exp(-lift*.85));
  vec3 color=bg;
  if(valid(a)&&valid(b)){
    bool leftInFront=a.entry<=b.entry;
    BoxHit nearBox=a,farBox=b;
    mat2 nearRot=leftRot,farRot=rightRot;
    if(!leftInFront){nearBox=b;farBox=a;nearRot=rightRot;farRot=leftRot;}
    // The volume common to both copies contributes once during separation.
    float overlap=max(0.,min(a.exitT,b.exitT)-max(a.entry,b.entry));
    float independent=clamp(1.-overlap/(farBox.exitT-farBox.entry),0.,1.);
    if(independent>0.)bg=mix(bg,appearance(bg,farBox,!leftInFront,rd,farRot),independent);
    color=appearance(bg,nearBox,leftInFront,rd,nearRot);
  }else if(valid(a))color=appearance(bg,a,true,rd,leftRot);
  else if(valid(b))color=appearance(bg,b,false,rd,rightRot);
  outColor=vec4(color,1.);
}
