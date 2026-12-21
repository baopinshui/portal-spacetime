// Visible scaleScene fixtures from portal_realtime_v3_3.html, in metres.
// Positions are relative to the mouth centre in the solver's Cartesian chart.
// A ray crossing A with decreasing Z reaches sheet B at negative chart Z.
// The two mouths are equally large. Only B's floor spacing, height and origin
// reproduce the angular size of the scenery in the half-size reference view.
// The plate bottom clears the .30 m rim by .03 m.
#define LABEL_Y 2.83f
namespace v72paint {
using V = float3;
#define V72D __device__ __forceinline__
V72D V v(float x,float y,float z){return make_float3(x,y,z);}
V72D V mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);}
V72D V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
V72D V mix(V a,V b,float f){return add(mul(a,1.f-f),mul(b,f));}
V72D float dot3(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V72D V unit(V a){float d=dot3(a,a);return d>0.f?mul(a,rsqrtf(d)):v(0,0,0);}
V72D V world(int sheet,V p){return sheet?v(-p.x,p.y,-p.z):p;}
V72D float frac(float x){return x-floorf(x);}
V72D float nearest(float x){return fabsf(frac(x+.5f)-.5f);}
V72D float smooth(float lo,float hi,float x){
    float q=fminf(1.f,fmaxf(0.f,(x-lo)/(hi-lo)));
    return q*q*(3.f-2.f*q);
}
V72D V sun(){return unit(v(-.4f,.85f,.3f));}
V72D float channel(float c){
    float x=powf(1.f-expf(-1.5f*fmaxf(0.f,c)),1.f/2.2f);
    return x+x*(1.f-x)*(.425f+x*(.441f-.510f*x));
}
V72D float sat(float x){return fmaxf(0.f,fminf(1.f,x));}
V72D V display(V a){
    V c=v(channel(a.x),channel(a.y),channel(a.z));
    float f=.1f*dot3(c,v(.2126f,.7152f,.0722f));
    return v(sat(1.1f*c.x-f),sat(1.1f*c.y-f),sat(1.1f*c.z-f));
}
// v3.3 three-band display model (645, 510, 440 nm). Only the RGB
// reconstruction has a spectral range. D itself has no artificial bounds.
V72D V wavelength(float w){
    V c;
    if(w<=380.f)c=v(1.f,0.f,1.f);
    else if(w<440.f)c=v((440.f-w)/60.f,0.f,1.f);
    else if(w<490.f)c=v(0.f,(w-440.f)/50.f,1.f);
    else if(w<510.f)c=v(0.f,1.f,(510.f-w)/20.f);
    else if(w<580.f)c=v((w-510.f)/70.f,1.f,0.f);
    else if(w<645.f)c=v(1.f,(645.f-w)/65.f,0.f);
    else c=v(1.f,0.f,0.f);
    float l=w<420.f?.3f+.7f*(w-380.f)/40.f:
            (w<645.f?1.f:(w<750.f?.3f+.7f*(750.f-w)/105.f:.3f));
    return mul(c,l*rsqrtf(c.x*c.x+2.25f*c.y*c.y+.36f*c.z*c.z)*(.1f*(c.x+c.y+c.z)+.9f));
}
V72D V radiance(V c,float D){
    V r=wavelength(fmaxf(453.f,645.f/D)),g=wavelength(fmaxf(416.f,510.f/D)),
      b=wavelength(fmaxf(380.f,440.f/D));
    V s=add(add(mul(r,c.x),mul(g,1.5f*c.y)),mul(b,.6f*c.z));
    V w=v(.3f,.6f,.1f);
    return mul(s,(D*D*D)*dot3(c,w)/fmaxf(dot3(s,w),.001f));
}
V72D V lit(V base,V n,V d,float rough){
    V s=sun(),h=unit(add(s,mul(d,-1.f)));
    float I=.25f+.75f*fmaxf(0.f,dot3(n,s));
    float a=powf(fmaxf(0.f,dot3(n,h)),90.f-82.f*rough)*(1.f-rough)*.9f;
    return add(mul(base,I),v(a,a,a));
}
V72D float hash(V d){
    V p=v(frac(floorf(d.x*430.f)*.1031f),frac(floorf(d.y*430.f)*.1031f),
          frac(floorf(d.z*430.f)*.1031f));
    float a=dot3(p,v(p.y+33.33f,p.z+33.33f,p.x+33.33f));
    return frac(((p.x+a)+(p.y+a))*(p.z+a));
}
// Choose incident colours at the source, before any spectral shift.
V72D V sky(int sheet,V d){
    V horizon=sheet?v(.61f,.255f,.115f):v(.155f,.295f,.455f);
    V zenith=sheet?v(.105f,.019f,.050f):v(.010f,.023f,.067f);
    V c=mix(horizon,zenith,powf(sat(.5f*d.y+.5f),.65f));
    float bright=powf(fmaxf(dot3(d,sun()),0.f),600.f);
    c=add(c,mul(v(1.f,.71f,.36f),.8f*bright));
    if(d.y>0.f && hash(d)>=.9991f)c=add(c,mul(v(.75f,.85f,1.f),smooth(0.f,.25f,d.y)));
    const float scale=3.8197186342f;
    float a=nearest(scale*atan2f(d.z,d.x)),b=nearest(scale*asinf(fmaxf(-1.f,fminf(1.f,d.y))));
    V lines=sheet?v(1.f,.68f,.43f):v(.5f,.8f,1.f);
    return add(c,mul(lines,.043f*(1.f-smooth(.009f,.017f,fminf(a,b)))));
}
V72D V floorColor(int sheet,V h,float footprint){
    float invcell=sheet?.5f:1.f;
    float x=(sheet?2.65f:-1.85f)+h.x*invcell,z=h.z*invcell,fp=footprint*invcell;
    // Preserve the quadrant changes and axis markings as orientation cues.
    V q;
    if(sheet)q=x>=0.f?(z>=0.f?v(.98f,.205f,.078f):v(.84f,.065f,.15f))
                     :(z>=0.f?v(1.f,.50f,.076f):v(.98f,.305f,.045f));
    else q=x>=0.f?(z>=0.f?v(.035f,.40f,.92f):v(.105f,.19f,.79f))
                  :(z>=0.f?v(.02f,.71f,.48f):v(.012f,.48f,.82f));
    float check=2.f*frac(.5f*(floorf(x)+floorf(z)));
    check+=(.5f-check)*smooth(.12f,.6f,fp);
    float line=1.f-smooth(.012f,.012f+fp,fminf(nearest(x),nearest(z)));
    V c=mix(mul(q,.20f+.32f*check),mul(q,.8f),.65f*line);
    float axis=1.f-smooth(.025f,.025f+fp,fminf(fabsf(x),fabsf(z)));
    return mix(c,v(.8f,.8f,.8f),.75f*axis);
}
// Rectangular plate and raised front/back letter strokes. A stroke consists
// of an oriented closed box. No sphere tracing or sampling in the ray loop.
struct Stroke {float ax,ay,bx,by;};
__device__ __constant__ Stroke letters[13]={
    {-.62f,-.72f,0,.72f},{0,.72f,.62f,-.72f},{-.35f,-.08f,.35f,-.08f},
    {-.55f,-.72f,-.55f,.72f},{-.55f,.72f,.34f,.72f},{-.55f,0,.34f,0},
    {-.55f,-.72f,.34f,-.72f},{.48f,.60f,.48f,.12f},{.48f,-.12f,.48f,-.60f},
    {.48f,.12f,.34f,0},{.48f,.60f,.34f,.72f},{.48f,-.60f,.34f,-.72f},{.34f,0,.48f,-.12f}
};
V72D bool slab(float p,float d,float h,int axis,float &lo,float &hi,int &ln,int &hn){
    if(d==0.f)return fabsf(p)<=h;
    float a=(-copysignf(h,d)-p)/d,b=(copysignf(h,d)-p)/d;
    if(a>lo){lo=a;ln=d>0.f?-axis:axis;}
    if(b<hi){hi=b;hn=d>0.f?axis:-axis;}
    return hi>=lo;
}
V72D bool box(V p,V d,V h,float &best,V &n){
    float lo=-1.e30f,hi=1.e30f;int ln=0,hn=0;
    if(!slab(p.x,d.x,h.x,1,lo,hi,ln,hn) || !slab(p.y,d.y,h.y,2,lo,hi,ln,hn) ||
       !slab(p.z,d.z,h.z,3,lo,hi,ln,hn) || hi<=0.f)return false;
    float t=lo>0.f?lo:hi;
    if(t>best)return false;
    int k=lo>0.f?ln:hn;
    n=v((k==1)-(k==-1),(k==2)-(k==-2),(k==3)-(k==-3));
    best=t;return true;
}
__device__ __noinline__ int label(int sheet,V p,V d,float &best,V &normal){
    p.y-=LABEL_Y;
    float lo=-1.e30f,hi=best;int ln=0,hn=0;
    if(!slab(p.x,d.x,.38f,1,lo,hi,ln,hn) || !slab(p.y,d.y,.50f,2,lo,hi,ln,hn) ||
       !slab(p.z,d.z,.10f,3,lo,hi,ln,hn) || hi<=0.f)return 0;
    int tag=box(p,d,v(.38f,.50f,.024f),best,normal)?2:0;
    const int a=sheet?3:0,b=sheet?13:3;
    for(int side=-1;side<=1;side+=2){
        float z=.062f*side,nearZ=0.f,farZ=best;
        if(!slab(p.z-z,d.z,.038f,3,nearZ,farZ,ln,hn) || farZ<=0.f)continue;
        for(int i=a;i<b;++i){
            Stroke s=letters[i];
            float dx=(s.bx-s.ax)*.38f*side,dy=(s.by-s.ay)*.5f;
            float len=sqrtf(dx*dx+dy*dy),c=dx/len,t=dy/len;
            float x=p.x-(s.ax+s.bx)*.19f*side,y=p.y-(s.ay+s.by)*.25f;
            V q=v(c*x+t*y,c*y-t*x,p.z-z),r=v(c*d.x+t*d.y,c*d.y-t*d.x,d.z),n;
            if(box(q,r,v(.5f*len+.038f,.038f,.038f),best,n)){
                normal=v(c*n.x-t*n.y,t*n.x+c*n.y,n.z);
                tag=side>0?3:4;
            }
        }
    }
    return tag;
}
V72D bool sphere(V p,V d,float x,float &best,V &n){
    p.x-=x;
    float b=dot3(p,d);
    // Form the perpendicular miss vector to avoid cancellation near a limb.
    V perp=add(p,mul(d,-b));
    float sq=.19f*.19f-dot3(perp,perp);
    if(sq<0.f)return false;
    float h=sqrtf(sq),t=-b-h;
    if(t<=0.f)t=-b+h;
    if(t<=0.f || t>best)return false;
    n=unit(add(p,mul(d,t)));best=t;return true;
}
// Mask bits: 1 for floor, 2 for either side marker, 4 for label.
__device__ __noinline__ bool intersect(int sheet,V p,V d,float limit,float path,float pixel,
                                      V &rgb,int mask,float *distance){
    p=world(sheet,p);d=world(sheet,d);
    float t=limit;
    int kind=0;
    V normal=v(0,0,0);
    if((mask&1) && d.y!=0.f){
        float h=((sheet?-4.9f:-2.45f)-p.y)/d.y;
        if(h>0.f && h<=t){
            t=h;kind=1;normal.y=-copysignf(1.f,d.y);
        }
    }
    if(mask&2){
        if(sphere(p,d,2.53f,t,normal))kind=5;
        if(sphere(p,d,-2.53f,t,normal))kind=5;
    }
    if(mask&4){
        int code=label(sheet,p,d,t,normal);
        if(code)kind=code;
    }
    if(!kind)return false;
    V pink=v(232.f/255.f,78.f/255.f,84.f/255.f);
    V gold=v(1.f,.52f,.035f),blue=v(.025f,.46f,1.f);
    V base=kind==3?gold:(kind==4?blue:pink);
    float fp=fmaxf(.001f,(path+t)*pixel);
    if(kind==1)base=floorColor(sheet,add(p,mul(d,t)),fp);
    if(kind==5){
        float e=fminf(.08f,fmaxf(.002f,fp/.19f));
        base=mix(pink,normal.z>=0.f?gold:blue,smooth(.34f-e,.34f+e,fabsf(normal.z)));
    }
    if(distance)*distance=t;
    rgb=lit(base,normal,d,kind==5?.24f:.65f);
    return true;
}
#undef V72D
}
// d is normalized. path and limit are in metres. pixel=tan(half horizontal FOV)/W.
__device__ __forceinline__ float3 v72sky(int sheet,float3 d){
    return v72paint::sky(sheet,v72paint::world(sheet,d));
}
__device__ __forceinline__ bool v72scene(int sheet,float3 p,float3 d,float limit,float path,
                                         float pixel,float3 &rgb){
    return v72paint::intersect(sheet,p,d,limit,path,pixel,rgb,7,nullptr);
}
__device__ __forceinline__ bool v72near(int sheet,float3 p,float3 d,float limit,float path,
                                        float pixel,float3 &rgb,float *distance){
    // Swept segment box in the solver's coordinates. The two fixtures are
    // symmetric under the change to B's rendering frame.
    float mid=.5f*limit;
    float x=fabsf(p.x+mid*d.x),y=p.y+mid*d.y,z=fabsf(p.z+mid*d.z);
    float hy=mid*fabsf(d.y);
    int mask=fabsf(y+(sheet?4.9f:2.45f))<=hy+1.e-6f;
    if(z<=.190001f+mid*fabsf(d.z)){
        if(fabsf(y)<=.190001f+hy && fabsf(x-2.53f)<=.190001f+mid*fabsf(d.x))mask|=2;
        if(fabsf(y-LABEL_Y)<=.500001f+hy && x<=.380001f+mid*fabsf(d.x))mask|=4;
    }
    return mask && v72paint::intersect(sheet,p,d,limit,path,pixel,rgb,mask,distance);
}

