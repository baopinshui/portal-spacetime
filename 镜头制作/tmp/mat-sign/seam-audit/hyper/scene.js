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
const target=[0,1.1,1.27],home=[[-2.74,.44,1.99],[2.73,1.72,1.99]];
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
const shellCanvas=document.createElement('canvas'),SW=560;
shellCanvas.width=shellCanvas.height=SW;
const sg=shellCanvas.getContext('webgl2',{alpha:true,premultipliedAlpha:false,preserveDrawingBuffer:true});
let shellProgram;
function initShell(){
 const {data,scale:worldScale,cy}=window.shellEnvironment;
 const tris=[],co=.08/Math.hypot(.08,1.13),si=-1.13/Math.hypot(.08,1.13);
 for(let j=0;j<data.length;j+=36){
   const pos=[],uv=[];
   for(let k=0;k<3;k++){const t=j+k*12,x=data[t]/worldScale,y=(data[t+1]-cy)/worldScale;
     pos.push([co*x+si*y,-si*x+co*y,data[t+2]/worldScale]);uv.push([data[t+6],data[t+7]]);
   }
   const edge1=sub(pos[1],pos[0]),edge2=sub(pos[2],pos[0]);if(Math.hypot(...cross(edge1,edge2))<1e-8)continue;
   const lo=[0,1,2].map(k=>Math.min(...pos.map(p=>p[k]))),hi=[0,1,2].map(k=>Math.max(...pos.map(p=>p[k])));
   tris.push({lo,hi,ctr:mix(lo,hi,.5),pixels:[...pos[0],uv[0][0],...edge1,uv[0][1],...edge2,0,data[j+8],data[j+9],data[j+10],data[j+11],...sub(uv[1],uv[0]),...sub(uv[2],uv[0])]});
 }
 const nodes=[],leaf=[];
 function build(idx){
  const lo=[Infinity,Infinity,Infinity],hi=lo.map(v=>-v);
  for(const i of idx)for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],tris[i].lo[k]);hi[k]=Math.max(hi[k],tris[i].hi[k]);}
  const n=nodes.length;nodes.push(null);let a,b;
  if(idx.length<=6){a=-(leaf.length+1);b=idx.length;leaf.push(...idx);}
  else{const ext=sub(hi,lo),k=ext.indexOf(Math.max(...ext));idx.sort((i,j)=>tris[i].ctr[k]-tris[j].ctr[k]);let m=idx.length>>1;a=build(idx.slice(0,m));b=build(idx.slice(m));}
  nodes[n]=[...lo,a,...hi,b];return n;
 }
 build(tris.map((_,i)=>i));
 function compile(t,src){const sh=sg.createShader(t);sg.shaderSource(sh,src);sg.compileShader(sh);if(!sg.getShaderParameter(sh,sg.COMPILE_STATUS))throw Error(sg.getShaderInfoLog(sh));return sh;}
 shellProgram=sg.createProgram();sg.attachShader(shellProgram,compile(sg.VERTEX_SHADER,`#version 300 es
 out vec2 uv;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);uv=p;gl_Position=vec4(2.*p-1.,0.,1.);}`));
 sg.attachShader(shellProgram,compile(sg.FRAGMENT_SHADER,`#version 300 es
 precision highp float;precision highp int;precision highp sampler2D;
 in vec2 uv;out vec4 frag;uniform sampler2D nodes,tri,art,signatureInk;
 uniform vec3 eye,fw,rt,up,center;uniform vec4 rect;uniform float radius;
 vec4 node(int n){return texelFetch(nodes,ivec2(n%1024,n/1024),0);}
 vec4 face(int n){return texelFetch(tri,ivec2(n%1024,n/1024),0);}
 bool box(vec3 ro,vec3 invD,vec3 a,vec3 b,float limit){
 vec3 t0=(a-ro)*invD,t1=(b-ro)*invD,l=min(t0,t1),h=max(t0,t1);
 return max(0.,max(l.x,max(l.y,l.z)))<=min(limit,min(h.x,min(h.y,h.z)));}
 void main(){vec2 px=rect.xy+vec2(uv.x,1.-uv.y)*rect.zw;
 vec3 d=normalize(fw+rt*(px.x-960.)/1614.04+up*(540.-px.y)/1614.04);
 vec3 oc=eye-center;float t0=-dot(oc,d),ds=radius*radius-dot(oc+t0*d,oc+t0*d);if(ds<0.)discard;
 vec3 p=eye+d*(t0-sqrt(ds)),n=normalize(p-center);
 vec3 ro=p+vec3(-9.0,4.4,1.35),rd=reflect(d,n),invD=1./rd;
 int stack[40];stack[0]=0;int top=1,id=-1;float best=1.e5;vec2 bary=vec2(0.);
 while(top>0){int ix=stack[--top];vec4 a=node(2*ix),b=node(2*ix+1);if(!box(ro,invD,a.xyz,b.xyz,best))continue;
 int child=int(a.w);if(child>=0){stack[top++]=child;stack[top++]=int(b.w);continue;}
 int start=-child-1;for(int j=0;j<int(b.w);j++){int f=5*(start+j);vec3 e1=face(f+1).xyz,e2=face(f+2).xyz,h=cross(rd,e2);
 float det=dot(e1,h);if(abs(det)<1.e-8)continue;vec3 rel=ro-face(f).xyz;float u=dot(rel,h)/det;if(u<0.||u>1.)continue;
 vec3 q=cross(rel,e1);float v=dot(rd,q)/det;if(v<0.||u+v>1.)continue;float tt=dot(e2,q)/det;if(tt>.0001&&tt<best){id=f;best=tt;bary=vec2(u,v);}}
 }
 vec3 rgb=vec3(.039,.049,.060);
 if(id>=0){vec4 m=face(id+3);vec3 surface=m.rgb;int material=int(m.w+.5);vec3 ep=ro+rd*best;
 if(material==1 && normalize(cross(face(id+1).xyz,face(id+2).xyz)).z>.98){vec4 u=face(id+4);vec2 coord=vec2(face(id).w,face(id+1).w)+u.xy*bary.x+u.zw*bary.y;vec2 v=((coord-.5)*vec2(18.4,9.8)-vec2(-.15,-.28))/vec2(14.,3.5)+.5;if(all(greaterThanEqual(v,vec2(0)))&&all(lessThanEqual(v,vec2(1))))surface=mix(surface,vec3(1),texture(signatureInk,vec2(v.x,1.-v.y)).a*.16);}
 if(material==9){vec4 u=face(id+4);vec2 coord=vec2(face(id).w,face(id+1).w)+u.xy*bary.x+u.zw*bary.y;surface=texture(art,coord).rgb;}
 vec3 norm=normalize(cross(face(id+1).xyz,face(id+2).xyz));if(dot(norm,rd)>0.)norm=-norm;
 vec3 delta=vec3(-4.8,4.18,4.7)-ep;float l=max(dot(norm,normalize(delta)),0.);
 rgb=surface*sqrt(vec3(.50,.53,.56)+vec3(1.24,1.00,.76)*l*45./(12.+dot(delta,delta)));
 if(material==5)rgb=vec3(1.,.945,.814);
 }
 frag=vec4(rgb,1.);}
`));
 sg.linkProgram(shellProgram);if(!sg.getProgramParameter(shellProgram,sg.LINK_STATUS))throw Error(sg.getProgramInfoLog(shellProgram));sg.useProgram(shellProgram);
 function bind(slot,name){sg.activeTexture(sg.TEXTURE0+slot);sg.bindTexture(sg.TEXTURE_2D,sg.createTexture());sg.uniform1i(sg.getUniformLocation(shellProgram,name),slot);
 sg.texParameteri(sg.TEXTURE_2D,sg.TEXTURE_MIN_FILTER,slot===2?sg.LINEAR:sg.NEAREST);sg.texParameteri(sg.TEXTURE_2D,sg.TEXTURE_MAG_FILTER,slot===2?sg.LINEAR:sg.NEAREST);}
 for(const [slot,name,values] of [[0,'nodes',nodes.flat()],[1,'tri',leaf.flatMap(i=>tris[i].pixels)]]){
  bind(slot,name);const h=Math.ceil(values.length/4096),buf=new Float32Array(h*4096);buf.set(values);
  sg.texImage2D(sg.TEXTURE_2D,0,sg.RGBA32F,1024,h,0,sg.RGBA,sg.FLOAT,buf);
 }
 bind(3,'signatureInk');sg.texImage2D(sg.TEXTURE_2D,0,sg.RGBA,sg.RGBA,sg.UNSIGNED_BYTE,window.signatureTextureImage);sg.generateMipmap(sg.TEXTURE_2D);sg.texParameteri(sg.TEXTURE_2D,sg.TEXTURE_MIN_FILTER,sg.LINEAR_MIPMAP_LINEAR);sg.texParameteri(sg.TEXTURE_2D,sg.TEXTURE_MAG_FILTER,sg.LINEAR);
 bind(2,'art');sg.texImage2D(sg.TEXTURE_2D,0,sg.RGB,sg.RGB,sg.UNSIGNED_BYTE,window.shellAtlas);
}
function drawShell(c,eye,F,R,U,radius,project,alpha){
 if(!shellProgram)initShell();const loc=n=>sg.getUniformLocation(shellProgram,n);
 const [x,y]=project(c),dist=dot(sub(c,eye),F),half=1.15*1614.04*radius/(dist-radius);const rect=[x-half,y-half,2*half,2*half];
 for(const [name,v] of [['center',c],['eye',eye],['fw',F],['rt',R],['up',U]])sg.uniform3fv(loc(name),v);
 sg.uniform4fv(loc('rect'),rect);sg.uniform1f(loc('radius'),radius);sg.clearColor(0,0,0,0);sg.clear(sg.COLOR_BUFFER_BIT);sg.drawArrays(sg.TRIANGLES,0,3);
 g.save();g.globalAlpha=alpha;g.drawImage(shellCanvas,...rect);g.restore();
}

const orbitYaw=t=>(-4+2.15*716/60+.64*t+1.51*1.8*(1-Math.exp(-t/1.8)))*rad;
window.drawProperties=function(n){
 const f=4339+n,t=n/60,k=n+716;
 const v=Math.min(1,Math.max(0,k/180)),settle=v**3*(10-15*v+6*v*v);
 const focus=mix([-.2,1.45,.52],target,settle);
 const az=n<0?(-4+2.15*k/60)*rad:orbitYaw(t);
 const alt=lerp(49*rad,36*rad,settle),dist=lerp(24.5,15.45,settle);
 const eye=add(focus,mul([Math.cos(alt)*Math.sin(az),-Math.cos(alt)*Math.cos(az),Math.sin(alt)],dist));
 const F=unit(sub(focus,eye)),R=unit(cross(F,Z)),U=cross(R,F),fl=540/Math.tan(18.5*rad);
 const project=p=>{const d=sub(p,eye),k=fl/dot(d,F);return [960+k*dot(d,R),540-k*dot(d,U)]};
 const poly=(ps,col,width=2,alpha=1,close=false)=>{if(alpha<=.001)return;g.save();g.strokeStyle=col;g.globalAlpha=alpha;g.lineWidth=width;g.lineJoin='round';g.lineCap='round';g.beginPath();ps.forEach((p,i)=>{const q=project(p);i?g.lineTo(...q):g.moveTo(...q)});if(close)g.closePath();g.stroke();g.restore()};
 function plate(e,target,w,h,cut=null){window.exitCut=cut;window.introCam={eye:e,target};return portalEmbedding.renderFrame(0,w,h)}

 const intro=smooth(4360,4499,f), comparison=smooth(4515,4592,f)*(1-smooth(6090,6154,f));
 const scale=1+.12*intro;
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
   const initial=add(h,[0,0,.19*intro]);
   const spread=(i?1:-1)*.72*smooth(6480,6570,f)*(1-smooth(6930,7010,f));const pair=add(add(mid,rot(sub(initial,mid),spin)),mul([.94,.342,0],.55*slide+spread));
   return add(add(pair,mul([Math.cos(az-.02),Math.sin(az-.02),0],follow)),add(mul([.94,.342,0],i?-.40*ind2:-.48*independent),[0,i?.90*ind2:-.5*independent,i?.42*ind2:.23*independent]));
 });
 const bases=c.map((p,i)=>{
   const a0=(i?-27:30)*rad, facing=.51+(i?-.22:.20);
   let a=lerp(a0,Math.atan2(eye[1]-p[1],eye[0]-p[0])+pi-.026,side);
   a=lerp(a,facing+((i?-.28:(.35+.96*Math.sin(pi*smooth(5625,5945,f))))*disk),front);
   a+=spin+(i?-1.10*ind2:.83*independent);
   return a;
 });
 const wave=smooth(177,233,k),morph=smooth(438,546,k),grid=smooth(510,591,k),face=smooth(.52,1,morph);
 window.castState=[...c.map((p,i)=>[...p,bases[i]]),[face,wave*(1-morph),1.27*scale,disk]];
 g.drawImage(plate(eye,focus,1920,1080),0,0);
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
 if(k<82){
   const radius=182+1250*smooth(6,80,k);
   g.save();g.fillStyle='black';g.beginPath();g.rect(0,0,1920,1080);g.arc(640,540,radius,0,tau);g.fill('evenodd');
   g.globalAlpha=1-smooth(0,25,k);g.fillRect(0,0,1920,1080);
   g.globalAlpha=1-smooth(4,57,k);g.strokeStyle='#e1e8e5';g.lineWidth=2;g.beginPath();g.arc(640,540,radius,0,tau);g.stroke();
   g.globalAlpha=1-smooth(0,30,k);g.globalCompositeOperation='screen';g.drawImage(card,960,0,960,1080,960,0,960,1080);g.restore();return out;
 }
 if(wave>0 && morph<1){
   const time=(k-177)/60;
   for(const side of [0,1]){
     const sample=(u,v)=>{
       const x=(u-1+side)*4.35-.38,y=.8+2.33*v,z=1.96+.47*Math.sin(1.08*x-.61*time+.51*v)+.33*Math.cos(1.85*v+.48*x+.5*time);
       const a=pi*v+.30*(u-.5)*(1-morph);return mix([x,y,z],point(side,1.27*Math.cos(a),0,1.27*Math.sin(a)),morph);
     };
     for(const u of seq(13,0,1))poly(seq(53,-1,1).map(v=>sample(u,v)),'#fff4cd',1.9,wave*(1-.25*morph));
     for(const v of seq(15,-1,1))poly(seq(41,0,1).map(u=>sample(u,v)),'#d6fffa',1.65,wave*(1-.25*morph));
   }
 }
 if(k>=212 && k<470){const [x,y]=project([4.7,1.2,2.65]);g.save();g.globalAlpha=smooth(212,250,k)*(1-smooth(428,468,k));g.fillStyle='#ffda8d';g.font='bold 80px Georgia';g.fillText('?',x,y);g.restore();}
 if(!face && !grid)return out;

 // Cast the lower lattice onto the mat along the studio fill direction.
 // Both the footprint and the source use the same world-space boost and camera.
 if(grid>.001 && disk<.999){
   const size=1.55*scale,soft=grid*(1-disk);
   const roof=p=>[p[0]+.31*(p[2]-.028),p[1]-.27*(p[2]-.028),.028];
   for(let i=0;i<2;i++){
     const footprint=(x,y)=>roof(boostGrid(point(i,x*size,y*size,-size),i));
     for(const a of [-1,-.5,0,.5,1]){
       for(const ends of [[footprint(a,-1),footprint(a,1)],[footprint(-1,a),footprint(1,a)]]){
         poly(ends,'#123a36',4.3,.07*soft);poly(ends,'#123a36',2.1,.13*soft);
       }
     }
   }
 }
 for(const i of [1,0].sort((a,b)=>dot(sub(c[b],c[a]),F))){
   const cube=grid*(1-disk)*(1-.37*symmetry)*(1+1.42*trackBoost);
   const warp=side*(i===1?1:0)*smooth(4540,4640,f);
   // Retain the near and far grid layers around the aperture.
   const layers=[[],[]],gsize=1.55*scale;
   // Determine the number of lattice spacings to travel at the start of the move.
   const slideAngle=orbitYaw((6760-4339)/60)-.02-((i?-27:30)*rad+.42);
   const planes=[knots(Math.cos(slideAngle)),knots(Math.sin(slideAngle)),knots(0)];
   const eyeSide=Math.sign(dot(sub(eye,c[i]),normals[i]));
   const axisX=dot(axes[i],axis),axisY=dot(normals[i],axis);
   // Signed distance in the door frame, with the longitudinal boost applied analytically.
   const signed=([x,y])=>eyeSide*(y-.52*trackBoost*axisY*(x*axisX+y*axisY));
   for(let ax=0;ax<3;ax++)for(const a of planes[ax===0?1:0])for(const b of planes[ax===2?1:2]){
    for(const sign of [-1,1]){
     let coords=seq(warp>.001?13:2,sign<0?-1:0,sign<0?0:1).map(v=>ax===0?[v,a,b]:ax===1?[a,v,b]:[a,b,v]);
     let midY=(coords[0][1]+coords.at(-1)[1])*.5;
     let pts=coords.map(([x,y,z])=>{let bend=Math.exp(-2*z*z)*Math.exp(-.68*(y*y+x*x));return point(i,gsize*x*(1-.43*warp*bend),gsize*y*(1-.53*warp*bend),gsize*z*(1+.19*warp*Math.exp(-2*(x*x+y*y))));}).map(p=>boostGrid(p,i));
     if(trackBoost>0){
       const last=coords.length-1,d0=signed(coords[0]),d1=signed(coords[last]);
       if(d0*d1<0){
         const h=mix(pts[0],pts[last],d0/(d0-d1));
         layers[Number(d0>0)].push([pts[0],h]);
         layers[Number(d1>0)].push([h,pts[last]]);
       }else layers[Number(d0+d1>0)].push(pts);
     }else layers[Number(midY*eyeSide>0)].push(pts);
    }
   }
   // The aperture needs a discrete draw order. When a moving door turns edge-on,
   // shade the lattice by distance along the view, independently of that order.
   const towardsEye=unit(sub(eye,c[i]));
   const grazing=independent*(1-smooth(.14,.38,Math.abs(dot(towardsEye,normals[i]))));
   const layer=(k)=>{if(cube>.005)for(const ps of layers[k]){
     if(grazing===0){
       poly(ps,k?'#f6fffc':'#d0e7dd',k?2.15:1.6,Math.min(1,cube)*(k?.94:.69)*(1-.18*inside));
       continue;
     }
     const midpoint=mix(ps[0],ps[ps.length-1],.5);
     const depth=dot(sub(midpoint,c[i]),towardsEye)/gsize;
     const w=lerp(k,smooth(-1.1,1.1,depth),grazing);
     const tint='rgb('+[lerp(208,246,w),lerp(231,255,w),lerp(221,252,w)].map(Math.round).join(',')+')';
     poly(ps,tint,lerp(1.6,2.15,w),Math.min(1,cube)*lerp(.69,.94,w)*(1-.18*inside));
   }};
   layer(0);
   const sphere=i===1?disk:0,faceWeight=face*(1-sphere);
   if(faceWeight>.002){
     g.save();g.beginPath();circles[i].forEach((p,j)=>j?g.lineTo(...project(p)):g.moveTo(...project(p)));g.closePath();g.clip();g.globalAlpha=faceWeight;
     const va=pi+bases[1-i]-bases[i],warpView=p=>add(c[1-i],rot(sub(p,c[i]),va));
     const exit=1-i,ve=warpView(eye),vt=warpView(focus);
     const remoteNormal=mul(normals[exit],-Math.sign(dot(sub(ve,c[exit]),normals[exit])));
     const remote=plate(ve,vt,inside>.001?1280:640,inside>.001?720:360,[...remoteNormal,-dot(remoteNormal,c[exit])]);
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
      drawShell(c[i],eye,F,R,U,1.27*scale,project,disk);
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
window.drawNext = function(k){
 const start=2901, cubeAt=330, paperAt=582, length=834;
 const depart=smooth(35,315,k);
 const paper=smooth(paperAt+22,paperAt+103,k);
 const crane=smooth(paperAt+5,length-8,k);
 const az=orbitYaw((start+k)/60),alt=lerp(36,45,crane)*rad,dist=lerp(15.45,17.8,crane);
 const focus=mix(target,[0,0,-.08],crane);
 const eye=add(focus,mul([Math.cos(alt)*Math.sin(az),-Math.cos(alt)*Math.cos(az),Math.sin(alt)],dist));
 const forward=unit(sub(focus,eye)),right=unit(cross(forward,Z)),up=cross(right,forward),fl=540/Math.tan(18.5*rad);
 const project=p=>{const d=sub(p,eye),s=fl/dot(d,forward);return [960+s*dot(d,right),540-s*dot(d,up)];};
 function plate(visible,opacity){
   window.showPaper=visible;window.introCam={eye,target:focus};window.exitCut=null;
   window.castState=[[0,0,0,0],[0,0,0,0],[0,0,1,0]];
   g.save();g.globalAlpha=opacity;g.drawImage(portalEmbedding.renderFrame(0,1920,1080),0,0);g.restore();
 }
 window.showPaper=false;
 if(depart<1)window.drawProperties(start+k);
 if(depart>0 && paper<1)plate(false,depart);
 if(paper>0)plate(true,paper);
 const alpha=smooth(cubeAt,cubeAt+36,k)*(1-smooth(paperAt,paperAt+58,k));
 if(alpha<=0)return out;
 const extrude=smooth(cubeAt+68,cubeAt+174,k);
 const turning=smooth(cubeAt+26,paperAt+45,k),yaw=(15+12*turning)*rad;
 const center=[-.16,.96,2.36],size=1.27;
 const vertices=Array.from({length:16},(_,index)=>{
   const x=(index&1)?1:-1,y=(index&2)?1:-1,z=(index&4)?1:-1,w=((index&8)?1:-1)*extrude;
   // Perspective projection from the fourth axis. When w=0 the two cubes coincide.
   const angle=.22*extrude,xx=x*Math.cos(angle)+w*Math.sin(angle),ww=w*Math.cos(angle)-x*Math.sin(angle);
   return add(center,rot(mul([xx,y,z],size*3.35/(3.35-ww)),yaw));
 });
 const edges=[];
 for(let i=0;i<16;i++)for(let dim=0;dim<4;dim++){
   const bit=1<<dim;if(i&bit)continue;
   const outer=!!(i&8),bridge=dim===3;
   const opacity=outer?1:bridge?smooth(.02,.50,extrude):smooth(.09,.64,extrude);
   if(opacity<=0)continue;
   const j=i|bit,depth=dot(sub(mix(vertices[i],vertices[j],.5),center),unit(sub(eye,center)));
   edges.push({i,j,depth,opacity,bridge,outer});
 }
 edges.sort((a,b)=>a.depth-b.depth);
 function line(a,b,col,width,opacity){
   g.globalAlpha=opacity;g.strokeStyle=col;g.lineWidth=width;g.beginPath();g.moveTo(...project(a));g.lineTo(...project(b));g.stroke();
 }
 g.save();g.lineCap='round';g.lineJoin='round';
 const ground=p=>[p[0]+.28*(p[2]-.035),p[1]-.27*(p[2]-.035),.035];
 for(const e of edges)line(ground(vertices[e.i]),ground(vertices[e.j]),'#143e38',3.2,.16*alpha*e.opacity);
 for(const e of edges){
   const a=vertices[e.i],b=vertices[e.j],near=smooth(-2,2,e.depth);
   const brightness=alpha*e.opacity*lerp(.70,1,near);
   line(a,b,'#153e39',lerp(6.2,8.2,near),brightness*.80);
   line(a,b,e.bridge?'#ffb65c':e.outer?'#f5fffd':'#ffe69c',lerp(3.7,5.5,near),brightness);
 }
 for(let i=0;i<16;i++){
   const opacity=(i&8)?1:smooth(.09,.64,extrude);
   if(!opacity)continue;const [x,y]=project(vertices[i]);
   g.globalAlpha=alpha*opacity*.94;g.fillStyle=(i&8)?'#f5fffd':'#ffe6a3';
   g.beginPath();g.arc(x,y,3.35,0,tau);g.fill();
 }
 const question=alpha*smooth(cubeAt+137,cubeAt+194,k);
 if(question>0){
   const marker=add(center,add(mul(right,3.72),mul(Z,.37)));
   const [x,y]=project(marker);g.globalAlpha=question;g.font='bold 103px Georgia';
   g.textAlign='center';g.textBaseline='middle';g.lineWidth=4;g.strokeStyle='#31554b';g.strokeText('?',x,y);
   g.fillStyle='#ffda8d';g.fillText('?',x,y);
 }
 g.restore();return out;
};

})();




