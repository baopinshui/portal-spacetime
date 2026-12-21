// Use the original v3.3 plate and glyph distances. The label shares
// the braking frame and the local proper-time scale of its mouth.
void lateLabel(int row,vec4 X,vec4 K,inout float best){
 vec3 offset=obj(row,14).xyz;
 for(int j=0;j<=1;j++){
   vec4 Y=liftX(X,-j),D=magn(-j)*liftK(K,-j);
   if(Y.x<tc(8.95))continue;
   float a,b;
   if(!boxInterval(Y.yzw-vec3(0.,0.,5.7),D.yzw,vec3(.25,2.8,.34),a,b))continue;
   a=max(a,0.);b=min(best,min(b,(tc(8.97)-Y.x)/D.x));
   for(int it=0;it<112;it++){
     if(a>b||a>=best)break;
     float beta;vec4 P=Y+a*D,E=properEvent(P,beta);
     if(E.x<tc(9.)/qGamma())break;
     vec2 sc=bore(E.x);float ratio=sc.x*uScaleMap[1].y;
     vec3 pos=E.yzw*vec3(-1.,1.,-1.)/ratio-offset;
     PD hit=pmBoxDistance(pos,obj(row,5).xyz);
     if(hit.d<.004)hit=pmMarkerDistance(row,pos);
     if(hit.d<1.5e-5){
       if(bank(1,P)!=j)break;
       vec3 u=E.yzw*(sc.y/sc.x);
       vec4 U=boostZ(vec4(1.,u),beta)*inversesqrt(1.-dot(u,u));
       nearestRow=row;nearestAttached=true;nearestAttachedGlyph=hit.glyph;
       nearestPosition=pos;nearestNormal=hit.n;nearestReading=E.x;
       nearestDirection=boostZ(D,-beta).yzw*vec3(-1.,1.,-1.);
       nearestAttachedU=liftK(U,j)*magn(j);best=a;break;
     }
     a+=hit.d*ratio*.61/(-D.x);
   }
 }
}


