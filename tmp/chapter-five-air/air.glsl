uniform sampler2D uAirType;
uniform vec4 uAir; // atmospheric density, cloud passage, ink opacity, elapsed time
uniform vec4 uTypeAxes; // horizontal direction of baseline, ground-space visual up
uniform vec4 uTypePlane; // ground-space centre, width, height
vec3 airDistance(vec3 col,float dist){
 if(uAir.x<=0.)return col;
 float scatter=1.-exp(-.0062*uAir.x*max(dist-4.,0.));
 return mix(col,vec3(.148,.227,.323),scatter);
}
vec3 paintGroundTitle(vec3 base,vec2 p,float footprint){
 if(uAir.z<=0.)return base;
 vec2 d=p-uTypePlane.xy;
 vec2 uv=.5+vec2(dot(d,uTypeAxes.xy),dot(d,uTypeAxes.zw))/uTypePlane.zw;
 if(any(lessThan(uv,vec2(0)))||any(greaterThan(uv,vec2(1))))return base;
 float lod=max(0.,log2(max(.001,footprint*2048./uTypePlane.z)));
 vec3 ink=textureLod(uAirType,uv,lod).rgb;
 base=mix(base,base*.24,ink.b*.68*uAir.z);
 base=mix(base,vec3(.043,.061,.073),ink.g*.84*uAir.z);
 return mix(base,vec3(2.12,2.07,1.89),ink.r*uAir.z);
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
 if(uAir.y<=0.||uAir.y>=1.)return col;
 vec2 uv=(gl_FragCoord.xy-uViewOrigin)/uResolution;
 vec2 p=uv*vec2(4.8,2.8)+vec2(-uAir.y*.90,uAir.w*.027);
 float detail=airFbm(p+2.6),edge=cloudEdge();
 float span=.12+.30*detail;
 float w=1.-smoothstep(.014,span,abs(edge));
 vec3 vapour=mix(vec3(.59,.68,.76),vec3(.94,.95,.955),detail);
 return mix(col,vapour,w);
}
