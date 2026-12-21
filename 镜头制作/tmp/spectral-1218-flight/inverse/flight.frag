#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
out vec4 outColor;
uniform vec2 screenSize;
uniform float p,carrier,tanF;
uniform sampler2D distTable,cellTable;
uniform int rows,last,width;
uniform bool diagnostics;
const float PI=3.14159265358979323846;
const float uFogDistance=0.,uSceneScale=2.,uRayMix=0.;
const vec4 uFrequency=vec4(2.,.5,64.,1./64.);
const float uFadePerOctave=.2;
const vec2 uTraceRange=vec2(0.);
const float c=299792458.,q=1./3.,g=.5773502691896258;
const float V=.2;
const int rightN=8;
vec3 unit(vec3 a){return normalize(a);}
// V33_OPTICS
vec3 show(vec3 col,float D){
  vec3 rgb=shiftRGB(col,D)*clamp(D*D*D,.5,2.);
  rgb=displayCurve(pow(1.-exp(-max(rgb,vec3(0.))*1.5),vec3(1./2.2)));
  return mix(rgb,vec3(D>1.?1.:0.),frequencyFade(1./D));
}
float stepTime(float x){
  if(x<0.)return 0.;
  if(x>1.)return x-.5;
  return x*x*x*x*(2.5+x*(-3.+x));
}
float gap(float t){
  if(t>=15.)return 2.8;
  if(t<=13.)return .2*t;
  return .2*t-.4*stepTime((t-13.)*.5);
}
// The ordinary pair grows in the proper time of B. The two time
// conversions are inverse functions, with a permanent pairing offset.
float bScale(float t){
  if(t<=5.)return q;if(t>=13.)return 1.;
  return (2.-cos((t-5.)*PI/8.))/3.;
}
float toA(float t){
  if(t<=5.)return t*3.;
  if(t>=13.)return t+10.+8.*(1./g-1.);
  float a=(t-5.)*PI/16.;
  return 15.+16./(g*PI)*atan(sin(a),g*cos(a));
}
float toB(float t){
  if(t<=15.)return t*q;
  if(t>=15.+8./g)return t-10.-8.*(1./g-1.);
  float a=(t-15.)*PI*g/16.;
  return 5.+16./PI*atan(g*sin(a),cos(a));
}
const vec3 sunDir=vec3(-.45,.86,.32);
vec3 shadeWorld(vec3 x,vec3 d,float len){
  float hit=d.y<0.?(-2.75-x.y)/d.y:1.e15;
  int obj=-1;
  vec3 norm=vec3(0.,1.,0.);
  const vec4 ball[3]=vec4[3](vec4(-4.,-1.75,5.,1.),vec4(-4.,-1.5,-4.,1.25),vec4(-6.,-1.5,.45,1.25));
  const vec3 paint[3]=vec3[3](vec3(.98,.64,.28),vec3(.49,.81,.98),vec3(.72,.56,.95));
  for(int j=0;j<3;j++){
    vec3 a=x-ball[j].xyz;
    float b=dot(-a,d),det=ball[j].w*ball[j].w-dot(a+b*d,a+b*d);
    if(det<0.||b<0.)continue;
    float t=b-sqrt(det);
    if(t>0.&&t<hit){hit=t;obj=j;norm=unit(a+t*d);}
  }
  if(hit>1.e13)return sky(d);
  vec3 base;
  if(obj>=0){
    float a=sin(atan(norm.z,norm.x)*12.)*sin(acos(clamp(norm.y,-1.,1.))*10.);
    base=paint[obj]*mix(.22,1.,step(0.,a));
  }else{
    vec2 h=x.xz+d.xz*hit;
    vec3 quad=h.x>=0.?(h.y>=0.?vec3(.90,.15,.09):vec3(.46,.10,.86)):(h.y>=0.?vec3(.60,.82,.04):vec3(.02,.57,.76));
    float fp=max(.001,(len+hit)*tanF/screenSize.x);
    float checker=mod(floor(h.x)+floor(h.y),2.);
    checker=mix(checker,.5,smoothstep(.12,.6,fp));
    vec2 grid=abs(fract(h+.5)-.5);
    float line=1.-smoothstep(.012,.012+fp,min(grid.x,grid.y));
    base=mix(quad*mix(.2,.52,checker),quad*.8,line*.65);
    float ax=1.-smoothstep(.025,.025+fp,min(abs(h.x),abs(h.y)));
    base=mix(base,vec3(.8),ax*.75);
  }
  return shadeLit(base,norm,d,hit+len,obj>=0?.24:.65,unit(sunDir));
}
float segment(vec2 p0,vec2 a,vec2 b){
  vec2 d=b-a;
  return length(p0-a-d*clamp(dot(p0-a,d)/dot(d,d),0.,1.));
}
// The colored edge and label are physical markers outside the clear aperture.
bool marker(vec2 h,bool B,float dz,out vec3 col){
  vec3 dye=B?vec3(1.,.49,.045):vec3(.04,.52,1.);
  float r=dot(h,h);
  if(r<=2.025*2.025&&r>=4.){
    col=dye*(r<2.017*2.017?.40:.14);return true;
  }
  if(abs(h.x)>.26||abs(h.y-2.33)>.21)return false;
  vec2 a=vec2(-sign(dz)*h.x,h.y-2.33);
  float ink;
  if(B){
    vec2 b=vec2(a.x,abs(a.y));
    float arc=b.x<.025?1.:abs(length(vec2(b.x-.025,b.y-.0675))-.0675);
    ink=min(segment(b,vec2(-.085,0.),vec2(-.085,.135)),
       min(segment(b,vec2(-.085,.135),vec2(.025,.135)),
       min(segment(b,vec2(-.085,0.),vec2(.025,0.)),arc)));
  }else{
    ink=min(segment(vec2(abs(a.x),a.y),vec2(.105,-.135),vec2(0.,.135)),
            segment(a,vec2(-.065,-.035),vec2(.065,-.035)));
  }
  col=ink<.019?vec3(.90,.94,1.):dye*.36;
  return true;
}
bool fault=false;
vec3 ordinary(vec3 dir){
  float t=-p,sep=gap(t),z=-sep*.5,D=1.,len=0.;
  vec2 r=vec2(carrier,0.);
  bool b=dir.z<0.;
  if(abs(dir.z)<1.e-9)return show(shadeWorld(vec3(r,z),dir,0.),1.);
  for(int i=0;i<96;i++){
    float dist=((b?-sep:0.)-z)/dir.z;
    vec2 hit=r+dist*dir.xy;
    float tau=t-dist/c;
    if(b&&t<15.){
      float dsep=gap(tau);
      dist=(-dsep-z)/dir.z;
      hit=r+dist*dir.xy;tau=t-dist/c;
    }
    float k=b?bScale(tau):1.;
    vec2 uv=hit/k;
    vec3 col;
    if(marker(uv,b,dir.z,col))return show(col,D);
    if(dot(uv,uv)>=4.)return show(shadeWorld(vec3(r,z),dir,len),D);
    len+=dist;
    if(b){
      t=toA(tau);z=0.;D/=k;r=uv;
    }else{
      t=toB(tau);k=bScale(t);z=-gap(t);D*=k;r=k*hit;
    }
    sep=gap(t);
    // Along this coaxial flight the sign cannot change. Once all
    // future sources map to zero, the whole remaining branch is dark.
    if(!b&&D<=1./64.)return vec3(0.);
  }
  fault=true;return vec3(0.);
}
float fi;
int ti;
float readD(int j){
  float a=texelFetch(distTable,ivec2(ti,j),0).r,b=texelFetch(distTable,ivec2(ti+1,j),0).r;
  return min(a,b)<0.?(fi<.5?a:b):mix(a,b,fi);
}
vec2 e;
float b0;
bool opening(int j,float d,float side,out vec3 col){
  vec4 m=texelFetch(cellTable,ivec2(j,0),0);
  vec2 h=(vec2(carrier,0.)+e*d)*(m.x/m.y);
  if(dot(h,h)>6.62)return false;
  float tr=b0/m.z;
  if(tr>1.0001)return false;
  vec3 dir=vec3(e*tr,side*sqrt(max(0.,1.-tr*tr)));
  if(marker(h,true,dir.z,col)){col=show(col,m.w);return true;}
  if(dot(h,h)>4.)return false;
  col=show(shadeWorld(vec3(h,0.),dir,d),m.w/m.y);
  return true;
}
vec3 inPocket(vec3 dir){
  float coord=abs(dir.z)*float(width)/.81-.5;
  ti=clamp(int(floor(coord)),0,width-2);fi=clamp(coord-float(ti),0.,1.);
  b0=length(dir.xy);e=dir.xy/b0;
  vec3 col;float extra=0.;
  if(dir.z<0.){
    int lo=rightN;
    for(int j=rightN-1;j>=0;j--){
      float d=readD(j);
      if(d<0.)break;
      lo=j;
      if(opening(j,d,-1.,col))return col;
    }
    float turn=readD(rows);
    if(turn<0.)return vec3(0.);
    extra=2.*turn;
    for(int j=lo;j<rightN;j++){
      if(opening(j,extra-readD(j),1.,col))return col;
    }
  }
  for(int j=rightN;j<=last+rightN;j++){
    float d=extra+readD(j);
    if(d>carrier+2.7)break;
    if(opening(j,d,1.,col))return col;
  }
  return vec3(0.);
}
void main(){
  vec2 f=(2.*gl_FragCoord.xy-screenSize)/screenSize.x*tanF;
  vec3 d=normalize(vec3(-1.,f.y,-f.x));
  vec3 color=p>0.?inPocket(d):ordinary(d);
  bool error=fault||any(isnan(color))||any(isinf(color));
  outColor=diagnostics?vec4(float(error),0.,0.,1.):vec4(color,1.);
}
