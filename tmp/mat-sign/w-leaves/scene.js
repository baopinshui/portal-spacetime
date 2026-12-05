 const surface=document.createElement('canvas');surface.width=1920;surface.height=1080;
 const gl=surface.getContext('webgl2',{alpha:true,antialias:true,premultipliedAlpha:true});
 const vs=`#version 300 es
 precision highp float;precision highp int;
 layout(location=0)in vec2 uv;
 uniform vec3 eye,right,up,forward,C,U,V;
 uniform float scale,turn,baseAngle,profileAngle,level,Rp,Ap;
 uniform int kind;
 out vec3 norm;out float localZ;out vec2 param;
 const float PI=3.14159265359;const vec3 Z=vec3(0,0,1);
 void main(){
   float phi=baseAngle+uv.x*turn*PI, t=uv.y*PI;
   vec3 radial=cos(phi)*U+sin(phi)*Z, p,n;
   if(kind==0){
     n=radial*sin(t)-V*cos(t);p=radial*(Rp+Ap*sin(t))-V*Ap*cos(t);
   }else if(kind==1){
     n=level*V;p=radial*(uv.y*Rp)+Ap*n;
   }else if(kind==2){
     vec3 across=cos(profileAngle)*U+sin(profileAngle)*Z;
     vec3 side=-sin(profileAngle)*U+cos(profileAngle)*Z;
     float l=uv.x*(4.*Rp+2.*PI*Ap);vec2 q,outward;
     if(l<Rp){q=vec2(l,-Ap);outward=vec2(0,-1);}
     else if(l<Rp+PI*Ap){float a=(l-Rp)/Ap-PI*.5;outward=vec2(cos(a),sin(a));q=vec2(Rp,0)+Ap*outward;}
     else if(l<3.*Rp+PI*Ap){q=vec2(Rp-(l-Rp-PI*Ap),Ap);outward=vec2(0,1);}
     else if(l<3.*Rp+2.*PI*Ap){float a=(l-3.*Rp-PI*Ap)/Ap+PI*.5;outward=vec2(cos(a),sin(a));q=vec2(-Rp,0)+Ap*outward;}
     else{q=vec2(-Rp+l-3.*Rp-2.*PI*Ap,-Ap);outward=vec2(0,-1);}
     n=(across*outward.x+V*outward.y)*cos(2.*t)+side*sin(2.*t);p=q.x*across+q.y*V+.025*n;
   }else{
     vec3 along=-sin(phi)*U+cos(phi)*Z;
     n=cos(2.*t)*radial+sin(2.*t)*level*V;
     p=radial*Rp+Ap*level*V+.023*n;
   }
   norm=n;localZ=p.z;param=vec2(phi,uv.y);vec3 d=C+scale*p-eye;
   float depth=dot(d,forward);
   gl_Position=vec4(dot(d,right)*2.8239129*9./16.,dot(d,up)*2.8239129,1.0004*depth-.041,depth);
 }`;
 const fs=`#version 300 es
 precision highp float;precision highp int;
 in vec3 norm;in float localZ;in vec2 param;
 uniform vec3 eye,C;uniform float cut,ghost,sectionTint,build,level;
 uniform int kind;uniform sampler2D otherSide;out vec4 color;
 void main(){
   if(localZ>cut)discard;
   vec3 n=normalize(norm),L=normalize(vec3(-.63,.2,1.)),v=normalize(eye-C),rgb;
   float lit=.5+.5*dot(n,L),sh=pow(max(0.,dot(n,normalize(v+L))),22.);
   if(kind==1){
     vec3 image=texture(otherSide,gl_FragCoord.xy/vec2(1920.,1080.)).rgb;
     rgb=mix(vec3(.36,.57,.55),image,.97);
   }else if(kind==0){
     rgb=mix(vec3(.31,.19,.095),vec3(.86,.65,.33),lit)+.24*sh;
     float coord=param.x*3.81972,d=abs(fract(coord+.5)-.5)/max(fwidth(coord),.0001);
     rgb=mix(rgb,vec3(.98,.84,.54),build*.50*(1.-smoothstep(.3,1.2,d)));
   }else{
     rgb=mix(vec3(.98,.72,.26),vec3(1.,.96,.74),lit);
   }
   if(ghost>.5){rgb=kind>=2?vec3(.76,1.,.91):mix(vec3(.25,.61,.62),vec3(.67,.90,.85),lit);}
   if(kind==2)rgb=mix(rgb,vec3(.35,.93,1.),sectionTint);
   color=vec4(rgb,1.);
 }`;
 function compile(type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s}
 const prog=gl.createProgram();gl.attachShader(prog,compile(gl.VERTEX_SHADER,vs));gl.attachShader(prog,compile(gl.FRAGMENT_SHADER,fs));gl.linkProgram(prog);
 if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));gl.useProgram(prog);
 const uniform=Object.fromEntries('eye right up forward C U V scale turn baseAngle profileAngle level Rp Ap kind cut ghost sectionTint build otherSide'.split(' ').map(n=>[n,gl.getUniformLocation(prog,n)]));
 function set(n,v){gl.uniform1f(uniform[n],v)}
 const nx=240,ny=32,points=[],idx=[];
 for(let j=0;j<=ny;j++)for(let i=0;i<=nx;i++)points.push(i/nx,j/ny);
 for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const a=j*(nx+1)+i;idx.push(a,a+1,a+nx+1,a+1,a+nx+2,a+nx+1);}
 const vao=gl.createVertexArray();gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(points),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(idx),gl.STATIC_DRAW);
 function draw(kind){gl.uniform1i(uniform.kind,kind);gl.drawElements(gl.TRIANGLES,idx.length,gl.UNSIGNED_SHORT,0)}
 const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);
 for(const x of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,x,gl.LINEAR);
 for(const x of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,x,gl.CLAMP_TO_EDGE);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([85,150,150,255]));gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
 const zCross=v=>[-v[1],v[0],0];
 const mouth=model([0,0,h+.045],lift);
 function paper(cam,c,alpha){
   if(alpha<=0)return;
   // Transform the camera into the original sheet's coordinates for a perspective-correct instance.
   const inv=p=>{const q=sub(p,c.center);return add(mouth,mul([dot(q,c.u),dot(q,c.v),q[2]],1/c.size));};
   window.showPaper=true;ctx.save();ctx.globalAlpha=alpha;ctx.drawImage(render(shot(inv(cam.eye),inv(cam.target),cam.fov),'subject'),0,0);ctx.restore();
 }
 function ground(cam,c,opacity,door){
   if(opacity<.001)return;
   const scale=.5*c.size,P=projector(cam);
   const points=Array.from({length:81},(_,i)=>{const a=2*pi*i/80;
     const u=door?2.52*Math.cos(a):3.55*Math.sign(Math.cos(a))*Math.pow(Math.abs(Math.cos(a)),.25);
     const v=door?Math.sin(a):2.25*Math.sign(Math.sin(a))*Math.pow(Math.abs(Math.sin(a)),.25);
     const p=add(c.center,add(mul(c.u,scale*u),mul(c.v,scale*v))),dz=p[2]-deskZ;
     return P(add(p,[.21*dz,-.29*dz,-dz+.012]));});
   ctx.save();ctx.filter='blur(10px)';ctx.fillStyle='rgba(13,34,32,'+(.27*opacity)+')';path(ctx,points);ctx.fill();ctx.restore();
 }
 function gate(cam,c,other,t,ghost,cut,outline,body,mark){
   if(body<.001&&outline<.001)return;
   set('Rp',window.wProfile[0]);set('Ap',window.wProfile[1]*(1-(ghost?h*Math.sin(Math.PI*c.station)*(1-ease(0,.88,t)):0)));
   const f=unit(sub(cam.target,cam.eye)),r=unit([f[1],-f[0],0]),u=[r[1]*f[2],-r[0]*f[2],r[0]*f[1]-r[1]*f[0]];
   for(const [key,v] of Object.entries({eye:cam.eye,right:r,up:u,forward:f,C:c.center,U:c.u,V:c.v}))gl.uniform3fv(uniform[key],v);
   gl.viewport(0,0,1920,1080);gl.enable(gl.DEPTH_TEST);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   set('scale',c.size*.5);set('turn',t);set('ghost',ghost?1:0);set('sectionTint',mark);set('cut',cut);set('build',1-ease(.75,1,t));
   if(body>.001&&t>.001){for(const az of [0,pi]){
     set('baseAngle',az);draw(0);
     for(const sign of [-1,1]){set('level',sign);draw(1);draw(3);}
   }
   ctx.save();ctx.globalAlpha=body;ctx.drawImage(surface,0,0);ctx.restore();}
   if(outline>.001){gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);set('cut',10);set('profileAngle',mark>0?0:pi*t);draw(2);
   ctx.save();ctx.globalAlpha=outline;ctx.drawImage(surface,0,0);ctx.restore();}
 }
 function cutPlane(cam,c,z,alpha){
   if(alpha<=.001)return;const P=projector(cam),w=1.53*c.size,b=.81*c.size,center=add(c.center,[0,0,.5*c.size*z]);
   const quad=[[-w,-b],[w,-b],[w,b],[-w,b]].map(([x,y])=>P(add(center,add(mul(c.u,x),mul(c.v,y)))));
   ctx.save();ctx.globalAlpha=alpha;path(ctx,quad);ctx.fillStyle='rgba(73,217,229,.16)';ctx.strokeStyle='rgba(181,251,255,.91)';ctx.lineWidth=2.4;ctx.fill();ctx.stroke();ctx.restore();
 }
 const locations=[-1,-.5,0,.5,1];
 const line4=unit(add(mul(deskRight,1),mul(deskAway,-.28)));
 function guide(cam,ends,alpha){
   if(alpha<=.002)return;const P=projector(cam),offset=add(mul(deskAway,-1.58),[0,0,.05]);
   const a=P(add(ends[0].center,offset)),b=P(add(ends[4].center,offset));
   const dx=b[0]-a[0],dy=b[1]-a[1],l=Math.hypot(dx,dy);if(l<1)return;
   const x=dx/l,y=dy/l;
   ctx.save();ctx.globalAlpha=alpha;ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.lineWidth=2;ctx.strokeStyle='#b5e9df';ctx.stroke();ctx.fillStyle='#d2f9eb';
   ctx.beginPath();ctx.moveTo(b[0],b[1]);ctx.lineTo(b[0]-13*x+4*y,b[1]-13*y-4*x);ctx.lineTo(b[0]-13*x-4*y,b[1]-13*y+4*x);ctx.fill();
   ctx.font='italic 35px Georgia';ctx.textAlign='center';ctx.lineWidth=3;ctx.strokeStyle='#274740';ctx.strokeText('w',(a[0]+b[0])*.5,(a[1]+b[1])*.5+32);ctx.fillText('w',(a[0]+b[0])*.5,(a[1]+b[1])*.5+32);ctx.restore();
 }
 const az0=(166+7+4.5+94.2+1.65+8.6)*rad;
 window.drawNext=k=>{
   const spacing=ease(32,99,k), turn=travel(102,199,k,.21),liftUp=ease(100,158,k);
   const paperOff=ease(108,155,k),ghost=1-ease(170,214,k);
   const section=ease(242,313,k),zcut=2.68*(1-section);
   const regrow=ease(307,399,k),lower=ease(330,409,k);
   const size=1-.12*spacing, yaw=-50*rad*spacing;
   const proportion=ease(32,100,k);window.wProfile=[1.55+.65*proportion,1-.67*proportion];
   const U=[Math.cos(yaw),Math.sin(yaw),0],V=zCross(U);
   const ends=locations.map((v,i)=>{const q=add(mouth,mul(line4,v*3.88*spacing));
     q[2]+=.95*liftUp*(i===4?1-lower:1);
     const station=i/4;
     q[2]-=.5*h*window.wProfile[1]*(1-Math.cos(pi*station))*(1-spacing)*size;
     return {center:q,size,u:U,v:V,station};});
   const aim0=add(wideAim,[0,0,.18]),aim=mix(aim0,add(mouth,[0,0,.53]),spacing);
   const track=ease(220,405,k),target=add(aim,mul(line4,.66*track));
   const cam=shot(polar(target,az0+(4.8*spacing+3*track)*rad,(39.5-8.5*spacing+4*track)*rad,6.92+3.64*spacing-.44*track),target,39);
   window.filmCamera=cam;window.paperState={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,trails:[-1,-1,-1,0]};
   window.showPaper=true;if(!window.chapterFrame)portalEmbedding.renderFrame(0,1920,1080);
   window.wSlices=null;
   const hingeFade=ease(2,29,k),marks=ease(92,111,k),sliceGlow=ease(288,315,k);
   const slice={pivot:mouth,travel:mul(line4,3.88*spacing),pose:[U[0],U[1],size,spacing],lift:.95*liftUp,turn:pi*turn};
   const bandOpacity=(1-.53*spacing)*ghost;
   function pass(mode,alpha,layer='normal'){
     if(alpha<=0)return;
     window.wSlices=mode?{...slice,mode}:null;window.showPaper=true;
     ctx.save();ctx.globalAlpha=alpha;ctx.drawImage(render(cam,layer),0,0);ctx.restore();
   }
   if(hingeFade<1){pass(0,1);pass(2,hingeFade);return composite;}
   if(paperOff<1){
     pass(2,1);pass(3,1-bandOpacity);
   }
   if(paperOff>0){
     window.wSlices=null;window.showPaper=false;
     ctx.save();ctx.globalAlpha=paperOff;ctx.drawImage(render(cam,'bare'),0,0);ctx.restore();
     pass(4,bandOpacity*paperOff,'subject');
   }
   window.wSlices=null;
   if(regrow>0)ground(cam,ends[4],regrow,false);
   guide(cam,ends,.82*ease(51,87,k)*(1-ease(170,214,k)));
   for(let i=0;i<5;i++){
     const c=ends[i],right=i===4;
     if(i>0&&i<4){gate(cam,c,null,turn,true,10,0,ghost*.18,0);continue;}
     if(right&&regrow>0)paper(cam,c,regrow);
     const weight=1;
     const ring=marks*(1-ease(183,212,k));
     const cutLine=right?sliceGlow*(1-ease(367,406,k)):0;
     optics(cam,c,ends,right?1:0,turn,right?zcut:10,weight*(1-(right?ease(303,366,k):0)));
     gate(cam,c,null,turn,false,10,Math.max(ring,cutLine),0,cutLine>0?1:0);
     if(right)cutPlane(cam,c,zcut,(ease(228,252,k)*(1-ease(318,352,k)))*.86);
   }
   return composite;
 };
}})();
