// Surface worldtube: triangle x time prisms are split into three 4D simplices.
// Intersection is algebraic, including spacelike rays and moving optical time.
uniform highp sampler2D uSolidQ,uSolidStress,uSolidMaterial,uSolidTree,uSolidFine,uSolidError;
uniform highp isampler2D uSolidPatch,uSolidTileHeads,uSolidTileIDs;
uniform ivec4 uSolidTileSize;
uniform ivec4 uSolidWork; // simplex parts, barycentric vertices, prism vertices, transparency layers
uniform int uSolidLODPatches;
uniform highp sampler2DArray uSolidHits;
uniform int uSolidHitLayers;
uniform ivec3 uSolidFineSize;
uniform highp isampler2D uSolidTriangles,uSolidLinks;
uniform ivec4 uSolidSize; // vertices, frames, nodes, temporal blocks
uniform ivec4 uSolidCounts; // triangles, block frames, cut first triangle, cut nodes
uniform vec4 uSolidTime; // first tau, dt, camera phase, gamma-1
uniform int uSolidFrame,uSolidColor,uSolidAxis,uSolidSide,uSolidLoops;
uniform vec4 uSolidCut; // position, fraction between layers, opacity, enabled
uniform vec2 uSolidRange,uSolidMotion; // center speed, angular speed
uniform vec4 uSolidGeometry; // radius, exit X, entry X, axial roll
bool solidDirect=false;bool solidNearest=false;float solidOpacity=1.;vec3 solidColor,solidNormal;vec4 solidU;
ivec3 solidIDs;int solidFrame,solidPart,solidChart,solidLOD,solidTriangle;vec4 solidWeights;
vec3 solidAccum=vec3(0.);float solidTransmission=1.,solidRayLimit=FAR,solidLODFootprint=0.,solidLODDistance=0.;
vec4 esTex(highp sampler2D tex,int i){ivec2 sz=textureSize(tex,0);return texelFetch(tex,ivec2(i%sz.x,i/sz.x),0);}
ivec4 esInt(highp isampler2D tex,int i){ivec2 sz=textureSize(tex,0);return texelFetch(tex,ivec2(i%sz.x,i/sz.x),0);}
vec4 esNode(int id,int frame){if(id<uSolidSize.x)return esTex(uSolidQ,frame*uSolidSize.x+id);ivec2 link=esInt(uSolidLinks,id-uSolidSize.x).xy;return mix(esTex(uSolidQ,frame*uSolidSize.x+link.x),esTex(uSolidQ,frame*uSolidSize.x+link.y),uSolidCut.y);}
vec3 esMaterial(int id){if(id<uSolidSize.x)return esTex(uSolidMaterial,id).xyz;ivec2 link=esInt(uSolidLinks,id-uSolidSize.x).xy;return mix(esTex(uSolidMaterial,link.x).xyz,esTex(uSolidMaterial,link.y).xyz,uSolidCut.y);}
float esStress(int id,int frame){if(id<uSolidSize.x)return esTex(uSolidStress,frame*uSolidSize.x+id).x;ivec2 link=esInt(uSolidLinks,id-uSolidSize.x).xy;return mix(esTex(uSolidStress,frame*uSolidSize.x+link.x).x,esTex(uSolidStress,frame*uSolidSize.x+link.y).x,uSolidCut.y);}
vec4 esEvent(vec3 q,int f,int chart){float tau=uSolidTime.x+float(f)*uSolidTime.y,t=float(f-uSolidFrame),L=HALFPI*uParams.z;if(chart==2)return vec4(q,t);if(chart==0)return vec4(q.x+uSolidGeometry.y,q.y,uParams.y-L-q.z,t);
 if(uSolidGeometry.w>.5){float a=tau*uSolidMotion.y,cs=cos(a),sn=sin(a);return vec4(uSolidGeometry.z-q.x*cs-q.y*sn,-q.x*sn+q.y*cs,uParams.y+q.z-L,t);}
 float gamma=1.+uSolidTime.w,angle=gamma*tau*uSolidMotion.y,z=uParams.y+q.z-L,cs=cos(angle),sn=sin(angle);return vec4((uSolidGeometry.x+q.x)*cs-gamma*z*sn,q.y,-(uSolidGeometry.x+q.x)*sn-gamma*z*cs,t+(uSolidTime.w*tau+gamma*uSolidMotion.x*uInvC*uInvC*z)/uSolidTime.y);
}
// Branch-free four-dimensional slab clipping. A zero direction is handled
// explicitly; no 0*infinity and no loop with four dependent divisions.
bool esBox(vec4 X,vec4 K,vec4 lo,vec4 hi,float limit,out float enter,out float leave){
 bvec4 zero=lessThan(abs(K),vec4(1.e-25));
 if(any(greaterThan(lo,hi))||any(bvec4(zero.x&&(X.x<lo.x||X.x>hi.x),zero.y&&(X.y<lo.y||X.y>hi.y),zero.z&&(X.z<lo.z||X.z>hi.z),zero.w&&(X.w<lo.w||X.w>hi.w)))){enter=0.;leave=-1.;return false;}
 vec4 inv=1./mix(K,vec4(1.),zero),a=(lo-X)*inv,b=(hi-X)*inv;
 vec4 near=mix(min(a,b),vec4(-FAR),zero),far=mix(max(a,b),vec4(FAR),zero);
 enter=max(0.,max(max(near.x,near.y),max(near.z,near.w)));
 leave=min(limit,min(min(far.x,far.y),min(far.z,far.w)));return leave>=enter;
}

vec4 esCross(vec4 a,vec4 b,vec4 c){return vec4(dot(a.yzw,cross(b.yzw,c.yzw)),-dot(a.xzw,cross(b.xzw,c.xzw)),dot(a.xyw,cross(b.xyw,c.xyw)),-dot(a.xyz,cross(b.xyz,c.xyz)));}
vec3 esDrop(vec4 v,int j){return j==0?v.yzw:j==1?v.xzw:j==2?v.xyw:v.xyz;}
// Each prism simplex contains one material worldline edge g. Eliminate its
// time coordinate first: the remaining problem is one ordinary 3D ray/plane
// intersection, with analytic barycentric inequalities. No matrix inversion.
bool esSimplex(int part,vec4 X,vec4 K,vec4 A,vec4 B,vec4 C,vec4 D,float limit,out float hit,out vec4 weights,out vec3 normal){
 vec4 e,f,g;if(part==0){e=B-A;f=C-A;g=D-C;}else if(part==1){e=B-A;f=D-C;g=C-B;}else{e=C-B;f=D-B;g=B-A;}
 if(!(g.w>1.e-12))return false;vec3 velocity=g.xyz/g.w,ep=e.xyz-velocity*e.w,fp=f.xyz-velocity*f.w,r=(X-A).xyz-velocity*(X.w-A.w),dir=K.xyz-velocity*K.w,h=cross(dir,fp);float det=dot(ep,h),scale=length(ep)*length(h);if(!(scale>1.e-30)||abs(det)<1.e-8*scale)return false;
 float alpha=dot(r,h)/det;vec3 crossR=cross(r,ep);float beta=dot(dir,crossR)/det;hit=dot(fp,crossR)/det;if(hit<1.e-6||hit>=limit)return false;float u=(X.w-A.w+hit*K.w-alpha*e.w-beta*f.w)/g.w;
 weights=part==0?vec4(1.-alpha-beta,alpha,beta-u,u):part==1?vec4(1.-alpha,alpha-u,u-beta,beta):vec4(1.-u,u-alpha-beta,alpha,beta);normal=cross(ep,fp);return all(greaterThanEqual(weights,vec4(-2.e-5)))&&all(lessThanEqual(weights,vec4(1.00002)));
}
vec3 esPalette(float value,float range){float x=clamp(value/max(range,1.e-30),0.,1.);return clamp(vec3(1.5-abs(4.*x-3.),1.5-abs(4.*x-2.),1.5-abs(4.*x-1.)),0.,1.);}
int esPatchID(int tile,int i){return esInt(uSolidPatch,tile*7+i/4)[i%4];}
ivec3 esSort(ivec3 v){if(v.x>v.y)v.xy=v.yx;if(v.y>v.z)v.yz=v.zy;if(v.x>v.y)v.xy=v.yx;return v;}
void esFields(int tile,vec3 material,int frame,float timeMix,out float strain,out float stress){int p0=esPatchID(tile,0),px=esPatchID(tile,4),py=esPatchID(tile,20);vec3 origin=esMaterial(p0),u=esMaterial(px)-origin,v=esMaterial(py)-origin;vec2 uv=clamp(vec2(dot(material-origin,u)/dot(u,u),dot(material-origin,v)/dot(v,v))*4.,vec2(0.),vec2(3.99999));ivec2 cell=ivec2(floor(uv));uv=fract(uv);strain=0.;stress=0.;for(int j=0;j<uSolidWork.y;j++){int x=j%2,y=j/2,id=esPatchID(tile,cell.x+x+5*(cell.y+y));float weight=(x==0?1.-uv.x:uv.x)*(y==0?1.-uv.y:uv.y);if(uSolidColor==2)strain+=weight*mix(esNode(id,frame).w,esNode(id,frame+1).w,timeMix);if(uSolidColor==1)stress+=weight*mix(esStress(id,frame),esStress(id,frame+1),timeMix);}}
void esCandidate(int part,vec4 X,vec4 K,vec4 a,vec4 b,vec4 c,vec4 d,vec4 z,int chart,inout float best){float hit;vec4 w;vec3 normal;if(!esSimplex(part,X,K,a,b,c,d,best,hit,w,normal))return;float s=dot(z,w),L=HALFPI*uParams.z;if(chart==0&&s> -L+2.e-6||chart==1&&s<L-2.e-6||chart==2&&abs(s)>L+2.e-6)return;solidPart=part;solidWeights=w;solidNormal=normal;best=hit;}
void esTriangle(int tri,ivec3 ids,int lod,int frame,int chart,vec4 X,vec4 K,inout float best){
 vec3 qa=esNode(ids.x,frame).xyz,qb=esNode(ids.y,frame).xyz,qc=esNode(ids.z,frame).xyz,qd=esNode(ids.x,frame+1).xyz,qe=esNode(ids.y,frame+1).xyz,qf=esNode(ids.z,frame+1).xyz;float L=HALFPI*uParams.z,qmin=min(min(qa.z,qb.z),min(min(qc.z,qd.z),min(qe.z,qf.z))),qmax=max(max(qa.z,qb.z),max(max(qc.z,qd.z),max(qe.z,qf.z)));if(chart==0&&qmin> -L||chart==1&&qmax<L||chart==2&&(qmin>L||qmax< -L))return;
 vec4 a=esEvent(qa,frame,chart),b=esEvent(qb,frame,chart),c=esEvent(qc,frame,chart),d=esEvent(qd,frame+1,chart),e=esEvent(qe,frame+1,chart),f=esEvent(qf,frame+1,chart),low=min(min(a,b),min(min(c,d),min(e,f))),high=max(max(a,b),max(max(c,d),max(e,f)));float enter,leave;if(!esBox(X,K,low-vec4(2.e-5),high+vec4(2.e-5),best,enter,leave))return;
 float before=best;
 for(int part=0;part<uSolidWork.x;part++){
  vec4 B=part==2?d:b,C=part==0?c:e,z=part==0?vec4(qa.z,qb.z,qc.z,qf.z):part==1?vec4(qa.z,qb.z,qe.z,qf.z):vec4(qa.z,qd.z,qe.z,qf.z);
  esCandidate(part,X,K,a,B,C,f,z,chart,best);
 }
 if(best<before){solidIDs=ids;solidFrame=frame;solidChart=chart;solidLOD=lod;solidTriangle=tri;solidNearest=true;nearestRow=0;}
}
// Fetch attributes and the emitting material frame only for the final hit.
void esFinish(vec4 X,vec4 K,float hit){int frame=solidFrame,chart=solidChart;ivec3 ids=solidIDs;vec4 w=solidWeights;ivec4 ix=solidPart==0?ivec4(0,1,2,5):solidPart==1?ivec4(0,1,4,5):ivec4(0,3,4,5);vec3 material=vec3(0.),pos=vec3(0.),tw=vec3(0.);float strain=0.,stress=0.,timeMix=0.;for(int j=0;j<uSolidWork.y;j++){int k=ix[j],id=ids[k%3],f=frame+k/3;vec4 q=esNode(id,f);material+=w[j]*esMaterial(id);pos+=w[j]*q.xyz;strain+=w[j]*q.w;if(uSolidColor==1)stress+=w[j]*esStress(id,f);tw[k%3]+=w[j];timeMix+=w[j]*float(k/3);}
 if(solidLOD>=0&&(uSolidColor==1||uSolidColor==2))esFields(solidLOD,material,frame,timeMix,strain,stress);bool cut=solidTriangle>=uSolidCounts.z;solidOpacity=!cut&&uSolidCut.w>.5&&float(uSolidSide)*(material[uSolidAxis]-uSolidCut.x)>1.e-6?uSolidCut.z:1.;
 // Parameterize the material FACE. Its constant normal coordinate lies on a
 // checker boundary (+/- .44): flooring its interpolated value flipped the
 // entire face between the two colours at individual floating-point ULPs.
 // The undeformed triangle also gives a stable projection for cut surfaces.
 if(uSolidColor==0||uSolidColor==3){vec3 ma=esMaterial(ids.x),n=abs(cross(esMaterial(ids.y)-ma,esMaterial(ids.z)-ma));vec2 uv=n.x>=n.y&&n.x>=n.z?material.yz:n.y>=n.z?material.xz:material.xy;float ck=mod(floor((uv.x+.44)/.11)+floor((uv.y+.44)/.11),2.);if(uSolidColor==3){vec2 p=(uv+.44)/.11,d=abs(fract(p+.5)-.5),aa=max(fwidth(p),vec2(.002));float line=1.-min(smoothstep(aa.x,2.*aa.x,d.x),smoothstep(aa.y,2.*aa.y,d.y));solidColor=mix(vec3(.68,.82,.86),vec3(.025,.09,.12),line);}else solidColor=mix(vec3(.22,.35,.43),vec3(.88,.93,.94),ck);}else solidColor=esPalette(uSolidColor==1?stress:strain,uSolidColor==1?uSolidRange.x:uSolidRange.y);
 if((uSolidColor==1||uSolidColor==2)||uRadiometry<=0.||(!uDoppler&&!uColorShift)){solidU=vec4(1.,0.,0.,0.);solidNormal=normalize(solidNormal);return;}vec4 velocity=vec4(0.);for(int j=0;j<uSolidWork.x;j++)velocity+=tw[j]*(esEvent(esNode(ids[j],frame+1).xyz,frame+1,chart)-esEvent(esNode(ids[j],frame).xyz,frame,chart));float dt=velocity.w*uSolidTime.y;vec3 beta=velocity.xyz*(uInvC/dt);
 #ifndef ES_EXTERNAL_ONLY
 if(chart==2){PG G=pgMetric(0,1,vec4(((X.w+hit*K.w)*uSolidTime.y-uSolidTime.z)/uInvC,pos));vec4 v=pgFrame(G,vec4(1.,beta));solidU=v/sqrt(max(1.e-16,-pmDot(v,v)));}else
 #endif
 solidU=vec4(1.,beta)*inversesqrt(max(1.e-16,1.-dot(beta,beta)));solidNormal=normalize(solidNormal);
}
void esLeaf(int chart,int node,vec4 meta,vec4 X,vec4 K,float lo,float hi,inout float best){
   int start=int(-meta.x-.5),count=int(meta.y+.5),frameStart=int(meta.w+.5);float ta=X.w+lo*K.w,tb=X.w+hi*K.w,tmin=min(ta,tb),tmax=max(ta,tb);if(chart==1){int internal=2*uSolidFineSize.x+node;float za=esTex(uSolidFine,3*internal).z+uParams.y-HALFPI*uParams.z,zb=esTex(uSolidFine,3*internal+1).z+uParams.y-HALFPI*uParams.z,gamma=1.+uSolidTime.w,off=uSolidTime.w*(uSolidTime.x+float(uSolidFrame)*uSolidTime.y)/uSolidTime.y,scale=gamma*uSolidMotion.x*uInvC*uInvC/uSolidTime.y;tmin=(tmin-off-scale*zb)/gamma;tmax=(tmax-off-scale*za)/gamma;}
   int fa=max(frameStart,uSolidFrame+int(floor(tmin-2.e-4))),fb=min(min(frameStart+uSolidFineSize.z,uSolidSize.y-1),uSolidFrame+int(floor(tmax+2.e-4))+1);for(int f=fa;f<fb;f++){int tile=start/32;float error=tile<uSolidLODPatches?max(esTex(uSolidError,f*uSolidLODPatches+tile).x,esTex(uSolidError,(f+1)*uSolidLODPatches+tile).x):FAR;bool coarse=(count==0||count==32)&&tile<uSolidLODPatches&&8.*error<solidLODFootprint*max(.01,solidLODDistance+lo);if(coarse){int inner=2*uSolidFineSize.x+node;float zmin=esTex(uSolidFine,3*inner).z,zmax=esTex(uSolidFine,3*inner+1).z,L=HALFPI*uParams.z;coarse=chart==0?zmax< -L-error:chart==1?zmin>L+error:false;}for(int j=0;j<(coarse?2:count);j++){
  ivec3 ids=coarse?esSort(ivec3(esPatchID(tile,0),esPatchID(tile,j==0?4:24),esPatchID(tile,j==0?24:20))):esInt(uSolidTriangles,start+j).xyz;
  esTriangle(coarse?start:start+j,ids,coarse?tile:-1,f,chart,X,K,best);
 }}
}
bool esCoarse(int chart,int node,vec4 meta,float lo){if(meta.y>=0.||solidLODFootprint==0.||chart==2)return false;int tile=int(-meta.y-.5)/32;if(tile>=uSolidLODPatches)return false;float bound=solidLODFootprint*max(.01,solidLODDistance+lo)/8.,error=0.;int frame=int(meta.w+.5);for(int j=0;j<=uSolidFineSize.z;j++)error=max(error,esTex(uSolidError,min(frame+j,uSolidSize.y-1)*uSolidLODPatches+tile).x);if(error>=bound)return false;int inner=2*uSolidFineSize.x+node;float zmin=esTex(uSolidFine,3*inner).z,zmax=esTex(uSolidFine,3*inner+1).z,L=HALFPI*uParams.z;return chart==0?zmax< -L-error:zmin>L+error;}
void esTileBranch(int chart,int node,vec4 meta,vec4 X,vec4 K,float lo,float hi,inout float best){if(meta.x<0.){esLeaf(chart,node,meta,X,K,lo,hi,best);return;}if(esCoarse(chart,node,meta,lo)){esLeaf(chart,node,vec4(meta.y,0.,meta.z,meta.w),X,K,lo,hi,best);return;}int end=int(meta.z+.5);node++;for(int visit=0;visit<8;visit++){if(node>=end)break;int ref=chart*uSolidFineSize.x+node;vec4 low=esTex(uSolidFine,3*ref),high=esTex(uSolidFine,3*ref+1),info=esTex(uSolidFine,3*ref+2);low.w=(low.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);high.w=(high.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);float a,b;if(!esBox(X,K,low,high,best,a,b)){node=int(info.z+.5);continue;}if(info.x>=0.){node++;continue;}esLeaf(chart,node,info,X,K,a,b,best);node=int(info.z+.5);}}
// Exact first-segment intersections, rasterized once per view. Distances are
// measured from the original eye, including after transparent continuation.
// Exhausting the depth layers falls back to the hierarchy, never to a miss.
int esCachePick(vec4 X,vec4 K,float best,out ivec3 record){
 record=ivec3(0);if(!solidDirect||uSolidHitLayers==0)return 0;
 float traveled=dot(X.xyz-uCamQ,K.xyz)/dot(K.xyz,K.xyz);ivec2 pixel=ivec2(gl_FragCoord.xy-uViewOrigin);
 for(int layer=0;layer<uSolidHitLayers;layer++){
  vec4 h=texelFetch(uSolidHits,ivec3(pixel,layer),0);
  if(h.x>FAR*.5)return 1;
  float t=h.x-traveled;if(t<1.e-6)continue;if(t>=best)return 1;
  record=ivec3(h.yzw+vec3(.5));return 2;
 }
 return 0;
}
bool esCached(vec4 X,vec4 K,inout float best){
 ivec3 record;int result=esCachePick(X,K,best,record);if(result!=2)return result==1;
 float before=best;esTriangle(record.x,esInt(uSolidTriangles,record.x).xyz,-1,record.y,record.z,X,K,best);return best<before;
}
void esQuery(int sceneChart,vec3 ro,vec3 rd,float rayTime,float rayDT,inout float best){if(sceneChart==2||sceneChart>2||rayPair!=0&&sceneChart!=0)return;vec4 X=vec4(ro,(uSolidTime.z+rayTime*uInvC)/uSolidTime.y),K=vec4(rd,rayDT*uInvC/uSolidTime.y);int first=sceneChart==0?0:2,last=sceneChart==0?1:2;
 if(esCached(X,K,best))return;
 if(solidDirect&&uSolidTileSize.w!=0){ivec2 cell=ivec2((gl_FragCoord.xy-uViewOrigin)/float(uSolidTileSize.z));int tile=cell.x+uSolidTileSize.x*cell.y;ivec2 header=esInt(uSolidTileHeads,tile).xy;for(int j=0;j<header.y;j++){int ref=esInt(uSolidTileIDs,(header.x+j)/4)[(header.x+j)%4],chart=ref/uSolidFineSize.x,node=ref%uSolidFineSize.x;vec4 low=esTex(uSolidFine,3*ref),high=esTex(uSolidFine,3*ref+1),meta=esTex(uSolidFine,3*ref+2);low.w=(low.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);high.w=(high.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);float lo,hi;if(esBox(X,K,low,high,best,lo,hi))esTileBranch(chart,node,meta,X,K,lo,hi,best);}return;}
 for(int chart=first;chart<=last;chart++){int node=0,offset=chart*uSolidFineSize.x;
  for(int visit=0;visit<uSolidLoops;visit++){if(node>=uSolidFineSize.x)break;vec4 low=esTex(uSolidFine,3*(offset+node)),high=esTex(uSolidFine,3*(offset+node)+1),meta=esTex(uSolidFine,3*(offset+node)+2);low.w=(low.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);high.w=(high.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);float lo,hi;if(!esBox(X,K,low,high,best,lo,hi)){node=int(meta.z+.5);continue;}if(meta.x>=0.){if(!esCoarse(chart,node,meta,lo)){node++;continue;}meta=vec4(meta.y,0.,meta.z,meta.w);}
   esLeaf(chart,node,meta,X,K,lo,hi,best);node=int(meta.z+.5);
  }
 }

}
void esSurface(int sceneChart,vec3 ro,vec3 rd,float rayTime,float rayDT,inout float best){esQuery(sceneChart,ro,rd,rayTime,rayDT,best);if(solidNearest)esFinish(vec4(ro,(uSolidTime.z+rayTime*uInvC)/uSolidTime.y),vec4(rd,rayDT*uInvC/uSolidTime.y),best);}
bool esDataColor(){return solidNearest&&(uSolidColor==1||uSolidColor==2);}
void esShade(vec4 K,float rayScale,out vec3 color,out float sourceEnergy){float light=.32+.68*abs(dot(solidNormal,normalize(vec3(-.4,.85,.3))));color=solidColor*light;sourceEnergy=(uSolidColor==1||uSolidColor==2)?1.:emitterFrequency(K,solidU,rayScale);}
