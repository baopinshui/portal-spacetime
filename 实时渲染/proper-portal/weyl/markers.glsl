// The compact bounding table uses otherwise unused axis/angle texels
// for periodic trajectories with a varying rotation axis. Both time and
// position are measured relative to the first event in the period.
void markerInterval(int m,vec4 X,vec4 K,vec3 offset,inout float lo,inout float hi){
 vec4 r=uProperRanges[m],cycle=uProperCycle[m];int row=int(r.x);
 float bins=pmTex(row,13).w;
 if(bins==0.)return;
 X.x-=r.z+pmTex(row,0).x;
 vec3 drift=cycle.yzw/cycle.x;
 X.yzw-=drift*X.x;K.yzw-=drift*K.x;
 float rate=bins/cycle.x;
 vec2 t=(X.x+K.x*vec2(lo,hi))*rate;
 float err=4.e-6*(1.+abs(X.x)*rate+abs(K.x*hi)*rate);
 if(err>=.25||abs(t.y-t.x)>48.)return;
 int start=int(floor(min(t.x,t.y)-err)),last=int(floor(max(t.x,t.y)+err));
 row+=offset.x>0.?0:offset.x<0.?1:2;
 X.x*=rate;K.x*=rate;
 float l=FAR,h=-FAR;
 for(int i=start;i<=last;i++){
  int j=row+3*int(mod(float(i),bins));float a,b;
  vec3 lb=pmTex(j,13).xyz,ub=pmTex(j,14).xyz;
  if(pmBox(X,K,vec4(float(i)-err,lb),vec4(float(i+1)+err,ub),hi,a,b)){
   l=min(l,a);h=max(h,b);
  }
 }
 lo=max(lo,l);hi=min(hi,h);
}
