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
