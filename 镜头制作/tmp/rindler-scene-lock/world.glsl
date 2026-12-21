// Exact exterior in the instantaneous Minkowski frame at the start of each leg.
// The next surface is found from the ray, never used to shorten a geodesic step.
const float horizon=-28.18;
const vec3 cA=vec3(-8.9,-3.18,0),cB=vec3(-8.9,4.82,0);
struct Leg{vec3 p,d;float r,b,time;bool acc;};
struct Hit{float t;int row;vec3 n;};
vec3 atP(Leg a,float s){
    vec3 q=a.p+a.d*s;
    if(a.acc){
        float dd=s*(2.*a.r*a.d.y-a.b*s);
        q.y=a.p.y+dd/(sqrt(a.r*a.r+dd)+a.r);
    }
    return q;
}
vec2 planes(Leg a,float y){
    if(!a.acc)return a.d.y==0.?vec2(FAR):vec2((y-a.p.y)/a.d.y,FAR);
    return quadraticRoots(-a.b,a.r*a.d.y,(a.p.y-y)*(a.r+y-horizon));
}
void arrive(Leg a,float s,out vec3 q,out vec3 d,out float t,inout float energy){
    q=atP(a,s);
    if(!a.acc){d=a.d;t=a.time-s;return;}
    float r=q.y-horizon;
    d=vec3(a.d.x*r,a.r*a.d.y-a.b*s,a.d.z*r)/a.r;
    t=a.time-25.*asinh(s/r);energy*=a.r/r;
}
void boxHit(Leg a,vec3 c,vec3 h,int row,inout Hit hit){
    // A horizontal slab is crossed at most twice. Only the first inward
    // crossing of each side of the vertical prism can be visible.
    vec2 r=(c.xz-a.p.xz),d=a.d.xz;
    vec2 slopes=mix(1./d,vec2(0.),equal(d,vec2(0.)));
    vec2 L=(r-h.xz)*slopes,H=(r+h.xz)*slopes;
    if(any(bvec2(d.x==0.&&abs(r.x)>h.x,d.y==0.&&abs(r.y)>h.z)))return;
    vec2 m=mix(min(L,H),vec2(-FAR),equal(d,vec2(0.)));
    vec2 M=mix(max(L,H),vec2(FAR),equal(d,vec2(0.)));
    float l=max(m.x,m.y),u=min(min(M.x,M.y),hit.t);
    if(l>u||u<=0.)return;
    if(l>0.&&l<hit.t&&abs(atP(a,l).y-c.y)<=h.y){
        hit=Hit(l,row,m.x>m.y?vec3(-sign(d.x),0.,0.):vec3(0.,0.,-sign(d.y)));return;
    }
    for(int side=-1;side<=1;side+=2){
        vec2 sol=planes(a,c.y+float(side)*h.y);
        for(int i=0;i<2;i++)if(sol[i]>0.&&sol[i]>=l&&sol[i]<=u&&sol[i]<hit.t)
           hit=Hit(sol[i],row,vec3(0.,float(side),0.));
    }
}
int invalid=0;
void roundHit(Leg a,vec3 c,float disk,float radius,int row,inout Hit hit){
    // Sphere is a zero-radius disk dilation. Restrict in transverse coordinates.
    vec2 rel=a.p.xz-c.xz;
    float R=disk+radius;
    vec2 sol=quadraticRoots(a.b,dot(rel,a.d.xz),dot(rel,rel)-R*R);
    float l=max(0.,sol.x),u=min(sol.y,hit.t);
    if(l>u||l>=hit.t||u<=0.)return;
    // Distance to a tangent plane of this convex solid bounds the travel
    // from below. The exact vertical second derivative is -rho0^2/rho^3.
    float bend=a.acc?a.r*a.r/(24.68*24.68*24.68):0.;
    for(int j=0;j<36;j++){
        vec3 pos=atP(a,l),q=pos-c;
        float r=length(q.xz);
        if(r<=disk)q.xz=vec2(0.);
        else q.xz*=1.-disk/r;
        float len=length(q),gap=len-radius;
        vec3 n=q/len;
        float vy=a.acc?(a.r*a.d.y-a.b*l)/(pos.y-horizon):a.d.y;
        float dn=dot(n.xz,a.d.xz)+n.y*vy;
        if(gap<=.000006&&dn<=0.){
            if(l<hit.t)hit=Hit(l,row,n);
            return;
        }
        float k=bend*max(n.y,0.);
        if(dn>=0.&&k==0.)return;
        float stepLen;
        if(dn>=0.)stepLen=(dn+sqrt(dn*dn+2.*k*max(gap,0.)))/k;
        else stepLen=2.*gap/(sqrt(dn*dn+2.*k*gap)-dn);
        l+=stepLen;
        if(l>u||l>=hit.t)return;
    }
    invalid=1;
}
void plate(Leg a,int row,inout Hit hit){
    vec3 c=obj(row,0).yzw,h=obj(row,5).xyz;
    float side=row==12?-1.:1.;
    Hit test=Hit(hit.t,-1,vec3(0));
    boxHit(a,c,vec3(h.x,h.z,h.y),row,test);
    if(test.row<0)return;
    boxHit(a,c,vec3(h.x,.24*h.z,h.y),row,hit);
    int n=row==12?3:10;
    for(int j=0;j<2*n;j++){
        float sig=j<n?-1.:1.;
        int index=(row==12?0:3)+j%n;
        vec4 bar=obj(14,index)*2.;
        vec2 axis=obj(15,index).xy;
        mat2 m=mat2(axis.x*sig,axis.y*side,-axis.y*sig,axis.x*side);
        Leg b=a;
        b.p.xz=(a.p.xz-c.xz-bar.xy*vec2(sig,side))*m;b.d.xz=a.d.xz*m;
        Hit glyph=Hit(hit.t,-1,vec3(0));
        boxHit(b,vec3(0.,c.y-side*sig*h.z*.62,0.),vec3(bar.z,.38*h.z,bar.w),row,glyph);
        if(glyph.row>=0){hit=glyph;hit.n.xz=m*hit.n.xz;}
    }
}
Hit exterior(Leg a,float end){
    Hit h=Hit(end,-1,vec3(0));
    vec2 g=planes(a,-3.5);
    for(int i=0;i<2;i++)if(g[i]>0.&&g[i]<h.t)h=Hit(g[i],0,vec3(0.,1.,0.));
    for(int i=1;i<5;i++)boxHit(a,obj(i,0).yzw,obj(i,5).xyz,i,h);
    for(int i=5;i<12;i++)roundHit(a,obj(i,0).yzw,0.,obj(i,5).x,i,h);
    plate(a,12,h);plate(a,13,h);
    roundHit(a,cA,uParams.x,uParams.y,14,h);roundHit(a,cB,uParams.x,uParams.y,15,h);
    return h;
}
vec3 localFrame(int row,vec3 v){
    return v*mat3(obj(row,2).yzw,obj(row,3).yzw,obj(row,4).yzw);
}
vec3 surface(Hit hit,vec3 p,vec3 d,float time,float distance){
    nearestRow=hit.row;
    nearestPosition=localFrame(hit.row,p-obj(hit.row,0).yzw);
    nearestDirection=localFrame(hit.row,d);
    nearestNormal=localFrame(hit.row,hit.n);
    nearestReading=time*.2*(time>0.?(p.y-horizon)/25.:1.);
    vec3 c;
    shadeObjectHit(distance,hit.t,c);
    return c;
}
