uniform int uCSOn;
uniform vec3 uCSOrigin,uCSA,uCSC;
uniform vec2 uCSXZ,uCSAxis;
uniform vec4 uCSAnim;
uniform vec3 uCSGhost[3],uCSAxes[9],uCSTrail[75];
const vec3 csB=vec3(-2.42,1.50,.04),csUp=vec3(0,1,0);
const vec2 csHole=vec2(1.04,1.02);
vec3 csLight=vec3(0.);float csTrans=1.;int csTrailMask=0;
struct CSH{float t;int id;vec3 n;vec3 uv;};
vec3 csLocal(vec3 d){return vec3(dot(d.xz,vec2(uCSXZ.x,-uCSXZ.y)),d.y,dot(d.xz,vec2(-uCSXZ.y,-uCSXZ.x)));}
vec3 csWorld(vec3 d){return csLocal(d);}
mat3 csFrame(int side){
 vec2 w=side==0?uCSAxis:vec2(.99281,-.11971);
 return mat3(vec3(w.x,0,w.y),csUp,vec3(-w.y,0,w.x));
}
void csThrough(int id,inout vec3 pos,inout vec3 dir){
 int from=id-20,to=1-from;mat3 a=csFrame(from),b=csFrame(to);
 vec3 ca=from==0?uCSA:csB,cb=to==0?uCSA:csB;
 pos=cb+b*((transpose(a)*(pos-ca))*vec3(-1,1,-1));
 dir=b*((transpose(a)*dir)*vec3(-1,1,-1));
}
vec3 csInv(vec3 d){return 1./mix(vec3(1.e-15),d,greaterThan(abs(d),vec3(1.e-15)));}
vec2 csRange(vec3 o,vec3 d,vec3 h){
 vec3 di=csInv(d),aa=(-h-o)*di,bb=(h-o)*di,lo=min(aa,bb),hi=max(aa,bb);
 return vec2(max(lo.x,max(lo.y,lo.z)),min(hi.x,min(hi.y,hi.z)));
}
vec3 csBoxN(vec3 p,vec3 h){
 vec3 n=abs(p/h);if(n.x>=n.y&&n.x>=n.z)return vec3(sign(p.x),0,0);
 return n.y>=n.z?vec3(0,sign(p.y),0):vec3(0,0,sign(p.z));
}
void csBox(vec3 o,vec3 d,vec3 c,vec3 h,mat3 B,int id,inout CSH hit){
 vec3 r=transpose(B)*(o-c),v=transpose(B)*d;vec2 ab=csRange(r,v,h);
 if(ab.x>ab.y||ab.x<.0001||ab.x>=hit.t)return;
 vec3 p=r+ab.x*v;hit=CSH(ab.x,id,B*csBoxN(p,h),p);
}
void csCube(vec3 o,vec3 d,vec3 c,mat3 B,int id,vec3 gate,vec3 gn,bool clip,inout CSH hit){
 vec3 r=transpose(B)*(o-c),v=transpose(B)*d;vec3 halfSide=vec3(.36);vec2 ab=csRange(r,v,halfSide);
 if(ab.x<.0001||ab.x>ab.y||ab.x>=hit.t)return;
 float t=ab.x;if(clip&&dot(o+t*d-gate,gn)<-.00001)t=ab.y;
 if(t>=hit.t||(clip&&dot(o+t*d-gate,gn)<-.00001))return;
 vec3 p=r+t*v;hit=CSH(t,id,B*csBoxN(p,halfSide),p);
}
void csCylinder(vec3 o,vec3 d,vec3 a,vec3 b,float rad,int id,inout CSH hit){
 vec3 ba=b-a;float len=length(ba);if(len<.0001)return;
 vec3 n=ba/len,p=o-a;float z=dot(p,n),w=dot(d,n);
 vec3 pd=p-z*n,dd=d-w*n;float A=dot(dd,dd),B=dot(pd,dd),C=dot(pd,pd)-rad*rad;
 if(C<0.&&z>=0.&&z<=len)return;
 float disc=B*B-A*C;
 if(disc>=0.&&A>1.e-8){
  float t=(-B-sqrt(disc))/A,s=z+t*w;
  if(t>.0001&&t<hit.t&&s>=0.&&s<=len)hit=CSH(t,id,normalize(pd+t*dd),vec3(s/len,0,0));
 }
 if(abs(w)>.000001){
  float end=w<0.?len:0.,t=(end-z)/w;
  if(t>.0001&&t<hit.t&&length(pd+t*dd)<=rad)hit=CSH(t,id,w<0.?n:-n,vec3(0));
 }
}
void csPortal(vec3 o,vec3 d,int side,inout CSH hit){
 mat3 B=csFrame(side);vec3 c=side==0?uCSA:csB;
 vec3 r=transpose(B)*(o-c),v=transpose(B)*d;
 // Four extruded rails frame an actual opening, including the rear face.
 for(int j=0;j<2;j++){float s=j==0?-1.:1.;
  csBox(o,d,c+B[0]*s*(csHole.x+.071),vec3(.071,csHole.y+.14,.082),B,side==0?8:7,hit);
  csBox(o,d,c+B[1]*s*(csHole.y+.071),vec3(csHole.x,.071,.082),B,side==0?8:7,hit);
 }
 if(abs(v.z)<.00001)return;float t=-r.z/v.z;
 if(t<.0001||t>=hit.t)return;
 vec2 uv=r.xy+t*v.xy;if(any(greaterThan(abs(uv),csHole)))return;
 vec2 lip=csHole-abs(uv);
 hit=CSH(t,min(lip.x,lip.y)<.018?(side==0?11:10):20+side,B[2]*(-sign(v.z)),vec3(uv,0));
}
CSH csScene(vec3 o,vec3 d,float limit){
 CSH h=CSH(limit,0,vec3(0),vec3(0));mat3 I=mat3(1.);
 vec2 area=csRange(o-vec3(0,2.45,.47),d,vec3(5.4,2.7,4.58));
 if(area.x>area.y||area.y<0.||max(0.,area.x)>limit)return h;
 csBox(o,d,vec3(0,-.105,.40),vec3(5.31,.105,4.46),I,1,h);
 csBox(o,d,vec3(0,2.21,-3.95),vec3(5.31,2.21,.085),I,2,h);
 csBox(o,d,vec3(-5.21,1.66,-2.73),vec3(.10,1.66,1.18),I,3,h);
 csBox(o,d,vec3(5.21,1.84,-2.66),vec3(.10,1.84,1.27),I,4,h);
 vec3 foot=vec3(.05,0,-.60),top=foot+vec3(0,2.64,0);
 csCylinder(o,d,foot,foot+vec3(0,.13,0),.35,22,h);
 csCylinder(o,d,foot+vec3(0,.10,0),top,.137,5,h);
 csCylinder(o,d,top-vec3(0,.24,0),top+vec3(0,.10,0),.193,8,h);
 csCylinder(o,d,top,uCSA-csFrame(0)[0]*1.09,.126,5,h);
 csCylinder(o,d,uCSA-csFrame(0)[0]*1.29,uCSA-csFrame(0)[0]*1.08,.162,22,h);
 for(int i=0;i<2;i++){
  vec3 base=csB+csFrame(1)[0]*(i==0?-.83:.83);base.y=.05;
  csBox(o,d,base,vec3(.18,.045,.33),csFrame(1),22,h);
  csBox(o,d,base+vec3(0,.17,0),vec3(.075,.16,.07),csFrame(1),7,h);
 }
 csPortal(o,d,0,h);csPortal(o,d,1,h);
 if(uCSAnim.x<1.)csCube(o,d,uCSC,I,12,uCSA,csFrame(0)[2],true,h);
 for(int j=0;j<3;j++){
  if(j!=0&&uCSAnim.x<=0.)continue;
  mat3 basis=mat3(uCSAxes[3*j],uCSAxes[3*j+1],uCSAxes[3*j+2]);
  csCube(o,d,uCSGhost[j],basis,uCSAnim.x<=0.?12:13+j,csB,csFrame(1)[2],uCSAnim.x<=0.,h);
 }
 if(uCSAnim.x>.035)for(int j=0;j<3;j++)if((csTrailMask&(1<<j))==0)for(int i=0;i<24;i++){
  vec3 a=uCSTrail[25*j+i],b=uCSTrail[25*j+i+1];
  csCylinder(o,d,a,b,.017+.009*float(i)/23.,16+j,h);
 }
 return h;
}
vec3 csTint(int j){return j==0?vec3(.25,.88,.99):j==1?vec3(.77,.63,1.):vec3(1.,.68,.27);}
float csShadow(vec2 p,vec2 a,vec2 b,float r,float blur){
 vec2 v=b-a;float h=clamp(dot(p-a,v)/max(.00001,dot(v,v)),0.,1.);
 return 1.-smoothstep(r,r+blur,length(p-a-h*v));
}
vec4 csShade(CSH hit,vec3 w,vec3 ray){
 int id=hit.id;vec3 n=hit.n,p=hit.uv,base;float alpha=1.;
 vec3 sun=normalize(vec3(-.58,.96,.65));float diff=max(0.,dot(n,sun));
 float lighting=.68+.32*diff+.045*n.y;
 if(id==1){
  if(n.y>.5){
   vec2 tile=w.xz/.88;float checker=mod(floor(tile.x)+floor(tile.y),2.);
   base=mix(vec3(.34,.375,.393),vec3(.395,.427,.436),checker);
   float edge=5.27-abs(w.x);float trim=(1.-smoothstep(.012,.026,abs(edge-.18)));
   base=mix(base,vec3(.71,.70,.58),trim*.42);
   vec2 throwDir=vec2(.45,-.43);
   float sh=csShadow(w.xz,vec2(.05,-.60),vec2(.05,-.60)+2.64*throwDir,.14,.22);
   for(int j=0;j<2;j++){vec3 c=j==0?uCSA:csB;mat3 f=csFrame(j);
    vec2 shadowCenter=c.xz+c.y*throwDir;sh=max(sh,.75*csShadow(w.xz,shadowCenter-f[0].xz*1.14,shadowCenter+f[0].xz*1.14,.14,.28));
   }
   float solidWeight=smoothstep(-.47,.44,dot(uCSC-uCSA,csFrame(0)[2]));
   vec2 cubeShadow=uCSC.xz+uCSC.y*throwDir;
   sh=max(sh,.86*solidWeight*csShadow(w.xz,cubeShadow,cubeShadow,.27,.32));
   for(int j=0;j<3;j++){vec2 spot=uCSGhost[j].xz+uCSGhost[j].y*throwDir;
    float strength=j==0?mix(.72,.33,uCSAnim.y):.33*uCSAnim.y;
    sh=max(sh,strength*(1.-solidWeight)*csShadow(w.xz,spot,spot,.23,.36));}
   base*=1.-.30*sh;
  }else base=vec3(.20,.245,.26);
 }else if(id>=2&&id<=4){
  vec3 col=id==2?vec3(.56,.69,.58):id==3?vec3(.65,.42,.39):vec3(.76,.68,.49);
  float tangent=id==2?w.x:w.z;float alt=mod(floor((tangent+.23)/1.84)+floor(w.y/1.54),2.);
  base=col*(.957+.043*alt);
  base*=.88+.12*smoothstep(0.,.66,w.y);
 }else if(id==5||id==7||id==8||id==22){
  base=id==5?vec3(.82,.52,.32):id==7?vec3(.19,.56,.72):id==8?vec3(.91,.57,.30):vec3(.22,.28,.30);
  base+=pow(max(0.,dot(n,normalize(sun-ray))),26.)*.15;
 }else if(id==10||id==11){return vec4(id==10?vec3(.52,.93,.98):vec3(1.,.80,.49),1.);}
 else if(id>=16){return vec4(csTint(id-16),.57);}
 else{
  vec3 a=abs(p);vec2 face=a.z>=max(a.x,a.y)?p.xy:a.x>=a.y?p.zy:p.xz;
  float dist=max(abs(face.x),abs(face.y)),rim=smoothstep(.296,.323,dist);
  float corner=step(.23,min(abs(face.x),abs(face.y)));
  base=mix(vec3(.91,.80,.52),vec3(.38,.34,.25),rim*.90);
  base=mix(base,vec3(.96,.91,.72),corner);
  float badge=1.-smoothstep(.20,.211,max(abs(face.x),abs(face.y)*1.72));
  base=mix(base,vec3(.18,.24,.26),badge);
  vec2 dots=face*vec2(1.,1.12);float mark=min(length(dots-vec2(-.079,-.010)),length(dots-vec2(.066,.044)));
  base=mix(base,vec3(.97,.91,.68),1.-smoothstep(.024,.037,mark));
  if(id>=13){
   vec3 tint=csTint(id-13);float edge=smoothstep(.285,.341,dist),fade=uCSAnim.y;
   vec3 spectral=mix(tint*.76,tint*.91+vec3(.09),edge);
   spectral=mix(spectral,vec3(.23,.31,.34)+.20*tint,badge*.72);
   spectral=mix(spectral,vec3(1.),1.-smoothstep(.025,.038,mark));
   base=mix(base,spectral,fade);alpha=mix(1.,.57+.30*edge,fade);
  }
 }
 return vec4(clamp(base*lighting,0.,1.),alpha);
}
