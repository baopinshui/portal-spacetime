#version 430
uniform sampler2D optical,skyTex,groundTex;
uniform int splitView, samples;
uniform float focus, binScale;
out vec4 frag;
const float TAU=6.283185307179586;
const vec3 luma=vec3(.299,.587,.114);
float sq(float x){return x*x;}
vec3 received(vec3 src,float D){
    // Broadband RGB false colour and specific-intensity transfer. Neither
    // the frequency ratio nor the radiance multiplier has a display bound.
    float l=log(D);
    vec3 chroma=src*exp(vec3(-1.72,0.,1.72)*l);
    float Y=dot(src,luma);
    chroma*=Y/dot(chroma,luma);
    chroma=mix(chroma,vec3(Y),1.-exp(-.125*l*l));
    return chroma*(D*D*D);
}
vec3 bezel(bool up, vec2 unitXY,float r,float tau){
    float u=(r-2.)/.24, angle=atan(unitXY.x,unitXY.y)/TAU;
    float tick=abs(fract(angle*60.+.5)-.5), major=abs(fract(angle*12.+.5)-.5);
    float screw=abs(fract(angle*24.)-.5);
    float sweep=fract(tau/6.-angle+.5)-.5;
    float highlight=exp(-sq(sweep*124.));
    float tail=exp(-abs(sweep)*30.)*step(0.,sweep);
    float ring=exp(-sq((u-.142)*14.));
    vec3 light=up? vec3(.026,.52,1.39) : vec3(1.65,.327,.014);
    vec3 hot=up?vec3(.41,1.30,2.35):vec3(2.7,1.21,.32);
    vec3 c=vec3(.009,.015,.026)+.044*light;
    c+=light*(.67*exp(-sq((u-.14)*4.2))+2.2*ring);
    c+=hot*(exp(-sq((u-.152)*39.))*1.8+exp(-sq((u-.03)*40.)));
    c+=light*(.47*exp(-sq((u-.345)*41.))+.39*exp(-sq((u-.84)*73.)));
    c+=.31*light*exp(-sq((u-.914)*21.))*(.53+.44*cos(42.*angle*TAU));
    float ticks=(1.-smoothstep(.022,.031,major))*step(.414,u)*step(u,.77);
    ticks+=.58*(1.-smoothstep(.057,.098,tick))*step(.47,u)*step(u,.64);
    c+=ticks*(.24+hot);
    c+=exp(-sq(screw*44.)-sq((u-.924)*39.))*.8;
    c+=tail*light*2.3*exp(-sq((u-.348)*8.5));
    c+=highlight*hot*2.45*exp(-sq((u-.50)*2.37));
    c+=vec3(16.)*exp(-sq(sweep*299.)-sq((u-.564)*6.1));
    c+=light*exp(-sq(sweep*33.))*exp(-sq((u-.51)*2.9))*.87;
    return c;
}
vec3 ground(vec2 xy,float footprint){
    float r=length(xy);
    float w=smoothstep(5.7,7.96,r);
    vec3 c=textureLod(groundTex,xy/16.+.5,log2(156.*footprint)).rgb;
    return mix(c,vec3(.135,.122,.113),w);
}
vec3 tracePixel(vec2 p,bool up){
    float rad=length(p);
    float tangent=rad/focus;
    ivec2 key=ivec2(int(binScale*sqrt(tangent)),up?0:2);
    vec4 end=texelFetch(optical,key,0);
    vec2 dir=(p/rad)*end.w;
    float r=end.x, D=end.z;
    if(r<2.24) return received(bezel(up,dir,r,end.y),D);
    if(!up) return received(ground(dir*r,r/rad),D);
    vec4 sky=texelFetch(optical,key+ivec2(0,1),0);
    if(sky.z>0.)return received(ground(dir*sky.z,sky.z/rad),sky.y);
    vec2 uv=dir*sqrt(1.-sky.x)*.5+.5;
    float lod=log2(790.*sky.y/focus);
    vec3 c=textureLod(skyTex,uv,lod).rgb;
    return received(c,sky.y);
}
void main(){
    vec2 pos=gl_FragCoord.xy;
    bool up=splitView==0 || pos.x<960.;
    vec2 center=vec2(splitView==0 ? 960. : (up ? 480. : 1440.),540.);
    vec2 p=(pos-center)*vec2(1.,-1.);
    // Opposite pinholes, turned about the horizontal axis.
    if(!up)p.y=-p.y;
    int ns=length(p)<32.?max(samples,12):samples;
    vec3 sum=vec3(0.);
    for(int i=0;i<ns;i++) for(int j=0;j<ns;j++){
        vec2 st=(vec2(i,j)+.5)/float(ns)-.5;
        sum+=tracePixel(p+st,up);
    }
    vec3 I=sum/float(ns*ns);
    frag=vec4(pow(1.-exp(-1.53*I),vec3(1./2.2)),1.);
}
