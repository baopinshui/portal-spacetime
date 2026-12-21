uniform sampler2D solvedMesh;
uniform int solvedN,setupFull;
uniform mat3 solvedA,solvedB;
uniform float solvedScale;
vec4 meshTex(int i){return texelFetch(solvedMesh,ivec2(i%1024,i/1024),0);}
bool meshBox(int addr,vec3 o,vec3 inv,float best){
 vec3 lo=(meshTex(addr).xyz-o)*inv,hi=(meshTex(addr+1).xyz-o)*inv;
 vec3 a=min(lo,hi),b=max(lo,hi);float enter=max(a.x,max(a.y,a.z)),leave=min(b.x,min(b.y,b.z));
 return leave>=max(2.e-5,enter)&&enter<best;
}
void meshTriangle(vec4 a,vec4 b,vec4 c,vec3 o,vec3 d,int m,float raw,
                  inout float best,inout vec3 normHit,inout float stress){
 vec3 ab=b.xyz-a.xyz,ac=c.xyz-a.xyz,p=cross(d,ac);float det=dot(ab,p);
 if(abs(det)<1.e-12)return;vec3 dif=o-a.xyz;float u=dot(dif,p)/det;
 if(u<0.||u>1.)return;vec3 h=cross(dif,ab);float v=dot(d,h)/det;
 if(v<0.||u+v>1.)return;float t=dot(ac,h)/det;
 if(t<=2.e-5||t>=best)return;float z=o.z+t*d.z;
 if(setupFull==0 && ((m==0&&z>0.)||(m==1&&z<0.)))return;
 best=t;normHit=normalize(cross(ab,ac));if(dot(normHit,d)>0.)normHit=-normHit;
 stress=raw>=0.?raw:((1.-u-v)*a.w+u*b.w+v*c.w);
}
void solvedHit(vec3 ro,vec3 rd,inout float best){
 if(solvedN==0)return;
 int n=solvedN,g=n/16,L=n/4,coarse=14,tile=coarse+12*g*g,verts=tile+12*L*L,cells=verts+6*(n+1)*(n+1);
 for(int m=0;m<2;m++){
  if(setupFull!=0 && m==0)continue;mat3 ori=m==0?solvedA:solvedB;vec3 ctr=m==0?vec3(-3.,0.,0.):filmB;
  vec3 o=transpose(ori)*(ro-ctr),d=transpose(ori)*rd;
  vec3 inv=1./vec3(d.x==0.?1.e-30:d.x,d.y==0.?1.e-30:d.y,d.z==0.?1.e-30:d.z);
  if(!meshBox(0,o,inv,best))continue;
  float before=best,stress=0.;vec3 normal=vec3(0.);
  for(int f=0;f<6;f++){
   if(!meshBox(2+2*f,o,inv,best))continue;
   for(int group=0;group<g*g;group++){
    if(!meshBox(coarse+2*(f*g*g+group),o,inv,best))continue;
    for(int block=0;block<16;block++){
     int a=(group/g)*4+block/4,b=(group%g)*4+block%4;
     if(!meshBox(tile+2*((f*L+a)*L+b),o,inv,best))continue;
     for(int localCell=0;localCell<16;localCell++){
      int u=a*4+localCell/4,v=b*4+localCell%4,idx=verts+(f*(n+1)+u)*(n+1)+v;
      vec4 p00=meshTex(idx),p01=meshTex(idx+1),p10=meshTex(idx+n+1),p11=meshTex(idx+n+2);
      vec3 val=meshTex(cells+(f*n+u)*n+v).xyz;
      if(val.z<.5){
       meshTriangle(p00,p01,p11,o,d,m,val.x,best,normal,stress);
       meshTriangle(p00,p10,p11,o,d,m,val.y,best,normal,stress);
      }else{
       meshTriangle(p00,p10,p01,o,d,m,val.x,best,normal,stress);
       meshTriangle(p01,p10,p11,o,d,m,val.y,best,normal,stress);
      }
     }
    }
   }
  }
  if(best<before){
   solidColor=esPalette(stress,solvedScale);
   solidNormal=normalize(ori*normal);
   solidU=vec4(1.,0.,0.,0.);
   solidOpacity=1.;solidNearest=true;probeHit=false;nearestRow=0;
  }
 }
}

