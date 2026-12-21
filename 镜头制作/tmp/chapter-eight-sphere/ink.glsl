uniform mat3 octant;
uniform vec4 progress; // draw, transported arcs, grid reveal, equal radius
uniform float bent;
uniform vec4 fieldData; // equation, current, strength, closeup
uniform vec2 visibility;
// Signed distance in source texels, sampled at full resolution regardless
// of the sphere's local foreshortening. One analytic pixel footprint.
float letter(vec2 uv,int channel){
 vec2 uv0=(uv-.5)*vec2(3864.,2808.);
 float d=(textureLod(metricText,.5+uv0/vec2(1536.,704.),0.)[channel]*255.-128.)/16.;
 float pixel=max(.01,length(vec2(dFdx(d),dFdy(d))));
 return smoothstep(-.59*pixel,.59*pixel,d+.24);
}
// Move the common left side in the chart. Do not crossfade two equations.
// The endpoints below are bounds of the ink in the 3x Computer Modern plates.
float metricEquation(vec2 st,float t){
 vec2 extent=vec2(3864.,2808.);
 vec2 loc=st*extent;
 float moveL=smoothstep(.0,.81,t);
 vec2 scale=mix(vec2(1.),vec2(699./(946.*1.24),178./270.),moveL);
 vec2 anchor=mix(vec2(-565.,-137.),vec2(-685./1.24,-86.),moveL);
 vec2 original=(loc-anchor)/scale+vec2(-565.,-137.);
 float gr=letter(.5+original/extent,0);
 float we=letter(.5+st*vec2(1.24,1.),1);
 float left=1.-step(418.,original.x);
 float rhs=step(42.,loc.x*1.24);
 float lhs=mix(gr*left,we*(1.-rhs),smoothstep(.90,1.,t));
 float zero=gr*(1.-left)*(1.-smoothstep(0.,.24,t));
 vec2 nextLoc=loc-vec2(381.-14./1.24,20.)*(1.-moveL);
 float nextInk=letter(.5+nextLoc/extent*vec2(1.24,1.),1);
 float term=nextInk*step(42.,nextLoc.x*1.24)*smoothstep(-.058,.058,t-.38-.55*(nextLoc.x*1.24-70.)/615.);
 return max(lhs,max(zero,term));
}
float pencil(float d,float halfWidth){
 float h=max(0.00001,.54*fwidth(d));
 return 1.-smoothstep(halfWidth-h,halfWidth+h,abs(d));
}
vec3 traceTriangle(vec3 base,vec3 normal){
 vec3 local=transpose(octant)*normal;
 // On AB, C=0, and on BC, A=0, etc. The finite arcs exclude antipodes.
 float path=0.,used=0.;
 for(int i=0;i<3;i++){
   vec3 g=i==0?local:i==1?local.yzx:local.zxy;
   float angle=atan(g.y,g.x)/1.57079632679;
   float edge=pencil(g.z,.0085);
   float fromStart=float(i)+angle;
   if(min(g.x,g.y)>=-.0001){
     float draw=smoothstep(-.016,.016,progress.x*3.-fromStart);
     path=max(path,edge*draw);
     used=max(used,edge*draw*smoothstep(-.01,.01,progress.y-fromStart));
   }
 }
 vec3 line=mix(base,vec3(.18,.225,.255),.86*path);
 return mix(base,mix(line,vec3(.027,.385,.515),.88*used),visibility.x);
}
vec3 fieldOnPaper(vec3 base,vec3 n){
 vec3 t=transpose(octant)*n;
 vec2 xy=vec2((t.z-t.y)*.70710678,(2.*t.x-t.y-t.z)*.40824829);
 float phi=atan(xy.y,xy.x);
 float a=.39+(6.2831853-.78)*fieldData.y;
 float cur=mod(phi+6.2831853,6.2831853);
 float d=length(xy)-.675;
 float shaft=pencil(d,.012)*smoothstep(.375,.405,cur)*(1.-smoothstep(a-.14,a-.105,cur));
 float f=(a-cur)*.675;
 float aa=max(fwidth(d),.00001);
 float head=1.-smoothstep(-aa,aa,max(max(-f,f-.097),abs(d)-.47*f));
 vec2 coord=(xy-vec2(.673,0.))*vec2(.855,-1.19)+.5;
 float label=letter(coord,2)*smoothstep(.49,.88,fieldData.y);
 float coverage=max(max(shaft,head),label)*fieldData.z*smoothstep(0.,.08,fieldData.y);
 return mix(base,vec3(.00,.374,.49),coverage);
}
vec4 tangentSheet(vec2 t){
 vec2 d=abs(t);
 float border=pencil(max(d.x,d.y)-progress.z,.007);
 vec2 q=t*7.;
 vec2 px=max(.0001*vec2(1.),fwidth(q));
 vec2 dist=abs(fract(q+.5)-.5);
 vec2 grid=(1.-smoothstep(.015-.53*px,.015+.53*px,dist))*(1.-smoothstep(.19,.55,px));
 float rule=max(grid.x,grid.y);
 float circle=pencil(length(t)-4./7.,.0045)*progress.w;
 vec3 c=vec3(.78,.91,.94);
 float opacity=.215;
 float ink=max(.47*rule,.9*border);
 c=mix(c,vec3(.085,.208,.267),min(1.,ink*2.));
 opacity=mix(opacity,1.,ink);
 c=mix(c,vec3(.12,.252,.314),circle);
 return vec4(c,mix(opacity,.96,circle)*smoothstep(.0,.27,progress.z)*visibility.x);
}
