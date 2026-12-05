 const surfaceCanvas=document.createElement('canvas');surfaceCanvas.width=1920;surfaceCanvas.height=1080;
 const gl=surfaceCanvas.getContext('webgl2',{alpha:true,antialias:true,premultipliedAlpha:true});
 const vertex=`#version 300 es
 precision highp float;precision highp int;
 layout(location=0) in vec2 param;
 uniform vec3 eye,camRight,camUp,camF,center,X,Y,axisZ,W,rimAxis,axisDir;
 uniform float morph,section,spread,axisLength,aspect;
 uniform int kind;
 out vec2 uv;out vec3 pWorld,nWorld;
 const vec3 Z=vec3(0.,0.,1.);
 float height(float u,float v){return .42*sin(2.48*v+.52*u)+.17*u*v+.09*cos(2.2*u-.7*v);}
 vec3 shape(vec2 q){
   float u=q.x,v=q.y,F=height(u,v);
   float du=.42*.52*cos(2.48*v+.52*u)+.17*v-.198*sin(2.2*u-.7*v);
   float dv=.42*2.48*cos(2.48*v+.52*u)+.17*u+.063*sin(2.2*u-.7*v);
   // The four coordinate unit vectors project to the vertices of a regular tetrahedron.
   vec3 normal3=normalize(vec3(-du/1.33,1.,-dv/1.07));
   float s=section*spread;
   vec3 xyz=vec3(1.33*u,F,1.07*v)+s*normal3;
   vec3 projected=xyz.x*X+xyz.y*Y+xyz.z*axisZ+s*W;
   float a=max(abs(u),abs(v)),rho=length(q);
   vec2 disk=rho>0.?a*q/rho:vec2(0.);
   return center+mix(projected,1.13*(disk.x*rimAxis+disk.y*Z),morph);
 }
 vec2 border(float a){vec2 p=vec2(cos(a),sin(a));return p/max(abs(p.x),abs(p.y));}
 void main(){
   uv=param;vec3 p,n;
   if(kind==2){
     float end=axisLength,tip=end-.12;
     float l=param.x==0.?.04:param.x==1.?tip:param.x==2.?tip:end;
     float rr=param.x<2.?.009:param.x==2.?.039:0.;
     vec3 a=normalize(cross(axisDir,abs(axisDir.z)>.9?X:Z)),b=cross(axisDir,a);
     n=cos(param.y)*a+sin(param.y)*b;p=center+axisDir*l+rr*n;
   }else if(kind==1){
     float a=param.x,b=param.y;vec2 q=border(a);
     vec3 tan=normalize(shape(border(a+.003))-shape(border(a-.003)));
     vec3 du=shape(q+vec2(.001,0.))-shape(q-vec2(.001,0.));
     vec3 dv=shape(q+vec2(0.,.001))-shape(q-vec2(0.,.001));
     vec3 front=normalize(cross(du,dv)),side=normalize(cross(tan,front));
     n=normalize(side*cos(b)+front*sin(b));p=shape(q)+n*mix(.0065,.032,morph);
   }else{
     p=shape(param);n=normalize(cross(shape(param+vec2(.001,0.))-shape(param-vec2(.001,0.)),shape(param+vec2(0.,.001))-shape(param-vec2(0.,.001))));
   }
   pWorld=p;nWorld=n;
   vec3 d=p-eye;float depth=dot(d,camF);
   gl_Position=vec4(dot(d,camRight)*2.8239129/aspect,dot(d,camUp)*2.8239129,1.0004*depth-.041,depth);
 }`;
 const fragment=`#version 300 es
 precision highp float;precision highp int;
 in vec2 uv;in vec3 pWorld,nWorld;
 uniform float morph,section,opacity,open;uniform sampler2D vista;
 uniform int kind;out vec4 color;
 void main(){
   vec3 n=normalize(nWorld),l=normalize(vec3(-.55,-.32,.92));float light=abs(dot(n,l));
   vec3 rgb;float a=opacity;
   if(kind==2){rgb=mix(vec3(.62,.74,.71),vec3(1.,.985,.91),.45+.50*light);}
   else if(kind==1){float g=.5+.5*dot(n,l);vec3 gold=mix(vec3(.72,.39,.075),vec3(1.,.88,.48),g*g);
      rgb=mix(vec3(.82,.92,.88),gold,smoothstep(.05,.95,morph));}
   else{
     vec2 coord=(uv+1.)*vec2(4.,3.);
     vec2 d=abs(fract(coord+.5)-.5)/max(fwidth(coord),vec2(.0001));
     float grid=1.-smoothstep(.42,1.3,min(d.x,d.y));
     float edgeDist=min((1.-abs(uv.x))/max(.00001,fwidth(uv.x)),(1.-abs(uv.y))/max(.00001,fwidth(uv.y)));
     float edge=1.-smoothstep(.45,1.5,edgeDist);
     if(abs(section)>.001){
       rgb=mix(vec3(.46,.79,.78),vec3(.80,.97,.92),edge);
       a*=.09+.30*edge+.12*grid;
     }else{
       rgb=mix(vec3(.34,.61,.64),vec3(.90,.94,.84),.24+.73*light);
       rgb=mix(rgb,vec3(.17,.34,.36),grid*.61*(1.-smoothstep(.2,.85,morph)));
       rgb=mix(rgb,texture(vista,gl_FragCoord.xy/vec2(1920.,1080.)).rgb,open);
     }
   }
   color=vec4(rgb,a);
 }`;
 function shader(type,src){const sh=gl.createShader(type);gl.shaderSource(sh,src);gl.compileShader(sh);if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));return sh}
 const prog=gl.createProgram();gl.attachShader(prog,shader(gl.VERTEX_SHADER,vertex));gl.attachShader(prog,shader(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(prog);
 if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));gl.useProgram(prog);
 const loc=Object.fromEntries('eye camRight camUp camF center X Y axisZ W rimAxis axisDir morph section spread axisLength aspect kind opacity open vista'.split(' ').map(s=>[s,gl.getUniformLocation(prog,s)]));
 function mesh(nx,ny,point){
   const data=[],idx=[];
   for(let j=0;j<=ny;j++)for(let i=0;i<=nx;i++)data.push(...point(i/nx,j/ny));
   for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const a=j*(nx+1)+i,b=a+1,c=a+nx+1;idx.push(a,b,c,b,c+1,c);}
   const vao=gl.createVertexArray();gl.bindVertexArray(vao);
   gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);
   gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
   gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(idx),gl.STATIC_DRAW);
   return [vao,idx.length];
 }
 const plane=mesh(88,72,(u,v)=>[2*u-1,2*v-1]),lip=mesh(256,16,(u,v)=>[2*pi*u,2*pi*v]),shaft=mesh(3,14,(u,v)=>[Math.round(3*u),2*pi*v]);
 function draw(m,kind,s,alpha){gl.uniform1i(loc.kind,kind);gl.uniform1f(loc.section,s);gl.uniform1f(loc.opacity,alpha);gl.bindVertexArray(m[0]);gl.drawElements(gl.TRIANGLES,m[1],gl.UNSIGNED_SHORT,0)}
 const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);
 for(const key of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,key,gl.LINEAR);
 for(const key of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,key,gl.CLAMP_TO_EDGE);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([17,28,31,255]));
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
 const az0=(166+7+4.5+94.2+1.65)*rad,worldRight=[Math.cos(az0),Math.sin(az0),0],toward=[Math.sin(az0),-Math.cos(az0),0];
 // View the tetrahedron obliquely, so the four tips separate on screen.
 const elevation=27*rad, roll=17*rad;
 const viewUp=add(mul(Z,Math.cos(elevation)),mul(toward,-Math.sin(elevation)));
 const viewOut=add(mul(toward,Math.cos(elevation)),mul(Z,Math.sin(elevation)));
 const basisR=add(mul(worldRight,Math.cos(roll)),mul(viewUp,Math.sin(roll)));
 const basisU=add(mul(viewUp,Math.cos(roll)),mul(worldRight,-Math.sin(roll)));
 const yaw=24*rad,pitch=-12*rad;
 const tetra=(r,u,d)=>{
   const right=r*Math.cos(yaw)+d*Math.sin(yaw),depth=d*Math.cos(yaw)-r*Math.sin(yaw);
   const up=u*Math.cos(pitch)-depth*Math.sin(pitch),out=u*Math.sin(pitch)+depth*Math.cos(pitch);
   return unit(add(mul(basisR,right),add(mul(basisU,up),mul(viewOut,out))));
 };
 const X=tetra(1,-1,-1),Yaxis=tetra(-1,1,-1),axisZ=tetra(1,1,1),W=tetra(-1,-1,1);
 const axes=[[X,1.97,'x'],[Yaxis,1.97,'y'],[axisZ,1.97,'z'],[W,1.97,'w']];
 function remote(cam){const xe=dot(direction,deskRight),ye=dot(direction,deskAway);
   window.exitCut=[xe,ye,0,-xe*7.9-ye*3.9];
   gl.bindTexture(gl.TEXTURE_2D,tex);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,render(shot(warp(cam.eye),warp(cam.target),cam.fov),'bare'));
   window.exitCut=null;
 }
 function subject(cam,k,m,fade,showAxes){
   const f=unit(sub(cam.target,cam.eye)),right=unit([f[1],-f[0],0]),up=[right[1]*f[2],-right[0]*f[2],right[0]*f[1]-right[1]*f[0]];
   const open=ease(.64,.985,m);
   if(open>0)remote(cam);
   gl.viewport(0,0,1920,1080);gl.clearColor(0,0,0,0);gl.depthMask(true);gl.enable(gl.DEPTH_TEST);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
   const vectors={eye:cam.eye,camRight:right,camUp:up,camF:f,center:source,X,Y:Yaxis,axisZ,W,rimAxis:axis};
   for(const [key,v] of Object.entries(vectors))gl.uniform3fv(loc[key],v);
   gl.uniform1f(loc.aspect,16/9);gl.uniform1f(loc.morph,m);gl.uniform1f(loc.open,open);
   gl.uniform1f(loc.spread,.34*ease(62,148,k)*(1-ease(.08,.83,m)));
   if(showAxes>.001){for(const [v,length] of axes){
      gl.uniform3fv(loc.axisDir,unit(v));gl.uniform1f(loc.axisLength,length*(.35+.65*ease(21,86,k)));draw(shaft,2,0,showAxes);
   }}
   draw(plane,0,0,fade);draw(lip,1,0,fade);
   const ghost=ease(62,139,k)*(1-ease(.12,.81,m))*fade;
   if(ghost>.001){gl.depthMask(false);for(const level of [-1.5,-.75,.75,1.5])draw(plane,0,level,ghost);gl.depthMask(true)}
   ctx.drawImage(surfaceCanvas,0,0);
   if(showAxes>.001){
     const P=projector(cam);ctx.save();ctx.globalAlpha=showAxes;ctx.textAlign='center';ctx.font='italic 44px Georgia';ctx.textBaseline='middle';ctx.lineWidth=4;ctx.lineJoin='round';ctx.strokeStyle='#263533';ctx.fillStyle='#faf2df';
     for(const [v,length,name] of axes){const p=P(add(source,mul(unit(v),length*(.35+.65*ease(21,86,k))+.115)));ctx.strokeText(name,p[0],p[1]);ctx.fillText(name,p[0],p[1])}
     ctx.restore();
   }
 }
 window.drawNext=k=>{
   const liftView=ease(6,116,k), orbit=ease(0,509,k),toGate=ease(252,450,k);
   const previousAim=add(wideAim,[0,0,.36]),target=mix(previousAim,add(source,[0,0,-.06]),liftView);
   const cam=shot(polar(target,az0+5.6*rad*orbit,(31-4.1*liftView)*rad,6.70+.76*liftView),target,39);
   window.filmCamera=cam;window.paperState={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,trails:[-1,-1,-1,0]};
   window.showPaper=true;if(!window.chapterFrame)portalEmbedding.renderFrame(0,1920,1080);
   const gone=ease(2,55,k);
   if(gone===0){ctx.drawImage(render(cam,'normal'),0,0);return composite}
   window.showPaper=false;ctx.drawImage(render(cam,'bare'),0,0);
   if(gone<1){window.showPaper=true;ctx.save();ctx.globalAlpha=1-gone;ctx.drawImage(render(cam,'normal'),0,0);ctx.restore();window.showPaper=false}
   const appear=ease(34,98,k),axesAlpha=ease(25,83,k)*(1-ease(289,377,k));
   if(appear>0||axesAlpha>0){
     const P=projector(cam);
     // Ground the floating object on the mat; the shadow narrows to the ring's silhouette.
     const shadow=circle.map((gatePoint,i)=>{
       const a=2*pi*i/(circle.length-1),c=Math.cos(a),sn=Math.sin(a),m=Math.max(Math.abs(c),Math.abs(sn));
       const u=c/m,v=sn/m,y=.42*Math.sin(2.48*v+.52*u)+.17*u*v+.09*Math.cos(2.2*u-.7*v);
       const flat=add(source,add(mul(X,1.33*u),add(mul(axisZ,1.07*v),mul(Yaxis,y))));
       const p=mix(flat,gatePoint,toGate),dz=p[2]-deskZ-.026;
       return P(add(p,[.27*dz,-.38*dz,-dz]));
     });
     ctx.save();ctx.filter='blur(8px)';ctx.globalAlpha=appear;path(ctx,shadow);
     ctx.fillStyle='rgba(13,35,35,'+(.11*(1-toGate))+')';ctx.fill();
     ctx.strokeStyle='rgba(15,31,31,'+(.05+.30*toGate)+')';ctx.lineWidth=7;ctx.stroke();ctx.restore();
     subject(cam,k,toGate,appear,axesAlpha);
   }
   return composite;
 };
}})();

