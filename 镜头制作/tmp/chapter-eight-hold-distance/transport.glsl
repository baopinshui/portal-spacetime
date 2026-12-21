uniform float seconds;
void main(){
    vec2 uv=(2.*(gl_FragCoord.xy+jitter)-uResolution)/uResolution.x;
    vec3 q=camera,v=normalize(forward+(uv.x*rightDir+uv.y*upDir)*uTanHalfFov);
    float t=0.,dist=0.,error=0.,D=1.;
    int chart=0,hops=0,used=0,skip=-1;
    vec3 color=vec3(0.);
    bool done=false;
    forceOn=false;
    while(used<budget){
        used++;
        if(chart==0){
            Leg leg=Leg(q,v,0.,dot(v.xz,v.xz),0.,false);
            Hit hit=exterior(leg,skip,dist);
            if(hit.row<0){color=sky(v);done=true;break;}
            if(hit.row==16){D=(1.+beta*bodyD.z)/sqrt(1.-beta*beta);color=blockColor(dist,hit);done=true;break;}
            q+=hit.t*v;
            if(hit.row<14){color=surface(hit,q,v,seconds,dist);done=true;break;}
            dist+=hit.t;
            int m=hit.row-14;
            hops++;
            if(uParams.y==0.){
                vec3 p=toCommon(m,q-(m==0?cA:cB)),d=toCommon(m,v);
                skip=1-m;
                q=toWorld(skip,vec3(p.xy,0.))+(m==0?cB:cA);
                v=toWorld(skip,vec3(d.xy,-d.z));
            }else enter(m,q,v,t,chart);
        }else{
            bool rim=chart==3;int si=rim?0:2;
            if(abs(q[si])>=uParams.y*(1.-1.e-6)&&q[si]*v[si]>0.){
                skip=q[si]>0.?1:0;
                leave(q,v,t,chart);v=normalize(v);continue;
            }
            if(rim&&abs(q.y)>=HALFPI-1.e-6&&q.y*v.y>0.){
                // At this seam r=R exactly. Work in radial and tangential
                // components so near-tangent chords keep their orientation.
                float sig=sign(q.y),vr=-sig*v.y,vt=v.z;
                float chord=(-2.*uParams.x*vr)/(vr*vr+vt*vt);
                float across=v.x==0.?FAR:(sign(v.x)*uParams.y-q.x)/v.x;
                if(across<=chord){
                    rimToFace(chart,q,v,sig);
                    q.xy+=v.xy*across;q.z=sign(v.z)*uParams.y;dist+=across;
                    skip=q.z>0.?1:0;
                    leave(q,v,t,chart);v=normalize(v);
                }else{
                    q.x+=v.x*chord;q.y=sig*HALFPI;
                    q.z+=atan(vt*chord,uParams.x+vr*chord);
                    v.y=-v.y;dist+=chord;
                }
                continue;
            }
            if(!rim&&length(q.xy)>=uParams.x-2.e-6&&dot(q.xy,v.xy)>0.){faceToRim(chart,q,v);continue;}
            if(!rim){
                // Straight geodesic in the flat part of the throat.
                float across=v.z==0.?FAR:(sign(v.z)*uParams.y-q.z)/v.z;
                float a=dot(v.xy,v.xy),b=dot(q.xy,v.xy),gap=4.-dot(q.xy,q.xy);
                float rt=sqrt(max(0.,b*b+a*gap));
                float end=a==0.?FAR:(b>0.?gap/(rt+b):(rt-b)/a);
                float stepLen=min(across,end);
                q+=v*stepLen;dist+=stepLen;
                if(across<=end)q.z=sign(v.z)*uParams.y;
                else faceToRim(chart,q,v);
                continue;
            }
            vec4 z=vec4(t,q),frame=vec4(-1.,v),Z,F,K;float ds;int count;
            PG G=pgMetric(0,chart,z);
            pgMotionTransit(0,chart,z,frame,G,pgCoord(G,frame),1.,budget-used+1,false,Z,F,K,ds,count);
            used+=count-1;
            float speed=length(F.yzw);
            error=max(error,abs(speed-1.));
            q=Z.yzw;t=Z.x;v=F.yzw/speed;dist+=ds;
            if(!finite3(q)||!finite3(v)){invalid=2;break;}
        }
    }
    if(!done&&invalid==0)invalid=3;
    color=shiftRGB(color,D)*(D*D*D);
    color=displayCurve(pow(1.-exp(-color*uExposure),vec3(1./2.2)));
    if(!finite3(color))invalid=4;
    stats=vec4(float(invalid),float(hops),error,1.);
    frag=vec4(color,1.);
}
