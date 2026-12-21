// The transported B plate is evaluated in each admissible chart.
// Keep its rest-frame four-velocity normalized. Its scale is separate.
void dynamicLabel(int row,vec4 X,vec4 K,inout float best){
 vec3 offset=obj(row,14).xyz;
 for(int j=0;j<=1;j++){
   vec4 Y=liftX(X,-j),D=ratioG(-j)*liftK(K,-j);
   if(j==1&&Y.x<tc(2.45))continue;
   float a,b;
   if(!boxInterval(Y.yzw,D.yzw,vec3(.25,2.9,2.85),a,b))continue;
   b=min(best,b);
   for(int it=0;it<128;it++){
     if(a>b||a>=best)break;
     float beta;vec4 P=Y+a*D,E=properEvent(P,beta);
     vec2 sc=atLocal(1,E.x);float ratio=sc.x*uScaleMap[1].y;
     vec3 pos=E.yzw*vec3(-1.,1.,-1.)/ratio-offset;
     PD h=pmBoxDistance(pos,obj(row,5).xyz*1.8);
     if(h.d<.02)h=pmMarkerDistance(row,pos);
     if(h.d*ratio<1.5e-5){
       if((separated(1,E.x)?bank(1,P):0)!=j)break;
       vec3 u=E.yzw*(sc.y/sc.x);
       vec4 U=boostZ(vec4(1.,u),beta)*inversesqrt(1.-dot(u,u));
       nearestRow=row;nearestAttached=true;nearestAttachedGlyph=h.glyph;
       nearestPosition=pos;nearestNormal=h.n;nearestReading=E.x;
       nearestDirection=boostZ(D,-beta).yzw*vec3(-1.,1.,-1.);
       nearestAttachedU=liftK(U,j);labelUnit=ratioG(j);best=a;break;
     }
     a+=h.d*ratio*.65/(-D.x);
   }
 }
}
