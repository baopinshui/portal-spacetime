uniform int uRimEnabled,uRimNodes,uRimRootCount,uRimRootOffset,uRimRoots[80];
uniform vec3 uRimTime; // observer seconds, first/last VALID saved seconds
uniform highp sampler2D uRimPlanes;
uniform highp sampler2D uRimSlices;
uniform highp sampler2D uRimGrid;
uniform int uRimBins;
bool rmValid(int chart,vec4 label,vec3 q){
 float L=HALFPI*uParams.z;
 if(chart==0)return label.x<=-L+2.e-6;
 if(chart==1)return label.x>=L-2.e-6;
 if(abs(label.x)>L+2.e-6)return false;
 if(chart==2||chart==3)return label.z<=2.e-6&&(chart==2?label.y>=-2.e-6:label.y<=2.e-6)&&dot(q.xy,q.xy)<=uParams.x*uParams.x+4.e-6;
 return label.z>=-2.e-6&&abs(q.y)<=HALFPI+2.e-6;
}
void rmQuery(int sceneChart,vec3 ro,vec3 rd,float rayTime,float rayDT,inout float best){
 if(sceneChart>3||rayPair!=0&&sceneChart!=0||uRimNodes==0)return;
 vec4 X=vec4(ro,uRimTime.x+rayTime*uInvC),K=vec4(rd,rayDT*uInvC);
 if(sceneChart==3)X.z=mod(X.z+PI,2.*PI)-PI;
 if(matCurve)matPrepare(uInvC);
 int first=sceneChart==0?0:sceneChart+1,last=sceneChart==0?1:first;
 int winner=-1,winPart=0;vec4 winWeights;vec3 winNormal;
 ivec2 list=materialTile();int countRoots=list.y<0?uRimRootCount:list.y;
 for(int root=0;root<countRoots;root++){
  int chart,node,end,bank=-1,bin=-1;vec2 interval;
  ivec3 cell,dim,advance;vec3 next,deltaCell;int gridBase=0;float cellEntry=0.,gridEnd=0.;
  if(list.y>=0){
   vec4 entry=esTex(uMaterialTiles,list.x+root);
   if(entry.w>best+length(ro-uCamQ)+2.e-5*max(1.,entry.w))break;
   ivec3 ref=ivec3(entry.xyz);node=ref.x;end=ref.y;chart=ref.z;
  }else{
   chart=root%5;if(chart<first||chart>last)continue;
   node=uRimRoots[root];if(node<0)continue;end=int(esTex(uSolidFine,3*node+2).z+.5);
   if(uRimBins>0){
    vec4 lo=esTex(uSolidFine,3*node),hi=esTex(uSolidFine,3*node+1);
    float t0,t1;if(!esBox(X,K,lo,hi,best,t0,t1))continue;
    vec2 timeRange=matCurve?X.w+vec2(matLow.w,matHigh.w):X.w+K.w*vec2(t0,t1);
    interval=vec2(lo.w,hi.w);float pad=5.e-7*max(1.,max(abs(lo.w),abs(hi.w)));
    vec2 bounds=vec2(min(timeRange.x,timeRange.y)-pad,max(timeRange.x,timeRange.y)+pad);
    if(hi.w>lo.w){
     vec2 range=clamp((bounds-lo.w)*float(uRimBins)/(hi.w-lo.w),0.,float(uRimBins));
     int b=min(int(.5*(range.x+range.y)),uRimBins-1);
     if(range.x>=float(b)-.05&&range.y<=float(b+1)+.05){bin=b;bank=uRimNodes*b;}
    }
    if(bank>=0&&chart<2&&!matCurve){
     int header=2*((root+uRimRootOffset)*uRimBins+bin);vec4 base=esTex(uRimGrid,header);
     if(base.w>0.){
      vec4 desc=esTex(uRimGrid,header+1);dim=ivec3(desc.xyz);gridBase=int(desc.w);
      vec4 low=esTex(uRimSlices,2*(bank+node)),high=esTex(uRimSlices,2*(bank+node)+1);
      if(!esBox(X,K,vec4(low.xyz,interval.x),vec4(high.xyz,interval.y),best,cellEntry,gridEnd))continue;
      cell=clamp(ivec3(floor((X.xyz-base.xyz+cellEntry*K.xyz)/base.w)),ivec3(0),dim-1);advance=ivec3(sign(K.xyz));
      vec3 edge=base.xyz+(vec3(cell)+step(vec3(0.),K.xyz))*base.w;
      bvec3 parallel=equal(K.xyz,vec3(0.));vec3 inv=1./mix(K.xyz,vec3(1.),parallel);
      next=mix((edge-X.xyz)*inv,vec3(FAR),parallel);deltaCell=base.w*abs(inv);
     }
    }
   }
  }
  for(int visit=0;visit<uRimNodes;visit++){
   int begin,count;
   if(gridBase>0){
    if(any(lessThan(cell,ivec3(0)))||any(greaterThanEqual(cell,dim))||cellEntry>min(best,gridEnd)+2.e-5*max(1.,abs(cellEntry)))break;
    vec2 span=esTex(uRimGrid,gridBase+cell.x+dim.x*(cell.y+dim.y*cell.z)).xy;
    begin=int(span.x);count=int(span.y);
    int axis=next.x<=next.y&&next.x<=next.z?0:next.y<=next.z?1:2;
    cellEntry=next[axis];cell[axis]+=advance[axis];next[axis]+=deltaCell[axis];
   }else{
   if(node>=end)break;
   vec4 low,high;
   if(bank>=0){
    low=esTex(uRimSlices,2*(bank+node));high=esTex(uRimSlices,2*(bank+node)+1);low.w=interval.x;high.w=interval.y;
   }else{low=esTex(uSolidFine,3*node);high=esTex(uSolidFine,3*node+1);}
   vec4 meta=esTex(uSolidFine,3*node+2);float enter,leave;
   if(!esBox(X,K,low,high,best,enter,leave)){node=int(meta.z+.5);continue;}
   count=int(meta.y+.5);if(count==0){node++;continue;}
   begin=int(meta.x+.5);node=int(meta.z+.5);
   }
   for(int j=0;j<count;j++){
    int tri=begin+j;if(gridBase>0)tri=int(esTex(uRimGrid,tri>>2)[tri&3]);int base=6*tri;
    vec4 a=esTex(uSolidQ,base),delta=X-a;float dt=esTex(uSolidQ,base+3).w-a.w;
    float radius=esTex(uSolidStress,base).w;
    if(radius>0.){
     vec3 c0=esTex(uSolidQ,base+2).xyz,c1=esTex(uSolidQ,base+5).xyz;
     vec3 velocity=(c1-c0)/dt,offset=X.xyz-c0-velocity*(X.w-a.w),v=K.xyz-velocity*K.w;
     float vv=dot(v,v);if(vv==0.)continue;
     float mid=-dot(offset,v)/vv;vec3 perpendicular=offset+mid*v;
     float h2=radius*radius-dot(perpendicular,perpendicular);if(h2<0.)continue;
     float halfChord=sqrt(h2/vv);
     for(int side=0;side<2;side++){
      float u=mid+(side==0?-halfChord:halfChord),event=X.w+u*K.w,t=(event-a.w)/dt;
      if(u<1.e-6||u>=best||t<0.||t>1.||event<uRimTime.y||event>uRimTime.z)continue;
      best=u;winner=tri;winPart=2;winWeights=vec4(1.-t,t,0.,0.);winNormal=normalize(perpendicular+(u-mid)*v);
     }
     continue;
    }
    for(int part=0;part<3;part++){
     int row=9*tri+3*part;vec4 plane=esTex(uRimPlanes,row);
     float offset=dot(plane,delta);vec3 roots;int n;
     if(matCurve){
      vec4 poly=vec4(offset,dot(plane,matC1),dot(plane,matC2),dot(plane,matC3));
      float u=min(1.,best/matLength);vec3 c=poly.yzw*vec3(u,u*u,u*u*u);
      vec4 control=offset+vec4(0.,c.x/3.,(2.*c.x+c.y)/3.,dot(c,vec3(1.)));
      float pad=2.e-6*(dot(abs(plane),abs(delta))+dot(abs(c),vec3(1.)));
      if(all(greaterThan(control,vec4(pad)))||all(lessThan(control,vec4(-pad))))continue;
      n=matRoots(poly,roots);
     }else{
      float denom=dot(plane,K);if(denom==0.)continue;
      roots.x=-offset/denom;n=1;
     }
     for(int i=0;i<n;i++){
     float u=roots[i],hit=matCurve?u*matLength:u;
     if(!(hit>=1.e-6&&hit<best)||(matCurve&&u>1.))continue;
     vec4 r=delta+(matCurve?u*(matC1+u*(matC2+u*matC3)):hit*K);
     float alpha=dot(esTex(uRimPlanes,row+1),r),beta=dot(esTex(uRimPlanes,row+2),r),t=r.w/dt;
     vec4 weights=part==0?vec4(1.-alpha-beta,alpha,beta-t,t):part==1?vec4(1.-alpha,alpha-t,t-beta,beta):vec4(1.-t,t-alpha-beta,alpha,beta);
     if(any(lessThan(weights,vec4(-2.e-5)))||any(greaterThan(weights,vec4(1.00002))))continue;
     ivec4 ix=part==0?ivec4(0,1,2,5):part==1?ivec4(0,1,4,5):ivec4(0,3,4,5);
     vec4 label=vec4(0.),point=vec4(0.);for(int k=0;k<4;k++){label+=weights[k]*esTex(uSolidStress,base+ix[k]);point+=weights[k]*esTex(uSolidQ,base+ix[k]);}
     if(point.w<uRimTime.y||point.w>uRimTime.z||!rmValid(chart,label,point.xyz))continue;
     winner=tri;winPart=part;winWeights=weights;winNormal=plane.xyz;best=hit;
     if(matCurve)matBound(u);
     }
    }
   }
  }
 }
 if(winner<0)return;
 int base=6*winner;ivec4 ix=winPart==0?ivec4(0,1,2,5):winPart==1?ivec4(0,1,4,5):ivec4(0,3,4,5);
 vec4 attr=vec4(0.),fields=vec4(0.),point=vec4(0.);vec3 tw=vec3(0.);
 for(int k=0;k<4;k++){int id=base+ix[k];float w=winWeights[k];attr+=w*esTex(uSolidMaterial,id);fields+=w*esTex(uSolidError,id);point+=w*esTex(uSolidQ,id);tw[ix[k]%3]+=w;}
 vec4 velocity=vec4(0.);for(int k=0;k<3;k++)velocity+=tw[k]*(esTex(uSolidQ,base+k+3)-esTex(uSolidQ,base+k));
 vec3 beta=velocity.xyz*(uInvC/velocity.w);vec4 U=vec4(1.,beta);vec3 N=winNormal;
 solidHitK=matCurve?matDerivative(best):vec4(rayDT,rd);
 if(sceneChart!=0){PG G=pgMetric(rayPair,sceneChart,vec4((point.w-uRimTime.x)/uInvC,point.xyz));U=pgFrame(G,U);N/=G.sc;solidHitK=pgFrame(G,solidHitK);}
 float norm=-pmDot(U,U);if(!(norm>0.))return;
 solidU=U*inversesqrt(norm);solidNormal=normalize(N);solidNearest=true;nearestRow=0;solidOpacity=1.;
 if(fields.z>.5)solidColor=(uSolidColor==1||uSolidColor==2)?esPalette(0.,uSolidColor==1?uSolidRange.x:uSolidRange.y):vec3(1.,.48,.12);
 else if(uSolidColor==1)solidColor=esPalette(fields.y,uSolidRange.x);
 else if(uSolidColor==2)solidColor=esPalette(abs(attr.w),uSolidRange.y);
 else if(uSolidColor==4)solidColor=mix(vec3(.16,.65,.85),vec3(1.,.15,.06),fields.x);
 else{
  vec3 ma=esTex(uSolidMaterial,base).xyz,normal=abs(cross(esTex(uSolidMaterial,base+1).xyz-ma,esTex(uSolidMaterial,base+2).xyz-ma));
  vec2 uv=normal.x>=normal.y&&normal.x>=normal.z?attr.yz:normal.y>=normal.z?attr.xz:attr.xy;
  float checker=mod(floor((uv.x+.44)/.11)+floor((uv.y+.44)/.11),2.);solidColor=mix(vec3(.22,.35,.43),vec3(.88,.93,.94),checker);
  if(uSolidColor==3){vec2 p=(uv+.44)/.11,edge=abs(fract(p+.5)-.5),aa=max(fwidth(p),vec2(.002));float line=1.-min(smoothstep(aa.x,2.*aa.x,edge.x),smoothstep(aa.y,2.*aa.y,edge.y));solidColor=mix(vec3(.68,.82,.86),vec3(.025,.09,.12),line);}
 }
}
