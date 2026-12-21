// Static markers in metres, in the coordinates of each exterior.
V72D bool ball(V p,V d,V center,float radius,float &best,V &n){
    p=add(p,mul(center,-1.f));
    float b=dot3(p,d);
    V w=add(p,mul(d,-b));
    float h=radius*radius-dot3(w,w);
    if(h<=0)return false;
    float t=-b-sqrtf(h);
    if(t<=0||t>best)return false;
    best=t;n=unit(add(p,mul(d,t)));return true;
}
V72D float check(float x,float y,float w){
    float c=2.f*frac(.5f*(floorf(x)+floorf(y)));
    return .5f+(c-.5f)*(1.f-smooth(.05f,.54f,w));
}
__device__ __noinline__ bool objects(int sheet,V p,V d,float limit,float path,float pixel,V &out,bool far){
    float t=limit;
    int id=0;
    V n={};
    if(d.y<0.f&&p.y>-2.48f){
        float s=(-2.48f-p.y)/d.y;
        if(s<t){t=s;id=1;n=v(0,1,0);}
    }
    if(sheet){
        if(far){
            if(ball(p,d,v(.01f,-.22f,-2.88f),.77f,t,n))id=2;
            if(ball(p,d,v(-1.38f,-.53f,-3.58f),.31f,t,n))id=3;
            if(box(add(p,v(-1.67f,.57f,3.36f)),d,v(.41f,1.91f,.4f),t,n))id=4;
        }
    }else{
        if(p.x+limit*fmaxf(d.x,0.f)>2.34f&&p.y+limit*fminf(d.y,0.f)<.63f)
            if(box(add(p,v(-2.78f,.94f,.63f)),d,v(.39f,1.54f,.39f),t,n))id=5;
    }
    if(!id)return false;
    V q=add(p,mul(d,t)),albedo={};
    float fp=fmaxf(.001f,(path+t)*pixel);
    float gloss=.7f;
    if(id==1){
        float den=sheet?1.52f:1.32f;
        float u=q.x*den+.5f,w=q.z*den;
        float width=fp*den/fmaxf(.012f,fabsf(d.y));
        float f=check(u,w,width);
        albedo=sheet?mix(v(.18f,.045f,.029f),v(.64f,.16f,.048f),f):
                      mix(v(.007f,.097f,.15f),v(.012f,.276f,.343f),f);
        float marks=1.f-smooth(.006f,.006f+fp*den,fminf(nearest(u),nearest(w)));
        albedo=mix(albedo,sheet?v(.85f,.44f,.175f):v(.16f,.52f,.58f),.45f*marks*(1.f-smooth(.025f,.52f,width)));
    }else if(id==2){
        float c=check(10*atan2f(n.z,n.x)/3.14159265f,10*asinf(n.y)/3.14159265f,fp*6.f);
        albedo=mix(v(.36f,.081f,.037f),v(1.05f,.434f,.19f),c);gloss=.175f;
    }else if(id==3){albedo=v(.78f,.092f,.38f);gloss=.11f;}
    else{
        float c=check(3.7f*(q.x+q.z),3.7f*q.y,fp*3.7f);
        albedo=id==4?mix(v(.16f,.096f,.336f),v(.49f,.363f,.77f),c):
                      mix(v(.03f,.25f,.14f),v(.151f,.59f,.348f),c);
    }
    out=lit(albedo,n,d,gloss);
    return true;
}
#undef V72D
}
__device__ __forceinline__ float3 v72sky(int s,float3 d){return v72paint::sky(s,v72paint::world(s,d));}
__device__ __forceinline__ bool v72scene(int s,float3 p,float3 d,float l,float path,float px,float3 &c){
    return v72paint::objects(s,p,d,l,path,px,c,true);
}
__device__ __forceinline__ bool v72near(int s,float3 p,float3 d,float l,float path,float px,float3 &c,float*){
    if(p.y-l>-2.48f && (s||p.x+l<2.39f||p.y-l>.60f||p.z-l>-.24f||p.z+l<-1.02f))return false;
    return v72paint::objects(s,p,d,l,path,px,c,false);
}
