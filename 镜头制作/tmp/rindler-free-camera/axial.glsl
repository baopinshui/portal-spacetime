// For a camera on the axis there are no materials at radius < R between faces.
// Acceleration is constant once switched on. Work in time offsets from
// the axial generator to avoid loss of significance in repeated clock pairing.
uniform vec2 boostPair;
uniform float parity,initialGap,lowTime;
uniform int initialChart;
const float rA=25.3,rB=32.7,ratioB=33./25.;
float lapseAt(float s){
    float x=(s+.3)/.6;
    return 1.-s*mix(1./25.,1./33.,x*x*x*(10.+x*(-15.+6.*x)));
}
// Face area only. No constant-offset or small angle approximation.
// Integrate transverse advance and excess time w.r.t. axial light via
// the local Killing frequency. Both integrands are regular for sin < .65.
vec2 frontIntegrals(float s,float h2){
    float halfspan=(s+.3)*.5;
    vec2 v=vec2(0.);
    for(int i=0;i<6;i++){
        float N=lapseAt(halfspan*(1.+GLX[i])-.3);
        float mu=sqrt(1.-h2*N*N);
        v+=GLW[i]*N/mu*vec2(1.,1./(1.+mu));
    }
    return halfspan*v;
}
void upperCycles(inout int chart,inout vec3 q,inout vec3 v,inout float t,
                 inout float energy,inout float path,inout int hops){
    float gap=initialGap;
    if(chart==1&&v.z<-.84){
        float N=lapseAt(q.z);
        vec2 p=v.xy/N;
        float h2=dot(p,p);
        vec2 f=frontIntegrals(q.z,h2);
        float delta=gap+h2*f.y;
        vec2 a=q.xy+p*f.x;
        if(delta<lowTime&&dot(a,a)<3.99996){
            path+=q.z+.3;
            gap=delta;energy*=N/(rA/25.);
            q=cA+vec3(a.x,.3,-a.y);v.xz=p*vec2(1.,-1.)*(rA/25.);
            v.y=sqrt(1.-dot(v.xz,v.xz));chart=0;t=lowTime-gap;
        }
    }
    if(chart!=0||v.y<=0.)return;
    while(t>0.){
        float r=q.y-horizon;
        vec2 p=v.xz;
        float hh=dot(p,p),k=rB/r,h2=k*k*hh;
        if(h2>=.36)break;
        float mu=sqrt(1.-h2);
        float s=(rB-r)*(rB+r)/(r*(v.y+mu));
        vec2 x=q.xz-cA.xz+s*p;
        if(dot(x,x)>=3.99996)break;
        // log1p(x) via atanh preserves the time offset near zero.
        float d=(h2-hh)/((v.y+mu)*(1.+mu)),b=d/(2.+d);
        float delay=50.*b*(1.+b*b*(1./3.+b*b*(1./5.+b*b/7.)));
        float delta=(gap+delay)*ratioB;
        if(delta>=lowTime)break;
        vec2 w=p*(33./r);float w2=dot(w,w);
        vec2 f=frontIntegrals(.3,w2);
        delta+=w2*f.y;
        x+=w*f.x;
        if(delta>=lowTime||dot(x,x)>=3.99996)break;
        v.xz=-w*(rA/25.);
        v.y=sqrt(1.-dot(v.xz,v.xz));
        q=cA+vec3(-x.x,.3,-x.y);path+=s+.6;
        energy*=r/(ratioB*rA);
        gap=delta;t=lowTime-gap;hops++;
    }
}
// Before the switch both exterior and both planar face charts are
// unaccelerated. Combine complete trips within the unobstructed cylinder.
void restCycles(inout vec3 q,inout vec3 v,inout float t,inout float path,inout int hops){
    vec2 pos=q.xz-cA.xz;
    float c=4.-dot(pos,pos);
    if(c<=0.||q.y<cA.y+.29999||q.y>cB.y-.29999)return;
    float b=dot(pos,v.xz),a=dot(v.xz,v.xz);
    float root=sqrt(b*b+a*c);
    float span=b>=0.?c/(root+b):(root-b)/a;
    float num=floor(span*abs(v.y)*.125);
    if(num<1.)return;
    float lengthRay=num*8./abs(v.y),fl=mod(num,2.)==0.?1.:-1.;
    q.xz=cA.xz+fl*(pos+lengthRay*v.xz);v.xz*=fl;
    t-=lengthRay;path+=lengthRay;hops+=int(num);
}
void main(){
    float pane=uResolution.x/3.;
    int which=int(gl_FragCoord.x/pane);
    vec2 pp=vec2(gl_FragCoord.x-float(which)*pane,gl_FragCoord.y);
    vec2 uv=(2.*(pp+jitter)-vec2(pane,uResolution.y))/pane;
    vec3 up=vec3(0,1,0);
    vec3 center=which==0?up:(which==1?-up:forward);
    vec3 vtop=which==0?-forward:(which==1?forward:up);
    vec3 n=normalize(center+(uv.x*rightDir+uv.y*vtop)*uTanHalfFov);
    float g=boostPair.x,p=boostPair.y;
    float e0=1./(g+p);
    float onePlus=n.y<0.?dot(n.xz,n.xz)/(1.-n.y):1.+n.y;
    float energy=e0+p*onePlus,t=time5,dist=0.,error=0.;
    vec3 q=camera,v=vec3(parity*n.x,g*onePlus-e0,parity*n.z)/energy;
    int chart=initialChart,hops=0,used=0;
    if(chart==1)v=vec3(v.x,-v.z,-v.y);
    upperCycles(chart,q,v,t,energy,dist,hops);

