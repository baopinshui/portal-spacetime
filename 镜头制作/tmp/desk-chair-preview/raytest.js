const {add,sub,mul,unit,mix}=PortalStudioCore;
const deskZ=-g.h-.032;
function rayTest(w){
  const h=w*9/16;
  setView('side');draw(w,h);
  const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
  const gl=canvas.getContext('webgl2',{antialias:false}),program=gl.createProgram();
  function shader(stage,source){
    const sh=gl.createShader(stage);gl.shaderSource(sh,source);gl.compileShader(sh);
    if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));
    gl.attachShader(program,sh);
  }
  shader(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0.,1.);}');
  shader(gl.FRAGMENT_SHADER,`#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
/*optics*/
uniform vec3 fw,rt,up,eye;
uniform vec2 resolution;
uniform float focalTan;
out vec4 outColor;
void main(){
 vec2 uv=(2.*gl_FragCoord.xy-resolution)/resolution.y;
 vec3 dir=normalize(fw+focalTan*(uv.x*rt+uv.y*up));
 outColor=vec4(deskColor(eye,dir),1.);
}`);
  gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);bindDesk(gl,program);gl.bindVertexArray(gl.createVertexArray());
  const loc=n=>gl.getUniformLocation(program,n),vec=(n,v)=>gl.uniform3fv(loc(n),v);
  const shift=[0,0,deskZ],cam=window.filmCamera,fw=unit(sub(cam.target,cam.eye)),rt=unit([fw[1],-fw[0],0]),up=[-fw[2]*rt[1],fw[2]*rt[0],fw[0]*rt[1]-fw[1]*rt[0]];
  const zenith=mul(up,-1);
  for(const [name,v] of Object.entries({barA:add(lamp.emitterA,shift),barB:add(lamp.emitterB,shift),shelfLight:add(lamp.shelfLight,shift),aim:unit(sub(lamp.aim,mix(lamp.emitterA,lamp.emitterB,.5))),eye:cam.eye,fw,rt,up:zenith}))vec(name,v);
  gl.uniform1f(loc('focalTan'),Math.tan(cam.fov*Math.PI/360));gl.uniform1f(loc('roomScale'),scale);
  gl.uniform2f(loc('resolution'),w,h);gl.viewport(0,0,w,h);gl.drawArrays(gl.TRIANGLES,0,3);
  gl.finish();let err=gl.getError();if(err)throw Error('Ray draw error '+err);
  const output=document.createElement('output');output.id='rays';output.textContent=canvas.toDataURL();document.body.append(output);
}
rayTest(960);
