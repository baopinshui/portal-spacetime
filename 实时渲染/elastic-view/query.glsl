// A single iterator owns tree, frame and triangle cursors. The expensive
// simplex kernel has ONE call site, shared by cache recovery and BVH queries.
// Inlining nested leaf/frame/triangle functions in FXC multiplies register
// liveness and makes both compilation and first execution disproportionately slow.
void esQuery(int sceneChart,vec3 ro,vec3 rd,float rayTime,float rayDT,inout float best){
 if(sceneChart==2||sceneChart>2||rayPair!=0&&sceneChart!=0)return;
 vec4 X=vec4(ro,(uSolidTime.z+rayTime*uInvC)/uSolidTime.y),K=vec4(rd,rayDT*uInvC/uSolidTime.y);
 ivec3 cached;int cache=esCachePick(X,K,best,cached);if(cache==1)return;
 int chart=sceneChart==0?0:2,last=sceneChart==0?1:2,node=0,visits=0;
 int frame=0,endFrame=0,start=0,count=0,leaf=0,index=0,triangles=0,tile=0;
 float near=0.;bool coarse=false;
 while(cache==2||chart<=last){
  int tri,hitFrame,hitChart,lod;ivec3 ids;
  if(cache==2){tri=cached.x;hitFrame=cached.y;hitChart=cached.z;lod=-1;ids=esInt(uSolidTriangles,tri).xyz;}
  else if(index<triangles){
   tri=coarse?start:start+index;hitFrame=frame-1;hitChart=chart;lod=coarse?tile:-1;
   ids=coarse?esSort(ivec3(esPatchID(tile,0),esPatchID(tile,index==0?4:24),esPatchID(tile,index==0?24:20))):esInt(uSolidTriangles,tri).xyz;
   index++;
  }else if(frame<endFrame){
   float error=tile<uSolidLODPatches?max(esTex(uSolidError,frame*uSolidLODPatches+tile).x,esTex(uSolidError,(frame+1)*uSolidLODPatches+tile).x):FAR;
   coarse=(count==0||count==32)&&tile<uSolidLODPatches&&8.*error<solidLODFootprint*max(.01,solidLODDistance+near);
   if(coarse){int inner=2*uSolidFineSize.x+leaf;float zmin=esTex(uSolidFine,3*inner).z,zmax=esTex(uSolidFine,3*inner+1).z,L=HALFPI*uParams.z;coarse=chart==0?zmax< -L-error:chart==1?zmin>L+error:false;}
   triangles=coarse?2:count;index=0;frame++;continue;
  }else{
   if(node>=uSolidFineSize.x||visits>=uSolidLoops){chart++;node=0;visits=0;continue;}
   visits++;int ref=chart*uSolidFineSize.x+node;
   vec4 low=esTex(uSolidFine,3*ref),high=esTex(uSolidFine,3*ref+1),meta=esTex(uSolidFine,3*ref+2);
   low.w=(low.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);high.w=(high.w-uSolidTime.x)/uSolidTime.y-float(uSolidFrame);
   float lo,hi;if(!esBox(X,K,low,high,best,lo,hi)){node=int(meta.z+.5);continue;}
   if(meta.x>=0.){if(!esCoarse(chart,node,meta,lo)){node++;continue;}meta=vec4(meta.y,0.,meta.z,meta.w);}
   leaf=node;node=int(meta.z+.5);near=lo;start=int(-meta.x-.5);count=int(meta.y+.5);tile=start/32;
   int begin=int(meta.w+.5);float ta=X.w+lo*K.w,tb=X.w+hi*K.w,tmin=min(ta,tb),tmax=max(ta,tb);
   if(chart==1){
    int internal=2*uSolidFineSize.x+leaf;
    float za=esTex(uSolidFine,3*internal).z+uParams.y-HALFPI*uParams.z,zb=esTex(uSolidFine,3*internal+1).z+uParams.y-HALFPI*uParams.z;
    float gamma=1.+uSolidTime.w,off=uSolidTime.w*(uSolidTime.x+float(uSolidFrame)*uSolidTime.y)/uSolidTime.y,scale=gamma*uSolidMotion.x*uInvC*uInvC/uSolidTime.y;
    tmin=(tmin-off-scale*zb)/gamma;tmax=(tmax-off-scale*za)/gamma;
   }
   frame=max(begin,uSolidFrame+int(floor(tmin-2.e-4)));endFrame=min(min(begin+uSolidFineSize.z,uSolidSize.y-1),uSolidFrame+int(floor(tmax+2.e-4))+1);
   triangles=index=0;continue;
  }
  float before=best;esTriangle(tri,ids,lod,hitFrame,hitChart,X,K,best);
  if(cache==2){cache=0;if(best<before)return;}
 }
}
