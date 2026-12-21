let layerCanvas,og,program;
function renderRays(cam,ma,mb,pass,pos,W){
 if(!program){
   layerCanvas=document.createElement('canvas');
   layerCanvas.width=W*2;layerCanvas.height=W*9/8;
   og=layerCanvas.getContext('webgl2',{alpha:true,antialias:false,premultipliedAlpha:false});
   function shader(type,src){const s=og.createShader(type);og.shaderSource(s,src);og.compileShader(s);if(!og.getShaderParameter(s,og.COMPILE_STATUS))throw Error(og.getShaderInfoLog(s));return s;}
   program=og.createProgram();
   og.attachShader(program,shader(og.VERTEX_SHADER,'#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0.,1.);}'));
   og.attachShader(program,shader(og.FRAGMENT_SHADER,window.gateShader));og.linkProgram(program);
   if(!og.getProgramParameter(program,og.LINK_STATUS))throw Error(og.getProgramInfoLog(program));
   og.useProgram(program);bindDesk(og,program);og.bindVertexArray(og.createVertexArray());
 }
 const loc=n=>og.getUniformLocation(program,n),vec=(n,v)=>og.uniform3fv(loc(n),v);
 const lights=window.lamp,shift=[0,0,deskZ];
 for(const [name,v] of Object.entries({barA:add(lights.emitterA,shift),barB:add(lights.emitterB,shift),shelfLight:add(lights.shelfLight,shift),aim:unit(sub(lights.aim,mix(lights.emitterA,lights.emitterB,.5))),cam0:cam.origin,fw:cam.forward,top:cam.zenith,side:cam.right,gate0:ma,gate1:mb}))vec(name,v);
 for(const [n,v] of Object.entries({focalTan:Math.tan(cam.fov*rad*.5),station:pos,cy0:cy,zDesk:deskZ,roomScale:sc}))og.uniform1f(loc(n),v);
 og.uniform2f(loc('deskAxis'),ax,ay);
 const w=layerCanvas.width,h=layerCanvas.height;
 og.uniform2f(loc('resolution'),w,h);og.viewport(0,0,w,h);
 og.disable(og.SCISSOR_TEST);og.clearColor(0,0,0,0);og.clear(og.COLOR_BUFFER_BIT);og.enable(og.SCISSOR_TEST);
 const focal=h*.5/Math.tan(.5*rad*cam.fov);
 for(let j=0;j<2;j++){
   let c=j===0?ma:mb,R=(j===0?A:B)+.10;const pts=[];
   function project(p){const dp=sub(p,cam.origin),z=dot(dp,cam.forward);pts.push([w*.5+focal*dot(dp,cam.right)/z,h*.5+focal*dot(dp,cam.zenith)/z]);}
   for(const i of [-1,1])for(const l of [-1,1]){
      project(add(c,[i*R,0,l*R]));
      let offset=j===0?pos:L-pos;
      if(offset<.52)for(const k of [-1,1])project(add(c,[i*.54,offset+k*.54,l*.54]));
   }
   const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]),x0=Math.max(0,Math.floor(Math.min(...xs))-5),x1=Math.min(w,Math.ceil(Math.max(...xs))+5),y0=Math.max(0,Math.floor(Math.min(...ys))-5),y1=Math.min(h,Math.ceil(Math.max(...ys))+5);
   if(x0>=x1||y0>=y1)continue;
   og.scissor(x0,y0,x1-x0,y1-y0);og.drawArrays(og.TRIANGLES,0,3);
 }
 if(og.isContextLost())throw Error('Optical context lost');

}