 const opticsCanvas=document.createElement('canvas');const aa=2;opticsCanvas.width=1920*aa;opticsCanvas.height=1080*aa;
 const og=opticsCanvas.getContext('webgl2',{alpha:true,antialias:false,premultipliedAlpha:true});
 let opticsProgram=null;
 function optics(cam,c,ends,index,t,cut,alpha){
   if(t<=.001||alpha<=.001)return;
   if(!opticsProgram){
     function shader(type,src){const s=og.createShader(type);og.shaderSource(s,src);og.compileShader(s);if(!og.getShaderParameter(s,og.COMPILE_STATUS))throw Error(og.getShaderInfoLog(s));return s}
     opticsProgram=og.createProgram();
     og.attachShader(opticsProgram,shader(og.VERTEX_SHADER,`#version 300 es
 precision highp float;precision highp int;
 layout(location=0) in vec2 uv;
 uniform vec3 uParams,uCenters[16],uCamQ;uniform mat3 uBases[16];
 uniform vec4 uCamRight,uCamForward,uCamUp;uniform float uTanHalfFov,sweepPart,azimuth0;
 uniform int entryPatch,selectedMouth;
 out vec2 radialParam,meridianParam,diskParam;
 void main(){
  float phi=azimuth0+3.14159265358979*sweepPart*uv.x;
  radialParam=vec2(cos(phi),sin(phi));float angle=3.14159265358979*(uv.y-.5);
  meridianParam=vec2(cos(angle),sin(angle));diskParam=uv.y*radialParam;
  vec3 local=entryPatch==0?vec3((uParams.x+uParams.y*meridianParam.x)*radialParam,uParams.y*meridianParam.y):vec3(uParams.x*diskParam,(entryPatch==1?1.:-1.)*uParams.y);
  vec3 d=uCenters[selectedMouth]+uBases[selectedMouth]*local-uCamQ;
  float z=dot(d,uCamForward.yzw);
  gl_Position=vec4(dot(d,uCamRight.yzw)/uTanHalfFov,dot(d,uCamUp.yzw)*16./(9.*uTanHalfFov),1.0004*z-.041,z);
 }`));
     og.attachShader(opticsProgram,shader(og.FRAGMENT_SHADER,window.releaseShader));og.linkProgram(opticsProgram);
     if(!og.getProgramParameter(opticsProgram,og.LINK_STATUS))throw Error(og.getProgramInfoLog(opticsProgram));
     og.useProgram(opticsProgram);bindDesk(og,opticsProgram);
     const verts=[],indices=[],n=160,m=32;
     for(let j=0;j<=m;j++)for(let i=0;i<=n;i++)verts.push(i/n,j/m);
     for(let j=0;j<m;j++)for(let i=0;i<n;i++){const a=j*(n+1)+i;indices.push(a,a+1,a+n+1,a+1,a+n+2,a+n+1);}
     og.bindVertexArray(og.createVertexArray());og.bindBuffer(og.ARRAY_BUFFER,og.createBuffer());og.bufferData(og.ARRAY_BUFFER,new Float32Array(verts),og.STATIC_DRAW);
     og.enableVertexAttribArray(0);og.vertexAttribPointer(0,2,og.FLOAT,false,0,0);og.bindBuffer(og.ELEMENT_ARRAY_BUFFER,og.createBuffer());og.bufferData(og.ELEMENT_ARRAY_BUFFER,new Uint16Array(indices),og.STATIC_DRAW);
   }
   const loc=n=>og.getUniformLocation(opticsProgram,n),f=unit(sub(cam.target,cam.eye)),r=unit([f[1],-f[0],0]),up=[r[1]*f[2],-r[0]*f[2],r[0]*f[1]-r[1]*f[0]];
   const mouthPair=[ends[0],ends[4]],b=mouthPair.flatMap(o=>[...o.u,...Z,...mul(o.v,-1)]);
   const scale=c.size*.5,radius=window.wProfile[0]*scale,a=window.wProfile[1]*scale;
   og.uniform3fv(loc('uParams'),[radius,a,(window.wProfile[2]??(.4*window.wProfile[1]))*scale]);og.uniform3fv(loc('uCenters[0]'),mouthPair.flatMap(o=>o.center));og.uniformMatrix3fv(loc('uBases[0]'),false,b);
   og.uniform1i(loc('uMouthCount'),2);og.uniform2fv(loc('uGluing[0]'),[0,-1]);og.uniform3fv(loc('uCamQ'),cam.eye);
   for(const [name,v] of Object.entries({uCamU:[1,0,0,0],uCamRight:[0,...r],uCamUp:[0,...up],uCamForward:[0,...f]}))og.uniform4fv(loc(name),v);
   og.uniform2fv(loc('uResolution'),[1920*aa,1080*aa]);og.uniform1f(loc('uTanHalfFov'),16/9*Math.tan(.5*cam.fov*rad));
   og.uniform1i(loc('uBudget'),768);og.uniform1i(loc('uRootSteps'),18);og.uniform1f(loc('uStep'),.1);og.uniform1f(loc('uSingEps'),9e-8*radius);
   og.uniform1i(loc('selectedMouth'),index);og.uniform1f(loc('sweepPart'),t);og.uniform1f(loc('cutHeight'),c.center[2]+cut*scale);
   const lights=window.lamp,shift=[0,0,deskZ];og.uniform1f(loc('roomScale'),lights.scale);
   for(const [name,v] of Object.entries({barA:add(lights.emitterA,shift),barB:add(lights.emitterB,shift),shelfLight:add(lights.shelfLight,shift),aim:unit(sub(lights.aim,mix(lights.emitterA,lights.emitterB,.5)))}))og.uniform3fv(loc(name),v);
   og.disable(og.SCISSOR_TEST);og.clearColor(0,0,0,0);og.clear(og.COLOR_BUFFER_BIT);
   const P=projector(cam),projected=[];
   for(const u of [-1,1])for(const v of [-1,1])for(const z of [-1,1])
     projected.push(P(add(c.center,add(mul(c.u,(radius+a)*u),add(mul(c.v,a*v),mul(Z,(radius+a)*z))))));
   const xs=projected.map(v=>v[0]),ys=projected.map(v=>v[1]);const x0=Math.max(0,Math.floor(Math.min(...xs))-3),x1=Math.min(1920,Math.ceil(Math.max(...xs))+3),y0=Math.max(0,Math.floor(Math.min(...ys))-3),y1=Math.min(1080,Math.ceil(Math.max(...ys))+3);
   og.enable(og.SCISSOR_TEST);og.scissor(x0*aa,(1080-y1)*aa,(x1-x0)*aa,(y1-y0)*aa);for(const half of [0,pi]){og.uniform1f(loc('azimuth0'),half);for(let part=0;part<3;part++){og.uniform1i(loc('entryPatch'),part);og.drawElements(og.TRIANGLES,160*32*6,og.UNSIGNED_SHORT,0);}}
   ctx.save();ctx.globalAlpha=alpha;ctx.drawImage(opticsCanvas,0,0,1920,1080);ctx.restore();
 }
