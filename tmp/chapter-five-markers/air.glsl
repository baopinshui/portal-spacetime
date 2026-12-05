uniform sampler2D uAirType;
uniform vec4 uAir; // atmospheric density, cloud passage, ink opacity, elapsed time
uniform vec4 uTypeAxes; // horizontal direction of baseline, ground-space visual up
uniform vec4 uTypePlane; // ground-space centre, width, height
vec3 airDistance(vec3 col,float dist){
 if(uAir.x<=0.)return col;
 float scatter=1.-exp(-.26*uAir.x*log(1.+max(dist-6.,0.)/65.));
 return mix(col,vec3(.107,.185,.290),scatter);
}
uniform vec2 uAirFloor; // Ground elevation and checker cell size in scene units.
vec3 shadeLit(vec3 base,vec3 n,vec3 rd,float dist,float rough,vec3 sun,float specWeight);
vec3 floorRGB(vec3 base,vec3 ray,float distance){
 vec3 lit=shadeLit(base,vec3(0,1,0),ray,distance,.65,unit(vec3(-.4,.85,.3)),.24);
 return displayCurve(pow(1.-exp(-max(lit,vec3(0.))*uExposure),vec3(1./2.2)));
}
vec3 applyTitle(vec3 scenery,vec3 ray){
 if(uAir.z<=0.||ray.y>=0.)return scenery;
 ray=normalize(ray);
 float distance=(uAirFloor.x-uCamQ.y)/ray.y;
 vec3 point=uCamQ+distance*ray;vec2 d=point.xz-uTypePlane.xy;
 vec2 uv=.5+vec2(dot(d,uTypeAxes.xy),dot(d,uTypeAxes.zw))/uTypePlane.zw;
 if(any(lessThan(uv,vec2(0)))||any(greaterThan(uv,vec2(1))))return scenery;
 float fp=max(.001,distance*uTanHalfFov/uResolution.x);
 float lod=max(0.,log2(max(.001,fp*2048./uTypePlane.z)));
 vec3 ink=textureLod(uAirType,uv,lod).rgb*uAir.z;
 if(max(max(ink.r,ink.g),ink.b)==0.)return scenery;
 vec3 base=floorMaterial(point,uAirFloor.y,fp);
 vec3 painted=mix(base,base*.24,.68*ink.b);
 painted=mix(painted,vec3(.043,.061,.073),.84*ink.g);
 painted=mix(painted,vec3(2.12,2.07,1.89),ink.r);
 float uncovered=(1.-ink.r)*(1.-.84*ink.g)*(1.-.68*ink.b);
 // The ground projection fixes registration. The type covers the direct scene
 // image, including props and portal views, before the atmospheric layers.
 return floorRGB(painted,ray,distance)+uncovered*(scenery-floorRGB(base,ray,distance));
}
float airHash(vec2 p){vec3 a=fract(p.xyx*vec3(.1031,.1030,.0973));a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
float airNoise(vec2 p){vec2 i=floor(p),t=fract(p);t=t*t*(3.-2.*t);
 return mix(mix(airHash(i),airHash(i+vec2(1,0)),t.x),mix(airHash(i+vec2(0,1)),airHash(i+1.),t.x),t.y);}
float airFbm(vec2 p){return .54*airNoise(p)+.27*airNoise(p*2.04+3.1)+.13*airNoise(p*4.13+9.3)+.06*airNoise(p*8.37);}
float cloudEdge(){
 vec2 uv=(gl_FragCoord.xy-uViewOrigin)/uResolution;
 vec2 p=uv*vec2(3.2,2.7)+vec2(-uAir.y*.52,uAir.w*.018);
 return uv.x+.48*(uv.y-.5)+.39*(airFbm(p)-.5)-mix(-.56,1.56,uAir.y);
}
vec3 airBank(vec3 col){
 // World-space haze is seen from farther away at each satellite cut.
 if(uCamQ.y>210.){
  vec2 pix=(2.*(gl_FragCoord.xy-uViewOrigin)-uResolution)/uResolution.x;
  if(uAir.y>0.&&uAir.y<1.&&cloudEdge()<0.)pix.x=-pix.x;
  vec3 ray=uCamForward.yzw+uTanHalfFov*(pix.x*uCamRight.yzw+pix.y*uCamUp.yzw);
  col=applyTitle(col,ray);
  if(ray.y<-.03){
   vec2 world=uCamQ.xz+ray.xz*((175.-uCamQ.y)/ray.y);
   vec2 q=world/170.+vec2(.012,-.007)*uAir.w;
   float soft=airFbm(q*vec2(.75,1.2)),detail=airFbm(3.6*q+.8*soft);
   float density=smoothstep(.47,.77,.72*soft+.28*detail);
   float shade=airFbm(q+vec2(.11,.17));
   col=mix(col*(1.-.12*smoothstep(.46,.75,shade)),mix(vec3(.68,.75,.81),vec3(.89,.92,.94),detail),.57*density);
  }
 }
 if(uAir.y<=0.||uAir.y>=1.)return col;
 vec2 uv=(gl_FragCoord.xy-uViewOrigin)/uResolution;
 vec2 p=uv*vec2(4.8,2.8)+vec2(-uAir.y*.90,uAir.w*.027);
 float detail=airFbm(p+2.6),edge=cloudEdge();
 float span=.12+.30*detail;
 float w=1.-smoothstep(.014,span,abs(edge));
 vec3 vapour=mix(vec3(.59,.68,.76),vec3(.94,.95,.955),detail);
 return mix(col,vapour,w);
}
