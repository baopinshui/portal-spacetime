const lensCanvas=document.createElement('canvas');
lensCanvas.width=lensCanvas.height=512;
const gl=lensCanvas.getContext('webgl2',{alpha:false,antialias:false,preserveDrawingBuffer:true});
function shader(type,src){
 const sh=gl.createShader(type);gl.shaderSource(sh,src);gl.compileShader(sh);
 if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));return sh;
}
const prog=gl.createProgram();gl.attachShader(prog,shader(gl.VERTEX_SHADER,`#version 300 es
out vec2 uv;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);uv=p;gl_Position=vec4(2.*p-1.,0.,1.);}`));
gl.attachShader(prog,shader(gl.FRAGMENT_SHADER,`#version 300 es
precision highp float;in vec2 uv;out vec4 col;uniform sampler2D pic;uniform float strength;
void main(){
 vec2 p=uv*2.-1.;float r=length(p);
 float angle=strength*1.85*pow(max(0.,1.-r*r),2.);
 float c=cos(angle),s=sin(angle);vec2 q=mat2(c,s,-s,c)*p;
 q*=1.-strength*.18*(1.-smoothstep(0.,1.,r));
 vec3 rgb=texture(pic,vec2(.5+.31*q.x,.5-.45*q.y)).rgb;
 col=vec4(clamp((rgb-.23)*1.16+.29,0.,1.),1.);
}`));gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));gl.useProgram(prog);
const texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
const force=gl.getUniformLocation(prog,'strength');
function drawInterior(picture,bend,points,mid){
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,picture);
 gl.uniform1f(force,bend);gl.drawArrays(gl.TRIANGLES,0,3);
 const h=[(points[0][0]-points[60][0])/2,(points[0][1]-points[60][1])/2];
 const v=[(points[90][0]-points[30][0])/2,(points[90][1]-points[30][1])/2];
 g.save();g.transform(h[0],h[1],v[0],v[1],mid[0],mid[1]);g.drawImage(lensCanvas,-1.075,-1.075,2.15,2.15);g.restore();
}
