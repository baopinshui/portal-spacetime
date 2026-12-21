 const titleVS=`#version 300 es
 precision highp float;
 layout(location=0) in vec4 glyph;
 layout(location=1) in vec3 surface;
 uniform vec3 origin;
 uniform mat3 axes;
 uniform vec3 lens;
 uniform vec3 orbit;
 uniform vec3 extent;
 out vec3 albedo;
 void main(){
   float phi=orbit.x-glyph.w*extent.x/orbit.y;
   vec2 r=vec2(cos(phi),sin(phi)),t=vec2(r.y,-r.x);
   vec3 p=vec3((orbit.y+extent.z*glyph.z)*r+glyph.x*extent.x*t,orbit.z+glyph.y*extent.y);
   vec3 view=transpose(axes)*(p-origin);
   gl_Position=vec4(view.xy*lens.xy,view.z-lens.z,view.z);
   vec3 u=normalize(surface/extent);
   vec3 n=vec3(t*u.x+r*u.z,u.y);
   vec3 overhead=normalize(vec3(0.,0.,8.)-p);
   vec3 key=normalize(vec3(-.7,-.4,1.));
   float sky=max(0.,dot(n,overhead));
   float fill=max(0.,dot(n,key));
   if(surface.z<-.5){
     albedo=vec3(.93,.926,.905)+vec3(.043,.047,.055)*sky+.034*fill;
   }else if(surface.z>.5){
     albedo=vec3(.45,.49,.53)+vec3(.25,.25,.22)*fill+.16*sky;
   }else{
     albedo=vec3(.094,.12,.163)+vec3(.35,.376,.415)*sky+vec3(.18,.18,.17)*fill+.058*n.z;
   }
 }`;
 const titleFS=`#version 300 es
 precision highp float;
 in vec3 albedo;
 out vec4 result;
 void main(){result=vec4(albedo,1.);}
 `;
 const solidProgram=build(titleFS,titleVS);
 const typeLoc=Object.fromEntries(['origin','axes','lens','orbit','extent'].map(k=>[k,gl.getUniformLocation(solidProgram,k)]));
 const typeVAO=gl.createVertexArray();
 gl.bindVertexArray(typeVAO);
 const glyphBuffer=gl.createBuffer();
 gl.bindBuffer(gl.ARRAY_BUFFER,glyphBuffer);
 const glyphData=Uint8Array.from(atob('ASSET_MESH'),x=>x.charCodeAt(0));
 gl.bufferData(gl.ARRAY_BUFFER,glyphData,gl.STATIC_DRAW);
 gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,4,gl.FLOAT,false,28,0);
 gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,3,gl.FLOAT,false,28,16);
 gl.bindVertexArray(null);gl.bindBuffer(gl.ARRAY_BUFFER,null);
 let pose=null;
 window.solidChapter=(w,h,o)=>{
   if(!pose)return;
   if(pose.samples)return resolveExposure(w,h,o);
   gl.useProgram(solidProgram);gl.bindVertexArray(typeVAO);
   gl.uniform3fv(typeLoc.origin,o.eye);
   gl.uniformMatrix3fv(typeLoc.axes,false,o.basis);
   const lens=1/Math.tan(o.hfov*Math.PI/360);
   gl.uniform3f(typeLoc.lens,lens,lens*w/h,.04*o.scale);
   gl.uniform3fv(typeLoc.orbit,pose.orbit);
   gl.uniform3fv(typeLoc.extent,pose.extent);
   gl.drawArrays(gl.TRIANGLES,0,glyphData.byteLength/28);
   gl.bindVertexArray(null);gl.useProgram(program);
 };