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
 in vec2 uv;out vec4 frag;uniform sampler2D nodes,tri,art;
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
 if(material==9){vec4 u=face(id+4);vec2 coord=vec2(face(id).w,face(id+1).w)+u.xy*bary.x+u.zw*bary.y;surface=texture(art,coord).rgb;}
 vec3 norm=normalize(cross(face(id+1).xyz,face(id+2).xyz));if(dot(norm,rd)>0.)norm=-norm;
 vec3 delta=vec3(-4.8,4.18,4.7)-ep;float l=max(dot(norm,normalize(delta)),0.);
 rgb=surface*sqrt(vec3(.30,.29,.29)+vec3(1.10,.83,.56)*l*45./(12.+dot(delta,delta)));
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
 bind(2,'art');sg.texImage2D(sg.TEXTURE_2D,0,sg.RGB,sg.RGB,sg.UNSIGNED_BYTE,window.shellAtlas);
}
function drawShell(c,eye,F,R,U,radius,project,alpha){
 if(!shellProgram)initShell();const loc=n=>sg.getUniformLocation(shellProgram,n);
 const [x,y]=project(c),dist=dot(sub(c,eye),F),half=1.15*1614.04*radius/(dist-radius);const rect=[x-half,y-half,2*half,2*half];
 for(const [name,v] of [['center',c],['eye',eye],['fw',F],['rt',R],['up',U]])sg.uniform3fv(loc(name),v);
 sg.uniform4fv(loc('rect'),rect);sg.uniform1f(loc('radius'),radius);sg.clearColor(0,0,0,0);sg.clear(sg.COLOR_BUFFER_BIT);sg.drawArrays(sg.TRIANGLES,0,3);
 g.save();g.globalAlpha=alpha;g.drawImage(shellCanvas,...rect);g.restore();
}
