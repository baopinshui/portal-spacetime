// Analytic first intersection with the same 4x4 checker cube represented by the exterior meshes.
bool body(vec3 q,vec3 v,float leg,out vec3 rgb){
  vec3 rel=q-vec3(0.,0.,station);
  if(abs(rel.z)>D+abs(leg*v.z))return false;
  vec3 rcp=1./v;
  vec3 a=(-vec3(D)-rel)*rcp,b=(vec3(D)-rel)*rcp;
  vec3 lo=min(a,b),hi=max(a,b);
  float t=max(lo.x,max(lo.y,lo.z)),h=min(hi.x,min(hi.y,hi.z));
  if(t>h||t>leg||t<0.)return false;
  vec3 normal=lo.x==t?vec3(-sign(v.x),0.,0.):lo.y==t?vec3(0.,-sign(v.y),0.):vec3(0.,0.,-sign(v.z));
  vec3 hit=rel+t*v;
  vec2 uv=lo.x==t?hit.yz:lo.y==t?hit.zx:hit.xy;
  vec2 ij=floor((uv+.5)*4.);
  vec3 albedo=mod(ij.x+ij.y,2.)>.5?vec3(.99,.79,.35):vec3(.57,.37,.115);
  // Carry an orthonormal frame along the traversing cube, with the two rim lights evaluated at the ends.
  vec3 radiance=vec3(0.);
  float progress=smoothstep(0.,L,station+hit.z);
  for(int i=0;i<2;i++){
    vec3 n=roomVector(unbasis(normal,i)),view=-roomVector(unbasis(v,i));
    vec3 surface=originRoom(hub(i)+unbasis(vec3(hit.xy,i==0?min(station+hit.z,0.):max(station+hit.z-L,0.)),i));
    float key,shine;areaLight(surface,n,view,18.,key,shine);
    vec3 fill=vec3(.81,.88,1.)*(.38+.23*max(n.z,0.));
    radiance+=(i==0?1.-progress:progress)*(pow(albedo,vec3(2.2))*(fill+vec3(1.,.80,.58)*1.23*key)+vec3(1.,.76,.5)*shine*.035);
  }
  rgb=pow(1.-exp(-1.08*radiance),vec3(1./2.2));
  return true;
}