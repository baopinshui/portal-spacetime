uniform int uCSOn;
uniform vec3 uCSOrigin,uCSA,uCSC,uCSExit,uCSColor;
uniform vec2 uCSXZ,uCSAxis,uCSExitAxis;
uniform vec2 uCSAnim;
uniform vec3 uCSGhost[3],uCSAxes[9],uCSTrail[50];
const vec3 csUp=vec3(0,1,0);
const vec2 csHole=vec2(1.04,1.02);
vec3 csLight=vec3(0.);float csTrans=1.;int csTrailMask=0;
struct CSH{float t;int id;vec3 n;vec3 uv;};
vec3 csLocal(vec3 d){return vec3(dot(d.xz,vec2(uCSXZ.x,-uCSXZ.y)),d.y,dot(d.xz,vec2(-uCSXZ.y,-uCSXZ.x)));}
vec3 csWorld(vec3 d){return csLocal(d);}
mat3 csFrame(int side){
 vec2 w=side==0?uCSAxis:uCSExitAxis;
 return mat3(vec3(w.x,0,w.y),csUp,vec3(-w.y,0,w.x));
}
void csThrough(int id,inout vec3 pos,inout vec3 dir){
 int from=id-20,to=1-from;mat3 a=csFrame(from),b=csFrame(to);
 vec3 ca=from==0?uCSA:uCSExit,cb=to==0?uCSA:uCSExit;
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
 mat3 B=csFrame(side);vec3 c=side==0?uCSA:uCSExit;
 vec3 r=transpose(B)*(o-c),v=transpose(B)*d;
 // Four extruded rails frame an actual opening, including the rear face.
 for(int j=0;j<2;j++){float s=j==0?-1.:1.;
  csBox(o,d,c+B[0]*s*(csHole.x+.0355),vec3(.0355,csHole.y+.071,.041),B,side==0?8:7,hit);
  csBox(o,d,c+B[1]*s*(csHole.y+.0355),vec3(csHole.x,.0355,.041),B,side==0?8:7,hit);
 }
 if(abs(v.z)<.00001)return;float t=-r.z/v.z;
 if(t<.0001||t>=hit.t)return;
 vec2 uv=r.xy+t*v.xy;if(any(greaterThan(abs(uv),csHole)))return;
 vec2 lip=csHole-abs(uv);
 hit=CSH(t,min(lip.x,lip.y)<.009?(side==0?11:10):20+side,B[2]*(-sign(v.z)),vec3(uv,0));
}
CSH csScene(vec3 o,vec3 d,float limit){
 CSH h=CSH(limit,0,vec3(0),vec3(0));mat3 I=mat3(1.);
 vec2 area=csRange(o-vec3(0,2.45,.47),d,vec3(5.4,2.7,4.58));
 if(area.x>area.y||area.y<0.||max(0.,area.x)>limit)return h;
 vec3 foot=vec3(.05,0,-.60),top=foot+vec3(0,2.64,0);
 csCylinder(o,d,foot,foot+vec3(0,.13,0),.35,22,h);
 csCylinder(o,d,foot+vec3(0,.10,0),top,.137,5,h);
 csCylinder(o,d,top-vec3(0,.24,0),top+vec3(0,.10,0),.193,8,h);
 csCylinder(o,d,top,uCSA-csFrame(0)[0]*1.09,.126,5,h);
 csCylinder(o,d,uCSA-csFrame(0)[0]*1.29,uCSA-csFrame(0)[0]*1.08,.162,22,h);
 csPortal(o,d,0,h);csPortal(o,d,1,h);
 if(uCSAnim.x<=0.)csCube(o,d,uCSC,I,12,uCSA,csFrame(0)[2],true,h);
 for(int j=0;j<3;j++){
  if(j!=0&&uCSAnim.x<=0.)continue;
  mat3 basis=mat3(uCSAxes[3*j],uCSAxes[3*j+1],uCSAxes[3*j+2]);
  csCube(o,d,uCSGhost[j],basis,uCSAnim.x<=0.?19:13+j,uCSExit,csFrame(1)[2],uCSAnim.x<=0.,h);
 }
 if(uCSAnim.x>1.)for(int j=0;j<2;j++)if((csTrailMask&(1<<j))==0)for(int i=0;i<24;i++){
  vec3 a=uCSTrail[25*j+i],b=uCSTrail[25*j+i+1];
  csCylinder(o,d,a,b,.012,16+j,h);
 }
 return h;
}
vec3 csTint(int j){return j==0?vec3(.16,.81,.93):j==1?vec3(.71,.37,.93):vec3(1.,.68,.20);}
vec4 csShade(CSH hit,vec3 ray,float distance){
 int id=hit.id;
 if(id==10||id==11)return vec4(id==10?vec3(.52,.93,.98):vec3(1.,.80,.49),1.);
 if(id==16||id==17)return vec4(csTint(id==16?0:2),.50*uCSAnim.y);
 vec3 n=hit.n,view=ray,sun=csLocal(unit(vec3(-.4,.85,.3))),base;
 float alpha=1.;
 if(id==12||id==19||(id>=13&&id<=15)){
  int j=id==19?0:clamp(id-13,0,2);
  mat3 B=id==12?mat3(1.):mat3(uCSAxes[3*j],uCSAxes[3*j+1],uCSAxes[3*j+2]);
  n=csBoxN(hit.uv,vec3(.36));view=transpose(B)*ray;sun=transpose(B)*sun;
  base=uCSColor;
  if(id>=13&&id<=15){base=mix(base,csTint(j),.68*uCSAnim.y);alpha=mix(1.,.73,uCSAnim.y);}
  float fp=max(.001,distance*uTanHalfFov/uResolution.x)/max(abs(dot(n,view)),.12);
  base=boxChecker(hit.uv,n,vec3(.36),base,fp);
 }else{
  base=id==5?vec3(.82,.40,.17):id==7?vec3(.065,.48,.81):id==8?vec3(.94,.38,.085):vec3(.14,.19,.21);
 }
 vec3 col=shadeLit(base,n,view,distance,.65,sun,1.);
 col=1.-exp(-max(col,vec3(0.))*uExposure);
 return vec4(displayCurve(pow(col,vec3(1./2.2))),alpha);
}
