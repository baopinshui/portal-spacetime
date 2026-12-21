// Midpoint displacement adapted from three.js r150 LightningStrike (MIT).
// Time is the frame time, with no stateful RNG. The strip remains in view
// space all the way to the depth test against the room and the held mesh.
// Fixed-endpoint expansion for a nearby material anchor. With the affine
// parameter in [0,1], the acceleration is -m0 exp(-2 int A) A^sharp. The Green
// kernel of d²/dt² with both endpoints fixed is -min(t,u)(1-max(t,u)).
// Collocate the curvature correction in increasing powers of the field,
// without reverse tracing the image or changing a ray step.
function anchorVector(o,x){
 const d=add(x,o.eye,-1),p=o.p,g=gamma(p),length=Math.hypot(...d);
 if(!o.spacelike)return add(d,p,length+dot(p,d)/(g+1));
 const n=16;
 let u=d,points=Array.from({length:n},(_,i)=>add(o.eye,d,(i+.5)/n));
 for(let order=0;order<4;order++){
   const ct=dot(p,u)/g,m=dot(u,u)-ct*ct;
   let prev=o.eye,angle=0;
   const f=points.map(pt=>{
     angle+=transportAngle(prev,pt);prev=pt;
     return mul(field(pt,rr(pt)<1),-m*Math.exp(2*K*angle)/n);
   });
   u=f.reduce((v,a,j)=>add(v,a,(j+.5)/n-1),d);
   if(order<3)points=points.map((_,i)=>{
     const t=(i+.5)/n;
     let pt=add(o.eye,u,t);
     for(let j=0;j<i;j++)pt=add(pt,f[j],(i-j)/n);
     return add(pt,f[i],.125/n);
   });
 }
 return mul(unit(add(u,p,-dot(p,u)/(g*(g+1)))),length);
}
function installArcs(){
 const p=build(`#version 300 es
 precision highp float;
 in vec2 edge;
 in float level,spot;
 out vec4 frag;
 void main(){
   float d=length(edge);
   float halo=exp(-4.*d*d),core=exp(-195.*d*d),line=exp(-44.*d*d);
   vec3 color=vec3(1.,.32,.028)*halo*.42+vec3(1.,.52,.12)*line*.62+vec3(1.,.97,.76)*core;
   if(spot>.5)color=vec3(1.,.35,.035)*halo*.64+vec3(1.,.82,.54)*line;
   frag=vec4(level*color,0.);
 }`,`#version 300 es
 layout(location=0) in vec3 point;
 layout(location=1) in vec2 offset;
 layout(location=2) in vec2 radial;
 layout(location=3) in vec2 flags;
 uniform vec2 lens;
 out vec2 edge;
 out float level,spot;
 void main(){
   gl_Position=vec4(point.xy*lens+offset*point.z,point.z-.04,point.z);
   edge=radial;level=flags.x;spot=flags.y;
 }`);
 const lens=gl.getUniformLocation(p,'lens'),vao=gl.createVertexArray(),buffer=gl.createBuffer();
 gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
 for(let i=0;i<4;i++){
   gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,i?2:3,gl.FLOAT,false,36,[0,12,20,28][i]);
 }
 gl.bindVertexArray(null);
 function noise(k,t){
   const f=j=>{const a=Math.sin(1357*k+349*j+45.67)*45683.256;return 2*(a-Math.floor(a))-1;};
   const i=Math.floor(t),s=ease(t-i);return (1-s)*f(i)+s*f(i+1);
 }
 return (w,h,o,lensX,tips,cap)=>{
   const a=o.chair,load=o.tool.load,aspect=w/h,vertices=[],time=o.time;
   const pts=[[0,0],[1,0],[1,1],[0,0],[1,1],[0,1]];
   function glow(pos,r,b){
     if(pos[2]<=.02)return;
     for(const [u,v] of pts){
       const x=2*u-1,y=2*v-1;
       vertices.push(...pos,x*r/aspect,y*r,x,y,b,1);
     }
   }
   function cable(A,B,amp,j){
     const path=[A];
     function split(x,y,k,i){
       if(i===5){path.push(y);return;}
       // Space vertices uniformly in projection. A metric midpoint alone
       // puts nearly all the fine detail at the distant end of a short arc.
       const w=x[2]/(x[2]+y[2]),mid=linear(x,y,1-w,w);
       const d=add(mul(y,1/y[2]),x,-1/x[2]);
       const f=3.1*1.67**i*time;
       const delta=amp*mid[2]*.88**i*noise(k,f);
       const m=mul(add(mid,[-d[1],d[0],0],delta),1+.043*noise(k+37,f)*.54**i);
       split(x,m,2*k,i+1);split(m,y,2*k+1,i+1);
     }
     split(A,B,41+53*j,0);
     const ribbon=[];
     for(let i=0;i<path.length;i++){
       const m=path[Math.max(0,i-1)],n=path[Math.min(i+1,path.length-1)];
       const x=n[0]*m[2]-m[0]*n[2],y=n[1]*m[2]-m[1]*n[2];
       const len=Math.hypot(x,y);
       if(!len)continue;
       const wid=(.015+.003*noise(j,time*14))*(1-.22*i/(path.length-1));
       ribbon.push([path[i],-y/len*wid/aspect,x/len*wid]);
     }
     const bright=load*(.88+.17*noise(j+7,19*time));
     for(let i=1;i<ribbon.length;i++)for(const [u,v] of pts){
       const [pos,x,y]=ribbon[i-1+u],s=2*v-1;
       vertices.push(...pos,s*x,s*y,s,0,bright,0);
     }
   }
   glow(cap,.067,.5+.32*load);
   if(a&&load>.015&&(a.phase==='held'||a.phase==='pull')){
     const lf=1/Math.tan(o.hfov*Math.PI/360),worldScale=1/o.scale;
     const offsets=[[-3.70,-10.82,-.81],[-.44,-10.10,-7.22],[-3.29,-6.35,-3.60]];
     for(let j=0;j<3;j++){
       const A=tips[j];
       const target=add(a.pos,rot(add(offsets[j],chairShape.pivot,-1),a.yaw),o.transform.unit*a.scale);
       const d=mul(anchorVector(o,target),worldScale);
       const B=[0,3,6].map(i=>dot(o.basis.slice(i,i+3),d));
       B[0]*=lf/lensX;B[1]*=lf/lensX;
       if(B[2]>.06&&A[2]>.06){
         cable(A,B,.156,j);glow(A,.055,load);glow(mul(B,.981),.038,load*.82);
       }
     }
   }
   gl.useProgram(p);gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
   gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(vertices),gl.STREAM_DRAW);
   gl.uniform2f(lens,lensX,lensX*aspect);
   gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);gl.depthMask(false);
   gl.drawArrays(gl.TRIANGLES,0,vertices.length/9);
   gl.depthMask(true);gl.disable(gl.BLEND);
 };
}