function makePanShutter(source){
 const c=document.createElement('canvas');c.width=source.width;c.height=source.height;
 const g=c.getContext('webgl2',{alpha:false,antialias:false,preserveDrawingBuffer:true});
 if(!g.getExtension('EXT_color_buffer_float'))throw Error('Film exposure requires half-float render targets');
 function shader(kind,src){
  const s=g.createShader(kind);g.shaderSource(s,src);g.compileShader(s);
  if(!g.getShaderParameter(s,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(s));return s;
 }
 const p=g.createProgram();
 g.attachShader(p,shader(g.VERTEX_SHADER,`#version 300 es
 out vec2 uv;void main(){vec2 q=vec2((gl_VertexID<<1)&2,gl_VertexID&2);uv=q;gl_Position=vec4(2.*q-1.,0.,1.);}`));
 g.attachShader(p,shader(g.FRAGMENT_SHADER,`#version 300 es
 precision highp float;in vec2 uv;out vec4 result;uniform sampler2D frame;uniform float weight;
 void main(){vec3 v=texture(frame,uv).rgb;result=vec4(weight>0.?weight*pow(v,vec3(2.2)):pow(v,vec3(1./2.2)),1.);}`));
 g.linkProgram(p);if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));
 g.useProgram(p);const weight=g.getUniformLocation(p,'weight');
 function texture(format){const t=g.createTexture();g.bindTexture(g.TEXTURE_2D,t);
  g.texStorage2D(g.TEXTURE_2D,1,format,c.width,c.height);
  for(const flag of [g.TEXTURE_MIN_FILTER,g.TEXTURE_MAG_FILTER])g.texParameteri(g.TEXTURE_2D,flag,g.NEAREST);
  return t;
 }
 const frame=texture(g.RGBA8),sum=texture(g.RGBA16F),fb=g.createFramebuffer();
 g.bindFramebuffer(g.FRAMEBUFFER,fb);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,sum,0);
 if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('Invalid film exposure buffer');
 g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL,true);
 return function expose(k,span,n,drawAt){
  g.bindFramebuffer(g.FRAMEBUFFER,fb);g.clearColor(0,0,0,0);g.clear(g.COLOR_BUFFER_BIT);
  g.enable(g.BLEND);g.blendFunc(g.ONE,g.ONE);g.uniform1f(weight,1/n);g.bindTexture(g.TEXTURE_2D,frame);
  for(let i=0;i<n;i++){
   drawAt(k+span*((i+.5)/n-.5));
   g.texSubImage2D(g.TEXTURE_2D,0,0,0,g.RGBA,g.UNSIGNED_BYTE,source);g.drawArrays(g.TRIANGLES,0,3);
  }
  g.bindFramebuffer(g.FRAMEBUFFER,null);g.disable(g.BLEND);g.uniform1f(weight,0);
  g.bindTexture(g.TEXTURE_2D,sum);g.drawArrays(g.TRIANGLES,0,3);
  return c.toDataURL('image/jpeg',.965).split(',')[1];
 };
}
