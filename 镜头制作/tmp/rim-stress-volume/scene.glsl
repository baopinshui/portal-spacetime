uniform sampler2D chapterSky,chapterType;
uniform bool chapterOn,chapterTitleVisible;
vec2 skyCoord(vec3 d){
 // The front image occupies the central tile of the 110-degree view.
 const vec2 tile=2.*vec2(1.4281480067,.8033332538);
 vec3 box=vec3(1.5*tile,1.),a=abs(d)/box;
 if(a.z>=a.x&&a.z>=a.y)return .5+vec2(-sign(d.z)*d.x,d.y)/(abs(d.z)*tile);
 if(a.x>=a.y)return .5+vec2(sign(d.x)*d.z,d.y)*box.x/(abs(d.x)*tile);
 return .5+vec2(d.x,sign(d.y)*d.z)*box.y/(abs(d.y)*tile);
}
const vec3 chapterMid=vec3(-8.9,.99,6.51);
const vec3 tx=vec3(-1.,0.,0.),tn=vec3(0.,0.,-1.);
vec3 toTitle(vec3 p){return vec3(dot(p,tx),p.y,dot(p,tn));}
const float tw=8.1,th=tw*480./1792.,dep=.065;
float glyph(vec2 xy){
 vec2 uv=xy/vec2(tw,th)+.5;
 return (textureLod(chapterType,uv,0.).r*255.-128.)*(tw/(1792.*3.));
}
float sdf(vec3 p){return max(glyph(p.xy),abs(p.z)-dep);}
float titleIntercept(vec3 q,vec3 v,out vec3 ink){
 vec3 o=toTitle(q-chapterMid),d=toTitle(v);
 vec3 inv=1./mix(d,vec3(1e-12),lessThan(abs(d),vec3(1e-12)));
 vec3 hi=vec3(tw*.5,th*.5,dep+.001),l=(-hi-o)*inv,r=(hi-o)*inv;
 vec3 ne=min(l,r),fa=max(l,r);float t=max(.00001,max(ne.x,max(ne.y,ne.z))),last=min(fa.x,min(fa.y,fa.z));
 for(int j=0;j<110;j++){
  if(t>last)break;vec3 p=o+t*d;float ds=sdf(p);
  if(ds<.0018){
   float edge=glyph(p.xy),face=smoothstep(-.006,.026,abs(p.z)-dep+.024)*smoothstep(-.003,.014,-edge);
   vec2 grad=vec2(glyph(p.xy+vec2(.012,0))-glyph(p.xy-vec2(.012,0)),glyph(p.xy+vec2(0,.012))-glyph(p.xy-vec2(0,.012)));
   float light=dot(grad/max(.00001,length(grad)),vec2(-.50,.86))*.5+.5;
   vec3 side=mix(vec3(.035,.049,.065),vec3(.15,.20,.25),light);
   vec3 front=p.y>th*.20?vec3(1.0,.66,.18):vec3(1.5,1.42,1.22);
   ink=mix(side,front,face);return t;
  }
  t+=max(.0015,ds*.9);
 }return 1.e20;
}
