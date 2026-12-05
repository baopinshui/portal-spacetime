function boundSurface(){
 const canvas=document.createElement('canvas');canvas.width=1920;canvas.height=1080;
 const gl=canvas.getContext('webgl2',{alpha:false,antialias:true,preserveDrawingBuffer:true});
 const program=gl.createProgram();
 function shader(type,body){const sh=gl.createShader(type);gl.shaderSource(sh,body);gl.compileShader(sh);if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));gl.attachShader(program,sh);}
 shader(gl.VERTEX_SHADER,`#version 300 es
 layout(location=0)in vec4 point;layout(location=1)in vec4 shade;layout(location=2)in vec2 grid;
 out vec4 ink;out vec2 uv;void main(){gl_Position=point;ink=shade;uv=grid;}`);
 shader(gl.FRAGMENT_SHADER,`#version 300 es
 precision highp float;in vec4 ink;in vec2 uv;out vec4 color;
 uniform int mode;
 void main(){
 if(mode==2){color=ink;return;}
 vec2 d=abs(fract(uv+.5)-.5)/max(fwidth(uv),vec2(.00001));
 float wire=1.-smoothstep(.05,1.00,min(d.x,d.y));
 if(mode==1){color=vec4(.69,.83,.81,.065+.29*wire);return;}
 color=vec4(mix(ink.rgb,vec3(.72,.85,.82),.30*wire),1.);
 }`);
 gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));gl.useProgram(program);
 const mode=gl.getUniformLocation(program,'mode');gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
 for(const [idx,count,off] of [[0,4,0],[1,4,16],[2,2,32]]){gl.enableVertexAttribArray(idx);gl.vertexAttribPointer(idx,count,gl.FLOAT,false,40,off);}
 const pi=Math.PI,R=2,a=.36,light=[.35,-.46,-.82];
 const sub=(p,q)=>p.map((x,i)=>x-q[i]),dot=(p,q)=>p.reduce((sum,x,i)=>sum+x*q[i],0),unit=v=>v.map(x=>x/(Math.hypot(...v)||1)),cross=(p,q)=>[p[1]*q[2]-p[2]*q[1],p[2]*q[0]-p[0]*q[2],p[0]*q[1]-p[1]*q[0]];
 return function render(n,w,cam,h,laps,mark,yaw,pitch){
   if(canvas.width!==w)canvas.width=w;
   gl.viewport(0,0,w,1080);gl.clearColor(17/255,22/255,25/255,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);
   const back=unit(sub(cam.eye,cam.target)),right=unit(cross([0,0,1],back)),up=cross(back,right),focal=1/Math.tan(cam.fov*pi/360);
   const project=p=>{const d=sub(p,cam.eye),z=-dot(d,back);return [dot(d,right)*focal*1080/w,dot(d,up)*focal,z-.04,z];};
   const buffer=[],zero=[0,0];
   function vert(p,col,uv=zero){buffer.push(...p,...col,...uv);}
   function geo(zone,t,u){
     const b=a-h*Math.cos(t),z=h*Math.sin(t),be=(u-.5)*pi;
     if(zone<2)return [-R+2*R*u,(zone===0?1:-1)*b,z];
     return [(zone===2?1:-1)*(R+b*Math.cos(be)),b*Math.sin(be),z];
   }
   // World axes agree with the enlarged cone from the preceding shot.
   function world(p){return [-p[0],p[1],p[2]];}
   function mesh(near){
    const singular=Math.acos(a/h),side=near?-1:1,th=[0];
    for(const [lo,hi,num] of [[0,singular,16],[singular,pi/2,5]])for(let j=1;j<=num;j++)th.push(side*(lo+(hi-lo)*j/num));
    for(let zone=0;zone<4;zone++){
      const cnt=zone<2?12:32,rows=th.map(t=>Array.from({length:cnt+1},(_,i)=>{
       const u=i/cnt,p=geo(zone,t,u),be=(u-.5)*pi;
       const N=zone<2?[0,(zone===0?1:-1)*Math.cos(t),-Math.sin(t)]:[(zone===2?-1:1)*Math.cos(t)*Math.cos(be),Math.cos(t)*Math.sin(be),-Math.sin(t)];
       const d=.55+.44*Math.abs(dot(N,light));
       const tint=zone<2?[.45,.64,.64]:[.50,.72,.68];
       return [project(world(p)),[...tint.map(v=>v*d),1],[u*(zone<2?8:7),t/pi*12]];
      }));
      for(let j=1;j<rows.length;j++)for(let i=1;i<=cnt;i++)for(const q of [rows[j-1][i-1],rows[j][i-1],rows[j][i],rows[j-1][i-1],rows[j][i],rows[j-1][i]])vert(...q);
    }
   }
   mesh(false);const solidEnd=buffer.length/10;mesh(true);const meshEnd=buffer.length/10;
   const r=h-a,L=4*R+2*pi*r;
   function orbit(f){
     let l=((f%1+1)%1)*L;
     if(l<2*R)return [-R+l,-r,0];l-=2*R;
     if(l<pi*r){const be=pi/2-l/r;return [R-r*Math.cos(be),-r*Math.sin(be),0];}l-=pi*r;
     if(l<2*R)return [R-l,r,0];l-=2*R;const be=-pi/2+l/r;return [-R+r*Math.cos(be),-r*Math.sin(be),0];
   }
   function stroke(pts,width,ink,bias){
     if(pts.length<2)return;
     const proj=pts.map(p=>project(world(p))),a=[],b=[];
     for(let i=0;i<proj.length;i++){
       const s=proj[Math.max(0,i-1)],e=proj[Math.min(proj.length-1,i+1)],p=proj[i];
       const dx=w*(e[0]/e[3]-s[0]/s[3]),dy=1080*(e[1]/e[3]-s[1]/s[3]),mag=Math.hypot(dx,dy)||1;
       const kx=-dy/mag*width*p[3]/w,ky=dx/mag*width*p[3]/1080;
       a.push([p[0]+kx,p[1]+ky,p[2]-bias*p[3],p[3]]);b.push([p[0]-kx,p[1]-ky,p[2]-bias*p[3],p[3]]);
     }
     for(let i=1;i<pts.length;i++)for(const p of [a[i-1],b[i-1],a[i],a[i],b[i-1],b[i]])vert(p,ink);
   }
   function dotMark(pos,size,ink,bias){
     const p=project(world(pos));for(let i=0;i<30;i++)for(const t of [null,2*pi*i/30,2*pi*(i+1)/30]){
       const q=p.slice();if(t!==null){q[0]+=2*size*Math.cos(t)*p[3]/w;q[1]+=2*size*Math.sin(t)*p[3]/1080;}q[2]-=bias*q[3];vert(q,ink);
     }
   }
   function portion(start,end,width,ink,z){
     const N=Math.ceil((end-start)*540);if(N<1)return;stroke(Array.from({length:N+1},(_,i)=>orbit(start+(end-start)*i/N)),width,ink,z);
   }
   if(laps>0){
     const start=.082,end=start+laps,first=Math.max(start,end-1);
     portion(first,end,9,[.18,.15,.10,1],.00032);
     portion(first,end,5.2,[.96,.69,.24,1],.00045);
     portion(Math.max(first,end-.095),end,6.4,[1,.91,.55,1],.0006);
     if(laps>.075){dotMark(orbit(start),5,[.12,.19,.20,1],.00062);dotMark(orbit(start),3.1,[1.,.96,.79,1],.00065);}
     dotMark(orbit(end),8.6,[.22,.15,.08,1],.0007);dotMark(orbit(end),6.3,[1,.95,.68,1],.00083);
   }
   const inkEnd=buffer.length/10;
   if(mark>0){
     const s=.72*h,t=s/h,b=a-h*Math.cos(t),p=[1.38,b,h*Math.sin(t)],f0=project(world(p)),pa=project(world([p[0]+.15*Math.cos(pitch)*Math.cos(yaw),p[1]+.15*Math.sin(t)*Math.sin(pitch),p[2]+.15*Math.cos(t)*Math.sin(pitch)]));
     const dx=(pa[0]/pa[3]-f0[0]/f0[3])*w,dy=(pa[1]/pa[3]-f0[1]/f0[3])*1080,len=Math.hypot(dx,dy);
     const dx0=dx/len,dy0=dy/len;
     for(const [scale,col] of [[1,[.08,.13,.14,mark]],[.68,[.71,.99,1.,mark]]]){
       for(const [x,y] of [[12,0],[-8,8],[-8,-8]]){
        const q=f0.slice();q[0]+=scale*(dx0*x-dy0*y)*2*f0[3]/w;q[1]+=scale*(dy0*x+dx0*y)*2*f0[3]/1080;q[2]=-.2*q[3];vert(q,col);
       }
     }
   }
   gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(buffer),gl.DYNAMIC_DRAW);
   gl.uniform1i(mode,0);gl.depthMask(true);gl.disable(gl.BLEND);gl.drawArrays(gl.TRIANGLES,0,solidEnd);
   gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);gl.uniform1i(mode,1);gl.drawArrays(gl.TRIANGLES,solidEnd,meshEnd-solidEnd);
   gl.uniform1i(mode,2);gl.depthFunc(gl.LEQUAL);gl.drawArrays(gl.TRIANGLES,meshEnd,inkEnd-meshEnd);
   // The camera is a diagram marker; keep it readable through the foreground sheet.
   gl.disable(gl.DEPTH_TEST);if(inkEnd<buffer.length/10)gl.drawArrays(gl.TRIANGLES,inkEnd,buffer.length/10-inkEnd);
   gl.depthMask(true);gl.disable(gl.BLEND);return canvas;
 };
}
