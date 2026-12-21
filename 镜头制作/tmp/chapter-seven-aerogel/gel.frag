#version 300 es
precision highp float;
uniform sampler2D deskImage,paperImage,inkImage;
uniform vec3 eye,forward,up,rightDir,base,extent;
uniform float lens,paper,showBody,gel,sway,azimuth,modelScale;
out vec4 outColor;
const vec2 resolution=vec2(1920.,1080.);
mat2 rotateToBody(float angle){
  float c=cos(angle),s=sin(angle);
  return mat2(c,-s,s,c);
}
mat2 rotateToBody(){return rotateToBody(azimuth);}
vec3 localVector(vec3 a){
  vec2 v=rotateToBody()*a.xy;v.x-=sway*a.z;
  return vec3(v,a.z);
}
vec2 paperUV(vec3 p){
  const float angle=-.026;
  vec2 d=p.xy-vec2(.65,1.);
  return mat2(cos(angle),-sin(angle),sin(angle),cos(angle))*d/vec2(5.76,6.48)+.5;
}
float hash(vec3 p){
  p=fract(p*.1031+vec3(.031,.317,.107));p+=dot(p,p.yxz+33.33);
  return fract((p.x+p.y)*p.z);
}
float noise3(vec3 p){
  vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),
                 mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),
                 mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z);
}
float boxDistance(vec2 p,vec2 halfSize){
  vec2 d=abs(p)-halfSize;return length(max(d,0.))+min(max(d.x,d.y),0.);
}
vec3 plate(vec2 uv,vec3 rd){
  vec3 col=texture(deskImage,uv).rgb;
  if(paper>0.){
    vec3 p=eye+rd*((.055-eye.z)/rd.z);
    vec2 st=paperUV(p);vec3 sheet=texture(paperImage,uv).rgb;
    if(all(greaterThan(st,vec2(0.)))&&all(lessThan(st,vec2(1.)))){
      vec4 ink=texture(inkImage,st);sheet=mix(sheet,ink.rgb,ink.a);
    }
    col=mix(col,sheet,paper);
  }
  return col;
}
float shadeGroundAt(vec3 rd,vec3 groundCenter,mat2 bodyRot){
  if(rd.z>=0.)return 1.;
  vec2 xy=(eye+rd*((base.z-eye.z)/rd.z)).xy;
  vec2 p=bodyRot*(xy-groundCenter.xy);
  vec2 halfSize=extent.xy*.5;
  float contact=boxDistance(p,halfSize)/modelScale;
  // A finite emitter casts a soft footprint that broadens away from the base.
  vec2 offset=bodyRot*vec2(.72,-.33)*extent.z;
  float shade=0.;
  for(int j=0;j<=6;j++){
    float z=float(j)/6.;float inside=boxDistance(p-(offset+vec2(sway*extent.z,0))*z,halfSize*(1.-z*.045))/modelScale;
    shade=max(shade,(1.-smoothstep(-.05,.075+.16*z,inside))*(1.-.46*z));
  }
  float ao=exp(-max(contact,0.)*max(contact,0.)/.013);
  return 1.-showBody*(shade*mix(.27,.087,gel)+ao*mix(.19,.075,gel));
}
vec3 gelAppearance(vec3 bg,vec3 rd,vec3 o,vec3 d,float nearT,float farT,vec3 N,float key){
  vec3 hit=o+nearT*d;
  float span=farT-nearT;
  // Integrate scattering inside the deformed solid. Density stays attached
  // to material space so the small internal variations move with the block.
  vec3 emission=vec3(0.),trans=vec3(1.);
  const int slices=18;
  float ds=span/float(slices);
  float opticalStep=ds/modelScale;
  for(int j=0;j<slices;j++){
    vec3 p=(o+d*(nearT+(float(j)+.5)*ds))/extent+.5;
    float coarse=noise3(p*3.2+vec3(.6,3.4,1.2));
    float wisps=noise3(p*vec3(7.,7.,11.)+coarse*1.6);
    float fine=noise3(p*20.+vec3(wisps,coarse,wisps)*1.1);
    float web=smoothstep(.40,.69,.53*coarse+.32*wisps+.15*fine);
    float rho=.38+.97*web+.21*wisps;
    vec3 loss=exp(-rho*opticalStep*vec3(.56,.72,.95));
    float lit=.80+.18*p.z+.09*coarse;
    vec3 scatter=mix(vec3(.53,.758,.96),vec3(.76,.86,.97),web)*lit;
    emission+=trans*(1.-loss)*scatter;trans*=loss;
  }
  vec3 gelColor=pow(max(emission+trans*pow(bg,vec3(2.2)),vec3(0.)),vec3(1./2.2));
  // Diffuse scattering in the worked surface skin keeps the flat faces visible over the volume.
  vec3 materialPoint=hit/extent+.5;
  float grain=noise3(materialPoint*32.)-.5;
  float rim=pow(1.-abs(dot(N,rd)),3.);
  float skin=.12+.22*key+.075*rim;
  vec3 skinColor=vec3(.67,.81,.94)+(.12*key+.06*grain+.08*max(N.z,0.));
  gelColor=mix(gelColor,skinColor,skin);
  return gelColor;
}
#ifndef MATERIAL_PAIR
vec3 radiance(vec2 uv){
  vec2 ndc=2.*uv-1.;
  vec3 rd=normalize(forward+lens*(ndc.x*(16./9.)*rightDir+ndc.y*up));
  vec3 bg=plate(uv,rd);
  if(showBody<=0.)return bg;
  bg*=shadeGroundAt(rd,base,rotateToBody());
  vec3 o=localVector(eye-base)-vec3(0,0,extent.z*.5);
  vec3 d=localVector(rd),halfSize=extent*.5;
  vec3 signD=vec3(d.x<0.?-1.:1.,d.y<0.?-1.:1.,d.z<0.?-1.:1.);
  vec3 inv=signD/max(abs(d),vec3(1.e-7));
  vec3 q1=(-halfSize-o)*inv,q2=(halfSize-o)*inv;
  vec3 tmin=min(q1,q2),tmax=max(q1,q2);
  float nearT=max(tmin.x,max(tmin.y,tmin.z)),farT=min(tmax.x,min(tmax.y,tmax.z));
  if(nearT<=0.||farT<=nearT)return bg;
  vec3 n=tmin.x>max(tmin.y,tmin.z)?vec3(-signD.x,0,0):
          (tmin.y>tmin.z?vec3(0,-signD.y,0):vec3(0,0,-signD.z));
  vec3 N=normalize(vec3(transpose(rotateToBody())*n.xy,n.z-sway*n.x));
  vec3 L=normalize(vec3(-.70,.32,1.13)),L2=normalize(vec3(.58,-.72,.42));
  float key=max(dot(N,L),0.),fill=max(dot(N,L2),0.);
  vec3 hit=o+nearT*d;
  float h=clamp(hit.z/extent.z+.5,0.,1.);
  vec3 white=vec3(.695,.714,.71)+key*vec3(.245,.216,.17)+fill*vec3(.107,.108,.114);
  white*=.94+.06*smoothstep(0.,.32,h);
  white+=.021*pow(max(dot(normalize(L-rd),N),0.),15.);
  if(gel<.00001)return mix(bg,white,showBody);
  vec3 gelColor=gelAppearance(bg,rd,o,d,nearT,farT,N,key);
  return mix(bg,mix(white,gelColor,gel),showBody);
}
void main(){
  vec2 uv=gl_FragCoord.xy/resolution;
  outColor=vec4(radiance(uv),1.);
}
#endif
