function makeSwitchFinish(source){
 const c=document.createElement('canvas');c.width=1920;c.height=1080;
 const g=c.getContext('webgl2',{alpha:false,antialias:false,preserveDrawingBuffer:true});
 function shader(type,text){
  const s=g.createShader(type);g.shaderSource(s,text);g.compileShader(s);
  if(!g.getShaderParameter(s,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(s));return s;
 }
 const v=shader(g.VERTEX_SHADER,`#version 300 es
 out vec2 uv;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);uv=p;gl_Position=vec4(p*2.-1.,0.,1.);}`);
 const f=shader(g.FRAGMENT_SHADER,`#version 300 es
 precision highp float;in vec2 uv;out vec4 result;uniform sampler2D scene;uniform vec4 fx;
 void main(){
  vec2 centered=uv-.5;vec2 streak=centered*.048*fx.y+vec2(fx.z*.48,fx.z*.13);
  vec2 soft=vec2(3.2/1920.,3.2/1080.)*fx.x;
  vec3 c=texture(scene,uv).rgb*2.;
  for(int i=0;i<10;i++){
   float t=(float(i)+.5)/10.,a=float(i)*2.399963;
   c+=texture(scene,uv+streak*t+vec2(cos(a),sin(a))*sqrt(t)*soft).rgb;
  }
  c/=12.;
  float lum=dot(c,vec3(.2126,.7152,.0722));
  c=1.-pow(max(1.-c,vec3(0.)),vec3(1.+.87*fx.x));
  c+=vec3(.042,.048,.060)*fx.x*smoothstep(.40,.87,lum);
  result=vec4(clamp(c,0.,1.),1.);
 }`);
 const p=g.createProgram();g.attachShader(p,v);g.attachShader(p,f);g.linkProgram(p);
 if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));
 g.useProgram(p);const tex=g.createTexture();g.bindTexture(g.TEXTURE_2D,tex);
 for(const h of [g.TEXTURE_MIN_FILTER,g.TEXTURE_MAG_FILTER])g.texParameteri(g.TEXTURE_2D,h,g.LINEAR);
 for(const h of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,h,g.CLAMP_TO_EDGE);
 g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL,true);g.texStorage2D(g.TEXTURE_2D,1,g.RGBA8,1920,1080);
 const fxLoc=g.getUniformLocation(p,'fx');
 return fx=>{
  if(fx[0]===0&&fx[2]===0)return source.toDataURL('image/jpeg',.965).split(',')[1];
  g.texSubImage2D(g.TEXTURE_2D,0,0,0,g.RGBA,g.UNSIGNED_BYTE,source);g.uniform4fv(fxLoc,fx);
  g.drawArrays(g.TRIANGLES,0,3);return c.toDataURL('image/jpeg',.965).split(',')[1];
 };
}
