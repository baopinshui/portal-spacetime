// The overlays and the HTML desk share this table-local camera and perspective.
(() => {
const out=document.createElement("canvas");out.width=1920;out.height=1080;
const g=out.getContext("2d",{alpha:false});
const add=(a,b)=>a.map((v,j)=>v+b[j]),sub=(a,b)=>a.map((v,j)=>v-b[j]),mul=(a,s)=>a.map(v=>v*s),dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>mul(a,1/Math.hypot(...a));
const lerp=(a,b,u)=>a+(b-a)*u,mix=(a,b,u)=>add(mul(a,1-u),mul(b,u));
const smooth=(a,b,x)=>{const t=Math.min(1,Math.max(0,(x-a)/(b-a)));return t*t*(3-2*t)};
const pi=Math.PI,tau=2*pi,rad=pi/180,Z=[0,0,1],seq=(n,a,b)=>Array.from({length:n},(_,i)=>lerp(a,b,i/(n-1))),S=seq(31,-1,1),A=seq(121,0,tau);
const rot=(p,a)=>[p[0]*Math.cos(a)-p[1]*Math.sin(a),p[0]*Math.sin(a)+p[1]*Math.cos(a),p[2]];
const focus=[0,1.2,1.5],home=[[-2.55,.55,1.98],[2.55,1.65,1.98]];
const color={line:'#ffffff',ring:'#ffc66a',blue:'#59c6ff',yes:'#00ff00',no:'#ff0000'};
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
precision highp float;in vec2 uv;out vec4 col;uniform sampler2D pic;uniform float strength;uniform mat3 H;uniform vec4 rect;
void main(){
 vec2 screen=rect.xy+vec2(uv.x,1.-uv.y)*rect.zw;vec3 local=inverse(H)*vec3(screen,1.);vec2 p=local.xy/local.z;float r=length(p);
 float angle=strength*1.85*pow(max(0.,1.-r*r),2.);
 float c=cos(angle),s=sin(angle);vec2 q=mat2(c,s,-s,c)*p;
 q*=1.-strength*.18*(1.-smoothstep(0.,1.,r));
 vec3 ray=H*vec3(q,1.);vec3 rgb=texture(pic,ray.xy/ray.z).rgb;
 col=vec4(rgb,1.);
}`));gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));gl.useProgram(prog);
const texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
const force=gl.getUniformLocation(prog,'strength');
const linked=document.createElement("canvas");linked.width=1280;linked.height=720;
const lg=linked.getContext("2d");
const Hloc=gl.getUniformLocation(prog,"H"),boxloc=gl.getUniformLocation(prog,"rect");
function traceView(picture,bend,points,matrix){
 const xs=points.map(q=>q[0]),ys=points.map(q=>q[1]);
 const x=Math.floor(Math.min(...xs))-2,y=Math.floor(Math.min(...ys))-2,w=Math.ceil(Math.max(...xs))-x+2,h=Math.ceil(Math.max(...ys))-y+2;
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,picture);
 gl.uniformMatrix3fv(Hloc,false,matrix);gl.uniform4f(boxloc,x/1920,y/1080,w/1920,h/1080);
 gl.uniform1f(force,bend);gl.drawArrays(gl.TRIANGLES,0,3);g.drawImage(lensCanvas,x,y,w,h);
}
window.drawProperties=function(n){
 const f=4339+n,t=n/60;
 const az=(-4+2.15*716/60+.64*t+(2.15-.64)*1.8*(1-Math.exp(-t/1.8)))*rad;
 const eye=add(focus,[13.348*Math.sin(az),-13.348*Math.cos(az),5.546]);
 const F=unit(sub(focus,eye)),R=unit(cross(F,Z)),U=cross(R,F),fl=540/Math.tan(18.5*rad);
 const project=p=>{const d=sub(p,eye),k=fl/dot(d,F);return [960+k*dot(d,R),540-k*dot(d,U)]};
 const poly=(ps,col,width=2,alpha=1,close=false)=>{if(alpha<=.001)return;g.save();g.strokeStyle=col;g.globalAlpha=alpha;g.lineWidth=width;g.lineJoin='round';g.lineCap='round';g.beginPath();ps.forEach((p,i)=>{const q=project(p);i?g.lineTo(...q):g.moveTo(...q)});if(close)g.closePath();g.stroke();g.restore()};
 function plate(e,target,w,h){window.introCam={eye:e,target};return portalEmbedding.renderFrame(0,w,h)}
 g.drawImage(plate(eye,focus,1920,1080),0,0);
 const intro=smooth(4360,4499,f), comparison=smooth(4515,4592,f)*(1-smooth(6090,6154,f));
 const scale=1+.27*intro;g.fillStyle="rgba(5,6,8,"+(.40*intro)+")";g.fillRect(0,0,1920,1080);
 const side=smooth(4480,4600,f)*(1-smooth(4945,5040,f));
 const front=smooth(4945,5040,f)*(1-smooth(6080,6165,f));
 const inside=smooth(4990,5065,f)*(1-smooth(5575,5650,f));
 const disk=smooth(5575,5650,f)*(1-smooth(6095,6160,f));
 const symmetry=smooth(6110,6205,f);
 const trackBoost=smooth(6760,6800,f)*(1-smooth(6897,6965,f));
 const orient=smooth(6685,6755,f), slide=smooth(6613,6670,f);
 const follow=0;
 const independent=smooth(6897,7080,f),ind2=smooth(7020,7210,f);
 const mid=[0,1.1,1.98],spin=.42*orient;
 const c=home.map((h,i)=>{
   const initial=mix(h,add(focus,add(mul(R,i?2.90:-2.90),[0,0,.48])),intro);
   const spread=(i?1:-1)*.72*smooth(6480,6570,f)*(1-smooth(6930,7010,f));const pair=add(add(mid,rot(sub(initial,mid),spin)),mul(R,.55*slide+spread));
   return add(add(pair,mul([Math.cos(az-.02),Math.sin(az-.02),0],follow)),add(mul(R,i?-.40*ind2:-.48*independent),[0,i?.90*ind2:-.5*independent,i?.42*ind2:.23*independent]));
 });
 const bases=c.map((p,i)=>{
   const a0=(i?-27:30)*rad, facing=az+(i?-.14:.14);
   let a=lerp(a0,Math.atan2(eye[1]-p[1],eye[0]-p[0])+pi-.026,side);
   a=lerp(a,facing+((i?-.28:(.35+.96*Math.sin(pi*smooth(5625,5945,f))))*disk),front);
   a+=spin+(i?-1.10*ind2:.83*independent);
   return a;
 });
 const axes=bases.map(a=>[Math.cos(a),Math.sin(a),0]),normals=axes.map(h=>cross(Z,h));
 const point=(i,x,y,z)=>add(c[i],add(mul(axes[i],x),add(mul(normals[i],y),mul(Z,z))));
 const circles=c.map((_,i)=>A.map(a=>point(i,1.27*scale*Math.cos(a),0,1.27*scale*Math.sin(a))));
 // In the frame following the portals, map every lattice vertex with one
 // longitudinal Lorentz contraction and a common translation.
 const axis=[Math.cos(az-.02),Math.sin(az-.02),0];
 function boostGrid(p,i){
   return add(p,mul(axis,-.52*trackBoost*dot(sub(p,c[i]),axis)));
 }
 // A bounded lattice in each door's own coordinates. Its boundary faces
 // stay pinned while interior planes pass through the observation volume.
 function knots(direction){
   if(f<=6760||f>=6950)return [-1,-.5,0,.5,1];
   const phase=-.5*Math.round(4*direction)*smooth(6760,6950,f),result=[-1,1];
   for(let j=-8;j<=8;j++){const x=.5*j+phase;if(x>-.99999&&x<.99999)result.push(x);}
   return result;
 }
 for(const i of [1,0]){
   const cube=(1-disk)*(1-.64*symmetry)*(1+1.42*trackBoost);
   const warp=side*(i===1?1:0)*smooth(4540,4640,f);
   // Retain the near and far grid layers around the aperture.
   const layers=[[],[]],gsize=1.55*scale;
   const planes=[knots(dot(axes[i],axis)),knots(dot(normals[i],axis)),knots(0)];
   for(let ax=0;ax<3;ax++)for(const a of planes[ax===0?1:0])for(const b of planes[ax===2?1:2]){
    for(const sign of [-1,1]){
     let coords=seq(warp>.001?13:2,sign<0?-1:0,sign<0?0:1).map(v=>ax===0?[v,a,b]:ax===1?[a,v,b]:[a,b,v]);
     let midY=(coords[0][1]+coords.at(-1)[1])*.5;
     let pts=coords.map(([x,y,z])=>{let bend=Math.exp(-2*z*z)*Math.exp(-.68*(y*y+x*x));return point(i,gsize*x*(1-.43*warp*bend),gsize*y*(1-.53*warp*bend),gsize*z*(1+.19*warp*Math.exp(-2*(x*x+y*y))));}).map(p=>boostGrid(p,i));
     if(f>=6740){
       const vside=Math.sign(dot(sub(eye,c[i]),normals[i])),signed=p=>dot(sub(p,c[i]),normals[i])*vside;
       const p=pts[0],q=pts.at(-1),a=signed(p),b=signed(q);
       if(a*b<0){const h=mix(p,q,a/(a-b));layers[Number(a>0)].push([p,h]);layers[Number(b>0)].push([h,q]);}
       else layers[Number(a+b>0)].push(pts);
     }else layers[Number(midY*dot(sub(eye,c[i]),normals[i])>0)].push(pts);
    }
   }
   const layer=(k)=>{if(cube>.005)for(const ps of layers[k])poly(ps,color.line,1.75,cube*(k?.84:.65)*(1-.32*inside))};
   layer(0);
   const sphere=i===1?disk:0,faceWeight=1-sphere;
   if(faceWeight>.002){
     g.save();g.beginPath();circles[i].forEach((p,j)=>j?g.lineTo(...project(p)):g.moveTo(...project(p)));g.closePath();g.clip();g.globalAlpha=faceWeight;
     const va=pi+bases[1-i]-bases[i],warpView=p=>add(c[1-i],rot(sub(p,c[i]),va));
     const exit=1-i,ve=warpView(eye),vt=warpView(focus);
     const remote=plate(ve,vt,inside>.001?1280:640,inside>.001?720:360);
     if(inside<=.001)g.drawImage(remote,0,0,1920,1080);
     else{
       lg.drawImage(remote,0,0,1280,720);
       const vf=rot(F,va),vr=rot(R,va),vu=rot(U,va);
       const map=p=>{const v=sub(p,ve),k=fl*2/3/dot(v,vf);return [640+k*dot(v,vr),360-k*dot(v,vu)]};
       const exitSide=-Math.sign(dot(sub(ve,c[exit]),normals[exit]));
       lg.strokeStyle="rgba(255,255,255,"+(.95*inside)+")";lg.lineWidth=1.9;lg.beginPath();
       for(const a of [-1,-.5,0,.5,1])for(const b of [-1,-.5,0,.5,1])for(let axis=0;axis<3;axis++){
         const along=v=>axis===0?[v,a,b]:axis===1?[a,v,b]:[a,b,v];
         const path=[along(axis===1?0:-1),along(axis===1?exitSide:1)];
         if(axis!==1&&a*exitSide<0&&axis===0)continue;
         if(axis===2&&b*exitSide<0)continue;
         for(let j=0;j<2;j++){const p=map(point(exit,...path[j].map(v=>v*gsize)));if(j)lg.lineTo(...p);else lg.moveTo(...p);}
       }
       lg.stroke();
       const homogeneous=v=>{const z=dot(v,F);return [.5*z+fl*dot(v,R)/1920,.5*z-fl*dot(v,U)/1080,z]};
       const matrix=[...homogeneous(mul(axes[i],1.27*scale)),...homogeneous(mul(Z,1.27*scale)),...homogeneous(sub(c[i],eye))];
       if(i===0)g.drawImage(linked,0,0,1920,1080);
       else traceView(linked,inside*smooth(5010,5130,f)*(.94+.06*Math.cos(.74*t)),circles[i].map(project),matrix);
     }
     g.restore();
     poly(circles[i],f<4470?'#fcefe4':color.ring,lerp(2,4,intro),faceWeight,true);
   }
   if(disk>.001){
     if(i===0)for(const a of [0,pi/2])poly([-1,1].map(v=>point(i,1.27*scale*v*Math.cos(a),0,1.27*scale*v*Math.sin(a))),color.ring,2,disk*.83);
     else{
      const circ=A.map(a=>add(c[i],add(mul(R,1.27*scale*Math.cos(a)),mul(U,1.27*scale*Math.sin(a)))));poly(circ,color.ring,3,disk,true);
      for(const a of [0,pi/2])poly(A.map(v=>point(i,1.27*scale*Math.cos(a)*Math.cos(v),1.27*scale*Math.sin(a)*Math.cos(v),1.27*scale*Math.sin(v))),color.ring,2.4,.98*disk);
      for(const z of [-.53,0,.53])poly(A.map(v=>point(i,1.27*scale*Math.sqrt(1-z*z)*Math.cos(v),1.27*scale*Math.sqrt(1-z*z)*Math.sin(v),1.27*scale*z)),color.ring,2.0,.92*disk);
     }
   }
   layer(1);
   if(comparison>.01){
      const [x,y]=project(add(add(c[i],mul(Z,-1.76)),mul(R,2.14)));g.save();g.translate(x,y);g.scale(2.45,2.45);g.translate(-x,-y);g.globalAlpha=comparison;g.fillStyle="rgba(16,18,20,.76)";g.beginPath();g.arc(x,y,21,0,tau);g.fill();g.strokeStyle=i?color.no:color.yes;g.lineWidth=5.5;g.lineCap='round';g.lineJoin='round';g.beginPath();
      if(i){g.moveTo(x-10,y-10);g.lineTo(x+10,y+10);g.moveTo(x+10,y-10);g.lineTo(x-10,y+10)}else{g.moveTo(x-14,y);g.lineTo(x-4,y+10);g.lineTo(x+15,y-12)}g.stroke();g.restore();
   }
 }
 const intervals=[[6613,6685],[6685,6760],[6760,6897]];
 const selected=intervals.findIndex(([begin,end])=>f>=begin&&f<end);
 if(selected>=0){
   const [begin,end]=intervals[selected],legend=smooth(begin,begin+6,f)*(1-smooth(end-6,end,f));
   const pa=project(c[0]),pb=project(c[1]);
   const X=(pa[0]+pb[0])/2,Y=(pa[1]+pb[1])/2-12;
   const rgb=[[239,68,85],[132,201,63],[62,143,255]];
   const col=(j,k=1)=>'rgb('+rgb[j].map(v=>Math.min(255,Math.round(v*k))).join(',')+')';
   const unitAxes=[[1,0,0],[0,1,0],[0,0,1]];
   const twist=spin;
   const view=unit([.62,.71,.44]),hor=unit(cross(Z,view)),ver=cross(view,hor);
   function gp(v){const p=rot(v,twist);return [X+dot(p,hor),Y-dot(p,ver),dot(p,view)];}
   function path(points,fill,stroke,width=1){
      g.beginPath();points.forEach((p,k)=>k?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));
      if(fill){g.closePath();g.fillStyle=fill;g.fill();}
      if(stroke){g.strokeStyle=stroke;g.lineWidth=width;g.stroke();}
   }
   g.save();g.globalAlpha=legend;g.lineJoin='round';g.lineCap='round';
   if(selected===1){
      g.beginPath();g.arc(X,Y,73,0,tau);g.strokeStyle='#dcdde0';g.lineWidth=2;g.stroke();
      const arcs=[];
      for(let j=0;j<3;j++){
         const z=unitAxes[(j+1)%3],w=unitAxes[(j+2)%3];
         const pts=seq(97,0,tau).map(a=>gp(add(mul(z,65*Math.cos(a)),mul(w,65*Math.sin(a)))));
         for(let k=0;k<96;k++)arcs.push({p:pts.slice(k,k+2),j,depth:(pts[k][2]+pts[k+1][2])/2});
      }
      arcs.sort((a,b)=>a.depth-b.depth);
      for(const a of arcs){g.globalAlpha=legend*(a.depth<0?.36:1);path(a.p,null,col(a.j),a.depth<0?3:5.5);}
   }else{
      const axes=unitAxes.map((axis,j)=>({axis,j,end:gp(mul(axis,79))})).sort((a,b)=>a.end[2]-b.end[2]);
      for(const {axis,j,end} of axes){
         const base=gp(mul(axis,54));path([[X,Y],base],null,'rgba(18,20,24,.75)',7);path([[X,Y],base],null,col(j),4.8);
         const v=unitAxes[(j+1)%3],w=unitAxes[(j+2)%3];
         const rim=seq(17,0,tau).map(a=>gp(add(mul(axis,52),add(mul(v,8.6*Math.cos(a)),mul(w,8.6*Math.sin(a))))));
         const faces=rim.slice(0,-1).map((p,k)=>({p:[p,rim[k+1],end],z:(p[2]+rim[k+1][2])/2,b:.85+.2*Math.cos(k*tau/16-.8)})).sort((a,b)=>a.z-b.z);
         for(const face of faces)path(face.p,col(j,face.b),col(j,face.b),.5);
         if(selected===2){const tag=gp(mul(axis,95));g.font='italic bold 24px Georgia';g.textAlign='center';g.textBaseline='middle';g.lineWidth=3;g.strokeStyle='#24252a';g.strokeText('v',tag[0]+(j===2?11:0),tag[1]);g.fillStyle=col(j);g.fillText('v',tag[0]+(j===2?11:0),tag[1]);}
      }
      g.beginPath();g.arc(X,Y,8.5,0,tau);g.fillStyle='#46484b';g.fill();g.lineWidth=2;g.strokeStyle='#e7e8e9';g.stroke();
   }
   g.restore();

 }

 return out;
};
})();




