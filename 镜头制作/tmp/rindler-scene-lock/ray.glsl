// Front / back face and rounded rim conventions of v3.3, zero twist.
vec3 toCommon(int m,vec3 x){
    // A basis=(+X,-Z,+Y); B basis=(+X,+Z,-Y) and its common tangent flips X.
    return (m==0?1.:-1.)*vec3(x.x,-x.z,x.y);
}
vec3 toWorld(int m,vec3 v){return (m==0?1.:-1.)*vec3(v.x,v.z,-v.y);}
void enter(int m,inout vec3 q,inout vec3 v,inout float t,out int chart){
    vec3 x=toCommon(m,q-(m==0?cA:cB));v=toCommon(m,v);
    float kap=kappa(m),L=uParams.y,r=length(x.xy);
    if(m==1&&t>0.)t*=33./25.;
    if(r<=uParams.x){
        float sig=sign(x.z);chart=sig>0.?1:2;
        q=vec3(x.xy,kap*L);v.z*=kap*sig;
    }else{
        float phi=atan(x.y,x.x),beta=atan(x.z,r-uParams.x);
        vec3 er=vec3(x.xy/r,0.),ef=vec3(-er.y,er.x,0.);
        vec3 no=cos(beta)*er+vec3(0.,0.,sin(beta)),eb=-sin(beta)*er+vec3(0.,0.,cos(beta));
        q=vec3(kap*L,beta,phi);v=vec3(kap*dot(v,no),dot(v,eb),dot(v,ef));chart=3;
    }
}
void leave(inout vec3 q,inout vec3 v,inout float t,inout int chart){
    float kap=sign(chart==3?q.x:q.z),B=uParams.y;
    int m=kap>0.?1:0;
    vec3 x,w;
    if(chart==3){
        float cb=cos(q.y),sb=sin(q.y),cp=cos(q.z),sp=sin(q.z);
        vec3 er=vec3(cp,sp,0.),ef=vec3(-sp,cp,0.),no=cb*er+vec3(0.,0.,sb),eb=-sb*er+vec3(0.,0.,cb);
        x=(uParams.x+B*cb)*er+vec3(0.,0.,B*sb);w=kap*v.x*no+v.y*eb+v.z*ef;
    }else{
        float sig=chart==1?1.:-1.;x=vec3(q.xy,sig*B);w=vec3(v.xy,kap*sig*v.z);
    }
    q=toWorld(m,x)+(m==0?cA:cB);v=toWorld(m,w);
    if(m==1&&t>0.)t*=25./33.;
    chart=0;
}
void main(){
    vec2 uv=(2.*(gl_FragCoord.xy+jitter)-uResolution)/uResolution.x;
    vec3 q=camera,v=normalize(forward+(uv.x*rightDir+uv.y*upDir)*uTanHalfFov);
    float energy=1.,t=time5,dist=0.,error=0.;
    int chart=0,hops=0,used=0;
    vec3 c=vec3(0.);
    bool done=false;
    while(used<budget){
        used++;
        if(chart==0){
            Leg leg=Leg(q,v,q.y-horizon,dot(v.xz,v.xz),t,t>0.);
            float rapid=t/25.,cut=FAR;
            if(leg.acc){
                float th=tanh(rapid);
                cut=leg.r*th/(1.-v.y*th);
            }
            Hit hit=exterior(leg,cut);
            if(hit.row<0){
                if(!leg.acc){c=sky(v);done=true;break;}
                arrive(leg,cut,q,v,t,energy);
                t=0.;v=normalize(v);dist+=cut;
                continue;
            }
            arrive(leg,hit.t,q,v,t,energy);
            v=normalize(v);
            if(hit.row<14){c=surface(hit,q,v,t,dist);done=true;break;}
            dist+=hit.t;
            enter(hit.row-14,q,v,t,chart);hops++;
        }else{
            bool rim=chart==3;
            int si=rim?0:2;
            if(abs(q[si])>=uParams.y-1.e-6&&q[si]*v[si]>0.){
                leave(q,v,t,chart);continue;
            }
            if(rim&&abs(q.y)>=HALFPI-1.e-6&&q.y*v.y>0.){rimToFace(chart,q,v,sign(q.y));continue;}
            if(!rim&&length(q.xy)>=uParams.x-2.e-6&&dot(q.xy,v.xy)>0.){faceToRim(chart,q,v);continue;}
            forceOn=t>0.;
            vec4 z=vec4(t,q),frame=vec4(-1.,v),Z,F,K;float ds;int count;
            PG G=pgMetric(0,chart,z);
            pgMotionTransit(0,chart,z,frame,G,pgCoord(G,frame),energy,budget-used+1,false,Z,F,K,ds,count);
            used+=count-1;
            float speed=length(F.yzw);
            float ratio=G.N/pgMetric(0,chart,Z).N;
            error=max(error,abs(speed-ratio));
            // Within a stationary interval N*frequency is a Killing invariant.
            // It ends at the acceleration step; the tetrad frequency then continues.
            energy*=ratio;
            q=Z.yzw;t=Z.x;v=F.yzw/speed;dist+=ds;
            if(!finite3(q)||!finite3(v)||!finite1(t)){invalid=2;break;}
        }
    }
    if(!done&&invalid==0)invalid=3;
    float D=1./energy;
    if(done){
        c=shiftRGB(c,D)*(D*D*D);
        c=displayCurve(pow(1.-exp(-c*uExposure),vec3(1./2.2)));
        if(!finite3(c)||!finite1(D)||!(D>0.))invalid=4;
    }
    stats=vec4(float(invalid),float(hops),error,D);
    frag=vec4(c,1.);
}
