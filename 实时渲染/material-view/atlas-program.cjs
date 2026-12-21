// An opaque packet is already expressed in the static charts. Derive its
// render programs from the same transport, shading and exact simplex code.
module.exports=function atlasProgram(source,replaceFunction){
 const exterior=source.includes('const bool matCurve=false;');
 function fn(name,body){
  if(source.includes(' '+name+'('))source=replaceFunction(source,name,body);
 }
 fn('esSurface',`void esSurface(int chart,vec3 ro,vec3 rd,float t,float kt,inout float best){rmQuery(chart,ro,rd,t,kt,best);}`);
 // The host emits analytic ordinary object segments for static mouth markers.
 source=source.replace('if(repeatData.x<0.){nextRow=following;copy=-1;pmMarkerHit(row,X,K,best);continue;}','');
 const tangent=exterior?'vec4(kt,rd)':'solidNearest&&matCurve?matDerivative(hit):vec4(kt,rd)';
 fn('materialSegment',`float materialSegment(int chart,vec3 ro,vec3 rd,float t,float kt,float limit,float scale,out vec4 hitK){
  solidRayLimit=limit;
  float hit=scene4(chart,ro,rd,t,kt);
  hitK=${tangent};return hit;
 }`);
 fn('pmHit','float pmHit(vec3 x,vec3 v,float t,float kt,int m,float cutoff){return mouthHit(x,v,t,kt,m,cutoff);}');
 fn('pmAt',`PM pmAt(int m,float t){
  PM P;mat3 B=basis(m);P.F=mat4(vec4(1.,0.,0.,0.),vec4(0.,B[0]),vec4(0.,B[1]),vec4(0.,B[2]));
  P.z=vec4(t-mouthClock(m),center(m));P.a=vec3(0.);P.w=vec3(0.);return P;
 }`);
 fn('pmLocate','vec4 pmLocate(int m,vec4 X,out PM P){vec4 e=mouthLocalEvent(m,X);P=pmAt(m,e.x);return e;}');
 fn('pmHitData','void pmHitData(int m,vec4 X,vec4 K,out PM P,out vec4 e,out vec4 k){e=pmLocate(m,X,P);k=pmInverse(P,K);}');
 fn('pgMetric',`PG pgMetric(int pair,int chart,vec4 z){
  PG G;G.sc=vec3(1.);G.beta=vec3(0.);G.N=1.;G.L=1.;G.normalW=0.;
  if(chart==3){float b=uParams.y-uParams.z*cos(z.y/uParams.z);G.sc=vec3(1.,abs(b),abs(uParams.x+b*cos(z.z)));}return G;
 }`);
 // The recorded mouths have zero lab velocity. Their orientations, offsets
 // and clock settings still pass through the ordinary chart transformations.
 fn('mouthVelocity','vec3 mouthVelocity(int m){return vec3(0.);}');
 const moving=source.indexOf('      }else{\n\n      PG M=pgMetric');
 if(moving>=0){
  const end=source.indexOf('       shadeK=(Z-',moving);
  if(end<0)throw Error('Missing atlas transit boundary');
  source=source.slice(0,moving)+'      }\n'+source.slice(end);
 }
 source=source.replaceAll('chart==3||uProperPairs[rayPair]!=0','chart==3').replaceAll('uProperPairs[rayPair]==0&&chart==3','chart==3')
  .replaceAll('&&uProperPairs[rayPair]==0','');
 if(exterior){
  // This program is dispatched only with an exterior pixel list. The full
  // tracer owns unrestricted rays, including subsequent exterior segments.
  const begin=source.indexOf('int chart,node,end,bank='),walk=source.indexOf('   if(node>=end)break;',begin),tri=source.indexOf('int base=6*tri;',walk);
  if(begin<0||walk<0||tri<0)throw Error('Atlas screen query anchors moved');
  source=source.slice(0,begin)+`vec4 entry=esTex(uMaterialTiles,list.x+root);
   if(entry.w>best+2.e-5*max(1.,entry.w))break;
   int node=int(entry.x),chart=int(entry.z);
   vec4 low=esTex(uSolidFine,3*node),high=esTex(uSolidFine,3*node+1);
   float near,far;if(!esBox(X,K,low,high,best,near,far))continue;
   vec4 range=esTex(uSolidFine,3*node+2);
   {
   for(int j=0;j<int(range.y+.5);j++){int tri=int(range.x+.5)+j;`+source.slice(tri);
  source=source.replace('int countRoots=list.y<0?uRimRootCount:list.y;','int countRoots=list.y;');
  const start=source.indexOf('  vec4 shadeK;float shadeDistance=materialSegment('),end=source.indexOf('  if(nearestRow<0){col=sky',start);
  if(start<0||end<0)throw Error('Missing atlas first visibility query');
  source=source.slice(0,start)+`  float mouth=FAR;
  for(int m=0;m<uMouthCount;m++)mouth=min(mouth,pmHit(q,v,rayTime,rayDT,m,mouth));
  vec4 shadeK;float shadeDistance=materialSegment(0,q,v,rayTime,rayDT,min(mouth,mouthUnresolvedDistance),rayScale,shadeK);
  if(mouth<shadeDistance||(mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=shadeDistance))discard;
`+source.slice(end);
 }else{
  source=source.replace('void main(){','uniform bool uAtlasContinuation;\nvoid main(){');
  source=source.replace('vec4 queryK;float ts=materialSegment(chart,q,shadeK.yzw,rayTime,shadeK.x,solidRayLimit,rayScale,queryK);shadeK=queryK;',`float ts=FAR;
    if(iter!=0||!uAtlasContinuation){vec4 queryK;ts=materialSegment(chart,q,shadeK.yzw,rayTime,shadeK.x,solidRayLimit,rayScale,queryK);shadeK=queryK;}`);
 }
 return require('../proper-portal/prune-shader.cjs')(source);
};
