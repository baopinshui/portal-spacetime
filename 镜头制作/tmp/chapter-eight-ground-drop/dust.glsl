uniform sampler2D rail, tube;
const int JMAX=22;
const int M=32;
const float RA=10.204081632653061, RU=17.90408163265306, RL=10.50408163265306;
const float hr=.6;
int branch=-1;
vec3 matPoint, matNorm, matRay;
float matRead, matRatio;
vec2 slab(vec2 p,vec2 d,out vec2 side){
    vec2 inv=1./d;
    vec2 a=(-vec2(hr)-p)*inv,b=(vec2(hr)-p)*inv;
    vec2 l=min(a,b),r=max(a,b);
    side=l.x>l.y?vec2(-sign(d.x),0.):vec2(0.,-sign(d.y));
    return vec2(max(0.,max(l.x,l.y)),min(r.x,r.y));
}
void recordHit(int j,float layer,vec2 xy,vec3 normal,vec3 ray,float K,float r,float proper,float axialMomentum){
    branch=j;
    matPoint=vec3(xy.x,hr*(2.*layer-1.),xy.y);
    matNorm=normal;
    float gamma=K/r;
    float speed=axialMomentum/K;
    float u=1.-speed*ray.y;
    matRatio=gamma*u;
    matRay=vec3(ray.x/gamma,ray.y-speed,ray.z/gamma)/u;
    matRead=proper*.2;
}
vec4 tpl(int j,int i){return texelFetch(rail,ivec2(i,j),0);}
float fplane(vec4 info,vec2 xt){
    precise float base=xt.x+xt.y-38.09258493190037;
    precise float offset=info.x-info.y*xt.y;
    precise float hit=base-offset;
    return hit;
}
void falling(Leg leg,inout Hit hit){
    vec2 side;
    vec2 range=slab(leg.p.xz-cA.xz,leg.d.xz,side);
    range.y=min(range.y,hit.t);
    if(range.x>range.y||range.y<=0.)return;
    vec2 base=vec2(cosh(leg.time/RA),sinh(leg.time/RA));
    vec2 deriv=base*leg.d.y-base.yx;
    vec2 xt=leg.r*base+range.x*deriv;
    for(int j=0;j<JMAX;j++){
        vec4 bottom=tpl(j,0),top=tpl(j,M);
        float a=fplane(bottom,xt),b=fplane(top,xt);
        float layer=0.,len=range.x;
        vec3 normal=vec3(side.x,0.,side.y);
        if(a<0.){
            float df=(deriv.x+deriv.y)+deriv.y*bottom.y;
            if(df<=0.)continue;
            len-=a/df;normal=vec3(0.,-1.,0.);
        }else if(b>0.){
            float df=(deriv.x+deriv.y)+deriv.y*top.y;
            if(df>=0.)continue;
            len-=b/df;layer=1.;normal=vec3(0.,1.,0.);
        }else{
            int i=0;
            for(int k=16;k>0;k/=2)if(fplane(tpl(j,i+k),xt)>0.)i+=k;
            float x=fplane(tpl(j,i),xt),y=fplane(tpl(j,i+1),xt);
            layer=(float(i)+x/(x-y))/float(M);
        }
        if(len>=hit.t||len>range.y||len<=0.)continue;
        vec3 pt=atP(leg,len);
        float r=pt.y-horizon;
        if(r<RL||r>RU)continue;
        vec4 info=textureLod(rail,vec2((layer*float(M)+.5)/float(M+1),(float(j)+.5)/float(JMAX)),0.);
        float K=(RA+2.4+1.2*layer)*pow(1.784,float(j));
        float r0=j==0?K:RU;
        vec3 ray=vec3(leg.d.x*r/leg.r,(leg.r*leg.d.y-leg.b*len)/leg.r,leg.d.z*r/leg.r);
        float dp=j==0?(leg.r*base.y+len*deriv.y):(RU-r)*(RU+r)/(sqrt((K-r)*(K+r))+K*info.w);
        if(j==0&&dp<0.)continue;
        recordHit(j,layer,pt.xz-cA.xz,normal,ray,j==0?sqrt(r*r+dp*dp):K,r,info.z+dp,j==0?dp:sqrt((K-r)*(K+r)));
        hit=Hit(len,16,normal);
    }
}
