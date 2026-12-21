#version 300 es
precision highp float;precision highp int;
const float FAR=1.e20,HALFPI=1.5707963267948966;
int nearestRow;uniform vec3 uParams,uCamQ;uniform vec2 uResolution;uniform float uInvC,uTanHalfFov,uRayMix;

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
uniform vec2 uSolidRange;
bool solidDirect=false;bool solidNearest=false;float solidOpacity=1.;vec3 solidColor,solidNormal;vec4 solidU;
ivec3 solidIDs;int solidFrame,solidPart,solidChart,solidLOD,solidTriangle;vec4 solidWeights;
vec3 solidAccum=vec3(0.);float solidTransmission=1.,solidRayLimit=FAR,solidLODFootprint=0.,solidLODDistance=0.;
vec4 esTex(highp sampler2D tex,int i){ivec2 sz=textureSize(tex,0);return texelFetch(tex,ivec2(i%sz.x,i/sz.x),0);}
ivec4 esInt(highp isampler2D tex,int i){ivec2 sz=textureSize(tex,0);return texelFetch(tex,ivec2(i%sz.x,i/sz.x),0);}
vec4 esNode(int id,int frame){if(id<uSolidSize.x)return esTex(uSolidQ,frame*uSolidSize.x+id);ivec2 link=esInt(uSolidLinks,id-uSolidSize.x).xy;return mix(esTex(uSolidQ,frame*uSolidSize.x+link.x),esTex(uSolidQ,frame*uSolidSize.x+link.y),uSolidCut.y);}
vec3 esMaterial(int id){if(id<uSolidSize.x)return esTex(uSolidMaterial,id).xyz;ivec2 link=esInt(uSolidLinks,id-uSolidSize.x).xy;return mix(esTex(uSolidMaterial,link.x).xyz,esTex(uSolidMaterial,link.y).xyz,uSolidCut.y);}
float esStress(int id,int frame){if(id<uSolidSize.x)return esTex(uSolidStress,frame*uSolidSize.x+id).x;ivec2 link=esInt(uSolidLinks,id-uSolidSize.x).xy;return mix(esTex(uSolidStress,frame*uSolidSize.x+link.x).x,esTex(uSolidStress,frame*uSolidSize.x+link.y).x,uSolidCut.y);}
vec4 esEvent(vec3 q,int f,int chart){float tau=uSolidTime.x+float(f)*uSolidTime.y,t=float(f-uSolidFrame),L=HALFPI*uParams.z;if(chart==2)return vec4(q,t);if(chart==0)return vec4(q.x-10.,q.y,uParams.y-L-q.z,t);
 float gamma=1.+uSolidTime.w,angle=gamma*tau*(.4/3.),z=uParams.y+q.z-L,cs=cos(angle),sn=sin(angle);return vec4((3.+q.x)*cs-gamma*z*sn,q.y,-(3.+q.x)*sn-gamma*z*cs,t+(uSolidTime.w*tau+gamma*.4*uInvC*uInvC*z)/uSolidTime.y);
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


uniform highp isampler2D uSolidInstances;
uniform mat3 uCamRest;
uniform int uSolidInstanceBase;
flat out vec4 ra,rb,rc,rd,re,rf,rz0,rz1;
flat out ivec3 rmeta;
void main(){
 int index=gl_InstanceID+uSolidInstanceBase;
 ivec4 instance=esInt(uSolidInstances,index/192);int local=index%192,tri=instance.x+local%32,f=instance.y+local/32,ch=instance.w;
 if(f>=instance.z){gl_Position=vec4(2.,2.,2.,1.);return;}
 ivec3 ids=esInt(uSolidTriangles,tri).xyz;
 vec3 a=esNode(ids.x,f).xyz,b=esNode(ids.y,f).xyz,c=esNode(ids.z,f).xyz;
 vec3 d=esNode(ids.x,f+1).xyz,e=esNode(ids.y,f+1).xyz,g=esNode(ids.z,f+1).xyz;
 ra=esEvent(a,f,ch);rb=esEvent(b,f,ch);rc=esEvent(c,f,ch);
 rd=esEvent(d,f+1,ch);re=esEvent(e,f+1,ch);rf=esEvent(g,f+1,ch);
 rz0=vec4(a.z,b.z,c.z,d.z);rz1=vec4(e.z,g.z,0.,0.);rmeta=ivec3(tri,f,ch);
 vec4 lo=min(min(ra,rb),min(min(rc,rd),min(re,rf))),hi=max(max(ra,rb),max(max(rc,rd),max(re,rf)));
 vec3 gap=max(max(lo.xyz-uCamQ,uCamQ-hi.xyz),vec3(0.));
 float nearD=length(gap),farD=length(max(abs(lo.xyz-uCamQ),abs(hi.xyz-uCamQ)));
 float phase=uSolidTime.z/uSolidTime.y,ratio=(1.-uRayMix)*uInvC/uSolidTime.y;
 if(phase-ratio*nearD<lo.w-2.e-4||phase-ratio*farD>hi.w+2.e-4){gl_Position=vec4(2.,2.,2.,1.);return;}
 vec2 low=vec2(1.e20),high=vec2(-1.e20);float minZ=1.e20,maxZ=-1.e20;
 for(int j=0;j<uSolidWork.z;j++){
  vec3 p=transpose(uCamRest)*((j==0?ra:j==1?rb:j==2?rc:j==3?rd:j==4?re:rf).xyz-uCamQ);
  minZ=min(minZ,p.z);maxZ=max(maxZ,p.z);
  vec2 xy=p.xy/(p.z*uTanHalfFov)*vec2(1.,uResolution.x/uResolution.y);
  low=min(low,xy);high=max(high,xy);
 }
 if(maxZ<=0.){gl_Position=vec4(2.,2.,2.,1.);return;}
 if(minZ<=1.e-5){low=vec2(-1.);high=vec2(1.);}
 // Conservative rectangles only. The fragment shader intersects the same
 // four-dimensional simplices as the reference; no apparent-mesh flattening.
 low=max(vec2(-1.),low-4./uResolution);high=min(vec2(1.),high+4./uResolution);
 int k=gl_VertexID;vec2 corner=vec2(k==1||k==2||k==4?1.:0.,k==2||k==4||k==5?1.:0.);
 gl_Position=vec4(mix(low,high,corner),0.,1.);
}

