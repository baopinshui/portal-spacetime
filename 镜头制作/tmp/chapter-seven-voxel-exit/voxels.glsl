uniform vec3 fractureState; // fraction of stress colour, debris enabled, retained peak weight
vec3 stressPaint(vec3 checker,vec3 n,vec3 material,float side,float memory){
 float current=1.-smoothstep(0.,.15,side);
 float retained=memory*fractureState.z;
 float level=max(current,retained);
 vec3 key=esPalette(level,1.);
 float shade=.72+.26*max(0.,dot(n,normalize(vec3(-.35,.72,.55))));
 // Keep the material checks legible under the illustrative stress field.
 vec3 face=abs(n);vec2 uv=face.x>.5?material.yz:face.y>.5?material.xz:material.xy;
 float check=mod(floor((uv.x+.145)/.0725)+floor((uv.y+.145)/.0725),2.);
 vec3 target=key*mix(shade*(.86+.14*check),1.,smoothstep(.88,1.,level)*.74);
 vec3 radiance=-log(1.-.94*pow(target,vec3(2.2)))/uExposure;
 return mix(checker,radiance,fractureState.x);
}
void pieces(vec3 ro,vec3 rd,float kt,inout float best){
 mat3 ax=filmOutR;vec3 p=transpose(ax)*(ro-filmOut),d=transpose(ax)*(rd-filmOutV*(kt*uInvC));
 vec3 inv=vec3(1.)/vec3(d.x==0.?1.e-30:d.x,d.y==0.?1.e-30:d.y,d.z==0.?1.e-30:d.z);
 int node=0;vec3 finalN=vec3(0.),material=vec3(0.);float side=0.,memory=0.;
 for(int visit=0;visit<1023;visit++){
   if(node>=1023)break;
   int row=9+node/6,col=3*(node%6);
   vec4 lo=obj(row,col),hi=obj(row,col+1);
   vec3 t0=(lo.xyz-p)*inv,t1=(hi.xyz-p)*inv;
   vec3 tl=min(t0,t1),th=max(t0,t1);
   float enter=max(tl.x,max(tl.y,tl.z)),leave=min(th.x,min(th.y,th.z));
   if(leave<max(enter,2.e-5)||enter>=best){node=int(lo.w);continue;}
   if(hi.w<0.){node++;continue;}
   vec3 center=.5*(lo.xyz+hi.xyz),hs=.5*(hi.xyz-lo.xyz);
   vec2 roots;vec3 nearN,farN;
   if(bodySlab(p-center,d,hs,roots,nearN,farN)){
     for(int j=0;j<2;j++){
       float hit=roots[j];if(hit<=2.e-5||hit>=best)continue;
       float plane=dot(ro+hit*rd-filmB,filmR[2]);if(plane<0.)continue;
       vec4 ref=obj(row,col+2);
       material=ref.xyz+p+hit*d-center;finalN=j==0?nearN:farN;
       side=plane;memory=ref.w;best=hit;
     }
   }
   node++;
 }
 if(dot(finalN,finalN)>.5){
   vec3 paint=boxChecker(material,finalN,vec3(.145),vec3(.2,.58,.94),max(.0002,best*uTanHalfFov/uResolution.x));
   probeColor=stressPaint(shadeLit(paint,finalN,unit(d),best,.65,unit(vec3(-.45,.9,.35))),finalN,material,side,memory);
   probeHit=true;solidNearest=false;nearestRow=0;
 }
}
void marker(vec3 ro,vec3 rd,float kt,inout float best){
 vec3 halfSize=vec3(.145);
 for(int m=0;m<2;m++){
    if((m==1&&filmState.w<-.22)||(m==0&&filmState.w>.22))continue;
    if(m==1&&fractureState.y>.5){pieces(ro,rd,kt,best);continue;}
    mat3 ax=m==0?mat3(1.):filmOutR;
    vec3 center=m==0?vec3(-2.2,0.,filmState.z):filmOut;
    vec3 vel=m==0?vec3(0.,0.,-1.44):filmOutV;
    vec3 p=transpose(ax)*(ro-center),d=transpose(ax)*(rd-vel*(kt*uInvC));
    vec2 roots;vec3 nearN,farN;if(!bodySlab(p,d,halfSize,roots,nearN,farN))continue;
    for(int j=0;j<2;j++){
       float t=roots[j];if(t<=2.e-5||t>=best)continue;
       vec3 world=ro+t*rd;
       float side=m==0?world.z:dot(world-filmB,filmR[2]);
       if(side<0.)continue;
       vec3 n=j==0?nearN:farN,hit=p+t*d;
       vec3 paint=boxChecker(hit,n,halfSize,vec3(.2,.58,.94),max(.0002,t*uTanHalfFov/uResolution.x));
       probeColor=shadeLit(paint,n,unit(d),t,.65,unit(vec3(-.45,.9,.35)));
       if(abs(filmState.w)<.24){
          float glint=1.-smoothstep(.004,.020,side);
          probeColor=mix(probeColor,vec3(1.35,.75,.19),glint*.82*(1.-fractureState.x));
       }
       probeColor=stressPaint(probeColor,n,hit,side,0.);
       probeHit=true;solidNearest=false;nearestRow=0;best=t;
    }
 }
}
