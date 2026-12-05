// One extra transfer output bounds the complete interior curve of a grid ray.
// Include Hermite Bezier controls, not only integration endpoints. Resolver
// rejects a whole cell whenever its expanded beam can touch the material BVH.
function elasticMap(source){let s=source,vertex=s.includes('gl_VertexID');
 s=s.replace('void main(){',`vec3 esBeamLo=vec3(FAR),esBeamHi=vec3(-FAR);bool esBeamUnsafe=false;
 ${vertex?'out':'layout(location=3) out'} vec4 properOutSolid;
 void main(){properOutSolid=vec4(0.,0.,0.,-1.);`);
 s=s.replace('shadeK=(Z-vec4(rayTime,q))/max(dt,1.e-12);',`if(properPathDepth==2*uProperMapHop-1){if(chart==3)esBeamUnsafe=true;else if(chart==1){vec3 b1=q+kc.yzw*(dt/3.),b2=Z.yzw-K.yzw*(dt/3.);esBeamLo=min(esBeamLo,min(min(q,Z.yzw),min(b1,b2)));esBeamHi=max(esBeamHi,max(max(q,Z.yzw),max(b1,b2)));}}shadeK=(Z-vec4(rayTime,q))/max(dt,1.e-12);`);
 s=s.replace('outColor=vec4(rayTime,q);properOutK=',`properOutSolid=esBeamUnsafe?vec4(0.,0.,0.,FAR):esBeamLo.x>esBeamHi.x?vec4(0.,0.,0.,-1.):vec4((esBeamLo+esBeamHi)*.5,length(esBeamHi-esBeamLo)*.5+2.e-4);outColor=vec4(rayTime,q);properOutK=`);return s;
}
