// Time-oriented from O into Q. In the camera chart +z is screen right.
// The paired times and their first derivatives are evaluated in double
// precision on the host. Local delays below are measured in light-metres.
uniform vec3 eye;
uniform vec4 body,other;  // axial centre, radius factor, velocity, dk/dt
uniform vec2 look;
uniform float bank,delayRate;
uniform bool pocket,mateInQ,splitView;
const float L=3.2,th=.01,edge=2.025,inf=1.e25;
const vec4 A=vec4(0.,1.,0.,0.),B=vec4(L,1.,0.,0.);
bool fault=false;
struct Event{
  int kind; // 0 clear, 1 transmissive, 2 frame or lettering
  float ell;
  float k;
  vec2 uv;
  vec3 col;
};
Event emptyEvent(){return Event(0,inf,1.,vec2(0.),vec3(0.));}
vec4 earlier(vec4 m,float d){m.xy-=m.zw*(d/c);return m;}

// Match the past-directed tangential covector at the face centre.
// The O(v/c) terms include the radial velocity of the paired point.
// w(-s)=1-w(s), so the mean weight across the clear layer is 1/2.
// The largest laboratory speed in the interpolation is < 0.63 m/s.
float transport(inout vec3 d,vec4 m,vec2 uv,float k,bool intoB){
  float mu=(m.z*d.z+m.w*dot(uv,d.xy))/c;
  if(intoB)mu=-mu;
  float normal2=d.z*d.z+mu*(2.+mu);
  if(normal2<=0.){fault=true;return 0.;}
  float energy=1.+mu;
  d=vec3(d.xy,sign(d.z)*sqrt(normal2))/energy;
  return (intoB?k:1./k)/energy;
}

// Rigid opaque trims cover the curved annulus. In the flat disk the
// two planes at +/-a are in the same chart. A straight chord clears
// the entire circular aperture iff both endpoints clear it.
Event testPlane(vec3 o,vec3 d,vec4 m,bool gold){
  Event hit=emptyEvent();
  float vz=d.z+m.z/c;
  if(vz==0.)return hit;
  float ell=(m.x-o.z)/vz;
  float k=m.y-m.w*ell/c;
  if(k<=0.)return hit;
  float dw=th*k/abs(vz),lo=max(ell-dw,0.),hi=ell+dw;
  if(hi<0.)return hit;
  vec2 h=(o.xy+ell*d.xy)/k;
  vec2 a=(o.xy+lo*d.xy)/k,b=(o.xy+hi*d.xy)/k;
  float a2=dot(a,a),b2=dot(b,b);
  if(max(a2,b2)<4.){
    if(ell>=0.)return Event(1,ell,k,h,vec3(0.));
    return hit;
  }
  vec2 v=d.xy/k;
  float vv=dot(v,v);
  float s=vv>0.?clamp(-dot(a,v)/vv,0.,hi-lo):0.;
  vec2 near=a+s*v;
  float r2=dot(near,near);
  if(r2<=edge*edge){
    float r= a2>edge*edge?edge:2.;
    float first=lo;
    if((a2>edge*edge||a2<4.)&&vv>0.){
      float p=dot(a,v),u=a.x*v.y-a.y*v.x;
      float root=sqrt(max(0.,r*r*vv-u*u));
      first+= (a2>edge*edge?(-p-root):(-p+root))/vv;
    }
    vec3 dye=gold?vec3(1.,.49,.045):vec3(.04,.52,1.);
    hit=Event(2,first,k,h,dye*(r2<2.017*2.017?.40:.14));
  }
  vec3 tint;
  if(ell>=0.&&ell<hit.ell&&h.y>2.1&&marker(h,gold,-d.z,tint))
    hit=Event(2,ell,k,h,tint);
  return hit;
}
// The fixed part of the row starts at 'bank'. Its radius never
// changes. Solve the two transverse intervals (circle and nameplate)
// for the first admissible integer plane, with no image-count cutoff.
float firstIndex(vec3 o,vec3 d,float nearT,float farT,float margin){
  if(farT<0.||farT<nearT)return -1.;
  vec2 z=(o.z-bank)+vec2(max(0.,nearT),farT)*d.z;
  float i=max(0.,ceil((min(z.x,z.y)-margin)/L));
  float j=floor((max(z.x,z.y)+margin)/L);
  if(j<i)return -1.;
  return d.z>=0.?i:j;
}
Event fixedRow(vec3 o,vec3 d){
  Event hit=emptyEvent();
  if(d.z==0.)return hit;
  float a=dot(d.xy,d.xy),p=dot(o.xy,d.xy);
  float cross2=o.x*d.y-o.y*d.x;
  float det=a*edge*edge-cross2*cross2;
  if(det>=0.){
    float root=sqrt(det);
    float n=a>0.?firstIndex(o,d,(-p-root)/a,(-p+root)/a,th):
                    (dot(o.xy,o.xy)<=edge*edge?firstIndex(o,d,0.,inf,th):-1.);
    if(n>=0.)hit=testPlane(o,d,vec4(bank+n*L,1.,0.,0.),true);
  }
  if(d.y<=0.)return hit;
  float lo=2.12/d.y,hi=2.54/d.y;
  if(d.x!=0.){
    vec2 limits=(vec2(-.26,.26)-o.x)/d.x;
    lo=max(lo,min(limits.x,limits.y));hi=min(hi,max(limits.x,limits.y));
  }else if(abs(o.x)>.26)return hit;
  float n=firstIndex(o,d,lo,hi,0.);
  if(n>=0.){
    Event glyph=testPlane(o,d,vec4(bank+n*L,1.,0.,0.),true);
    if(glyph.ell<hit.ell)hit=glyph;
  }
  return hit;
}
// From A in O, looking along +z. Once the B clock is in its early
// static epoch each complete pass advances the transverse hit by h.
// Solve for the last clear chord using the cancellation-free root.
vec3 stableB(vec2 r,vec3 d,float len,float D){
  vec2 h=d.xy*(L/d.z),v=r+h*(th/L);
  float a=dot(h,h),b=dot(v,h),u=4.-dot(v,v);
  if(a==0.)return vec3(0.);
  float root=sqrt(max(0.,b*b+a*u));
  float n=u<=0.?1.:ceil(b>=0.?u/(root+b):(root-b)/a);
  float skip=max(n-1.,0.);
  vec3 start=vec3(r+skip*h,0.);
  // On this final chord the outgoing endpoint is on or outside R.
  // If the incoming endpoint is inside the trim it must hit the rim.
  vec2 front=start.xy+h*(1.-th/L);
  float edgeR=dot(front,front);
  if(edgeR<=edge*edge)
    return show(vec3(1.,.49,.045)*(edgeR<2.017*2.017?.40:.14),D);
  vec3 label;
  if(marker(start.xy+h,true,-d.z,label))return show(label,D);
  return show(shadeWorld(start,d,len+skip*(L/d.z)),D);
}
vec3 towardB(vec3 o,vec3 d,float len,float D,vec4 m){
  Event e=testPlane(o,d,m,true);
  if(e.kind==0)return show(shadeWorld(o,d,len),D);
  if(e.kind==2)return show(e.col,D);
  D*=transport(d,m,e.uv,e.k,false);
  return stableB(e.uv,d,len+e.ell,D);
}
vec3 fromOutside(vec3 d){
  if(d.z>0.)return towardB(eye,d,0.,1.,body);
  Event e=testPlane(eye,d,A,false);
  if(e.kind==0)return show(shadeWorld(eye,d,0.),1.);
  if(e.kind==2)return show(e.col,1.);
  // The leading B in Q has no opening on its negative side.
  if(mateInQ)return vec3(0.);
  vec4 b=earlier(other,e.ell*delayRate);
  vec3 z=vec3(e.uv*b.y,b.x);
  float D=transport(d,b,e.uv,b.y,true);
  Event target=testPlane(z,d,A,false);
  // During this shot tB(tA) >= -30 s, hence the next A crossing
  // necessarily exits on the empty side of the row in Q.
  if(target.kind==1)return vec3(0.);
  if(target.kind==2)return show(target.col,D);
  return show(shadeWorld(z,d,e.ell),D);
}
vec3 fromPocket(vec3 d){
  Event first=testPlane(eye,d,body,true);
  Event old=fixedRow(eye,d);
  bool lead=first.ell<old.ell;
  Event e=old;if(lead)e=first;
  if(e.kind==0)return vec3(0.);
  if(e.kind==2)return show(e.col,1.);
  vec3 z=vec3(e.uv,0.);
  float D=1.;
  if(lead)D=transport(d,body,e.uv,e.k,false);
  // Only the leading image can send +z rays to O before coincidence.
  // Older images map to O after coincidence. Q has no local emitters.
  if(lead&&d.z>0.)
    return towardB(z,d,e.ell,D,earlier(other,e.ell*delayRate));
  return show(shadeWorld(z,d,e.ell),D);
}
vec3 ray(vec2 f,vec2 yaw){
  vec3 d=normalize(vec3(-yaw.x+yaw.y*f.x,f.y,yaw.y+yaw.x*f.x));
  return pocket?fromPocket(d):fromOutside(d);
}
void main(){
  vec2 uv=gl_FragCoord.xy,sz=screenSize,dir=look;
  if(splitView){
    sz.x*=.5;
    bool right=uv.x>=sz.x;if(right)uv.x-=sz.x;
    dir=vec2(0.,right?1.:-1.);
  }
  float pixel=2.*tanF/sz.x;
  vec2 f=(uv-.5*sz)*pixel;
  vec3 col=vec3(0.);
  float side=dir.y*f.x-dir.x;
  float st=(f.y*f.y+side*side)/(1.+dot(f,f));
  if(st<.028){
    int m=st<.003?4:2;
    for(int i=0;i<m*m;i++){
      vec2 shift=(vec2(i%m,i/m)+.5)/float(m)-.5;
      col+=ray(f+pixel*shift,dir);
    }
    col/=float(m*m);
  }else col=ray(f,dir);
  bool bad=fault||any(isnan(col))||any(isinf(col));
  outColor=diagnostics?vec4(float(bad),0.,0.,1.):vec4(col,1.);
}
