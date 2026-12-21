uniform vec4 filmState;
uniform vec3 filmOut,filmOutV;
uniform mat3 filmOutR;
uniform vec2 filmColorData;
float fieldTrans=1.;
vec3 fieldLight=vec3(0.);
bool probeHit=false;vec3 probeColor;
void sampleLayer(int chart,vec3 q,float ds){
 float h=uParams.z,a=uParams.y,r;
 if(chart==3){
    float co=cos(q.x/h),b=a-h*co;
    r=abs(co)/(h*b)*(.3*2./PI)*(.3-.3*2./PI);
 }else{
    float u=q.z/a,f=(u+1.)*.5;
    f=f*f*f*(10.+f*(-15.+6.*f));
    float fp=.9375*(1.-u*u)*(1.-u*u), fpp=-3.75*u*(1.-u*u);
    float x=-dot(q.xy,filmColorData);
    float d2phi=-3.*x*fpp-x*x*(fp*fp+f*fpp);
    r=abs(d2phi)/FACE_PEAK*pow(.3/a,2.);
 }
 float z=clamp(log(1.+30.*r)/log(3001.),0.,1.);
 vec3 color=clamp(1.5-abs(4.*z-vec3(3.,2.,1.)),0.,1.);
 float T=exp(-filmState.y*ds/h*(.055+2.8*z*z));
 fieldLight+=fieldTrans*(1.-T)*color;fieldTrans*=T;
}
void thinFlip(int m,inout vec3 q,inout vec3 v,inout float kt,inout float time,inout float scale){
 PM P;vec4 X=pmLocate(m,vec4(time,q),P),K=pmInverse(P,vec4(kt,v));
 int other=1-m;PM B=pmAt(other,X.x);
 vec3 Y=vec3(-X.y,X.z,0.),win=cross(P.w,X.yzw),wout=cross(B.w,Y);
 float conserved=(1.+dot(P.a,X.yzw))*K.x-dot(win,K.yzw);
 vec2 pt=vec2(-K.y,K.z);float E=conserved+dot(wout.xy,pt),N=1.+dot(B.a,Y);
 float den=(N-wout.z)*(N+wout.z),b=E*wout.z;
 float hi=max(abs(pt.x),abs(pt.y)),lo=min(abs(pt.x),abs(pt.y));
 float D=b*b+den*((abs(E)-N*hi)*(abs(E)+N*hi)-N*N*lo*lo);
 if(D<0.){vec4 back=P.F*vec4(K.xyz,-K.w);float l=length(back.yzw);v=back.yzw/l;kt=back.x/l;scale*=l;return;}
 float pn=(b-sign(K.w)*sqrt(D))/den;vec4 ray=B.F*vec4((E+wout.z*pn)/N,pt,pn);
 vec4 hit=B.z+B.F*vec4(0.,Y);q=hit.yzw;time=hit.x;float l=length(ray.yzw);v=ray.yzw/l;kt=ray.x/l;scale*=l;
}
void marker(vec3 ro,vec3 rd,float kt,inout float best){
 vec3 halfSize=vec3(.145);
 for(int m=0;m<2;m++){
    if((m==1&&filmState.w<-.22)||(m==0&&filmState.w>.22))continue;
    mat3 axes=m==0?mat3(1.):filmOutR;
    vec3 center=m==0?vec3(-2.2,0.,filmState.z):filmOut;
    vec3 vel=m==0?vec3(0.,0.,-1.44):filmOutV;
    vec3 p=transpose(axes)*(ro-center),d=transpose(axes)*(rd-vel*(kt*uInvC));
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
          probeColor=mix(probeColor,vec3(1.35,.75,.19),glint*.82);
       }
       probeHit=true;solidNearest=false;nearestRow=0;best=t;
    }
 }
}
