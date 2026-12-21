uniform highp sampler2D uMaterialFrames;
uniform highp sampler2D uWorldNodes;
uniform ivec4 uWorldWindow;
vec4 esEvent(vec3 q,int f,int chart){
 float tick=float(f-uSolidFrame);
 if(chart==2)return vec4(q,tick);
 int at=5*(chart*uSolidSize.y+f);
 vec4 origin=esTex(uMaterialFrames,at);
 vec3 local=glueFour(2*uMaterialPair+chart,vec4(0.,q.xy,uParams.y+abs(q.z)-HALFPI*uParams.z),false).yzw;
 origin.w+=tick;
 return origin+local.x*esTex(uMaterialFrames,at+1)+local.y*esTex(uMaterialFrames,at+2)+local.z*esTex(uMaterialFrames,at+3);
}
vec4 materialNodeEvent(int id,vec3 q,int f,int chart){
 if(chart<2&&id<uSolidSize.x&&f>=uWorldWindow[chart]&&f<uWorldWindow[chart]+uWorldWindow.z){
  int slot=chart*uWorldWindow.z+f%uWorldWindow.z;
  vec4 event=esTex(uWorldNodes,slot*uWorldWindow.w+id);event.w+=float(f-uSolidFrame);return event;
 }
 return esEvent(q,f,chart);
}
vec2 materialFrameTimes(int chart,int f,vec3 low,vec3 high){
 float tick=float(f-uSolidFrame);
 if(chart==2)return vec2(tick);
 int at=5*(chart*uSolidSize.y+f);
 vec4 origin=esTex(uMaterialFrames,at);
 vec3 slope=esTex(uMaterialFrames,at+4).xyz;
 vec3 a=(low-origin.xyz)*slope,b=(high-origin.xyz)*slope;
 return vec2(tick+origin.w)+vec2(dot(min(a,b),vec3(1.)),dot(max(a,b),vec3(1.)));
}
