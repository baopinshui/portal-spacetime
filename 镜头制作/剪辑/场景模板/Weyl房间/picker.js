// Igrium, The Portal Collection • CC BY 4.0. Converted for this camera.
// The three fingers articulate at the roots of prong_1a, 2a and 3a.
// Model coordinates are metres, with screen right / up / forward axes.
let drawPicker;
const prongs=[[0,.05376,.217],[-.04778,-.04369,.217],[.04778,-.04369,.217]];
const terminals=[[0,.09314,.33937],[-.08189,-.06338,.33937],[.08189,-.06338,.33937]];
function fingerFrame(i,theta){
 const t=i*TAU/3,u=[-Math.sin(t),Math.cos(t),0],z=[0,0,1];
 const rotate=v=>add(add(v,u,(Math.cos(theta)-1)*dot(v,u)+Math.sin(theta)*v[2]),
                          z,(Math.cos(theta)-1)*v[2]-Math.sin(theta)*dot(v,u));
 return [[1,0,0],[0,1,0],z].map(rotate);
}
const project3=(axes,v)=>axes[0].map((_,i)=>axes[0][i]*v[0]+axes[1][i]*v[1]+axes[2][i]*v[2]);
async function installPicker(){
 const raw=Uint8Array.from(atob('/*PROP_DATA*/'),x=>x.charCodeAt(0));
 const [nv,count]=new Uint32Array(raw.buffer,0,2);
 const vao=gl.createVertexArray();gl.bindVertexArray(vao);
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Int16Array(raw.buffer,8,nv*14),gl.STATIC_DRAW);
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(raw.buffer,8+nv*28,count),gl.STATIC_DRAW);
 for(let i=0;i<5;i++){
   gl.enableVertexAttribArray(i);
   gl.vertexAttribPointer(i,[3,3,4,2,2][i],gl.SHORT,false,28,[0,6,12,20,24][i]);
 }
 gl.bindVertexArray(null);gl.bindBuffer(gl.ARRAY_BUFFER,null);
 const p=build(`#version 300 es
 precision highp float;
 in vec3 xyz,N,T,local;
 in float signT,glass;
 in vec2 uv;
 uniform sampler2D colorMap,detailMap;
 uniform float power;
 out vec4 frag;
 void main(){
   vec3 v=normalize(-xyz),n=normalize(N);
   vec3 m=texture(colorMap,uv).rgb;
   vec4 detail=texture(detailMap,uv);
   vec3 t=normalize(T-n*dot(T,n)),b=cross(n,t)*signT;
   vec2 g=detail.xy*2.-1.;
   if(glass<.5)n=normalize(mat3(t,b,n)*vec3(g,sqrt(max(0.,1.-dot(g,g)))));
   if(dot(v,n)<0.)n=-n;
   vec3 key=normalize(vec3(-.5,.91,-.33)),fill=normalize(vec3(.55,.58,.8)),refl=reflect(-v,n);
   float metal=detail.z,rough=detail.w;
   float f=pow(1.-max(dot(n,v),0.),4.);
   float light=max(dot(n,key),0.),s=max(dot(n,fill),0.);
   vec3 warm=vec3(1.,.4,.055);
   float strip=smoothstep(.21,1.,dot(refl,normalize(vec3(-.76,.68,-.21))));
   float gloss=pow(max(dot(n,normalize(v+key)),0.),mix(180.,16.,rough));
   vec3 surface=vec3(m.r)*mix(.59,1.,m.g)*mix(.46,.95,smoothstep(.29,.52,m.r));
   vec3 rgb=surface*(vec3(.46,.55,.67)+vec3(.86,.84,.8)*light+vec3(.44,.52,.61)*s);
   rgb+=vec3(.85,.92,1.)*(.10+.37*metal)*(.47*gloss+f*.58+pow(strip,8.)*.46)*m.g;
   rgb+=vec3(.63,.77,1.)*f*.1;
   float cap=length(local-vec3(0.,.055,.022));
   if(glass>.5){
     float along=local.z-.113;
     float axial=exp(-790.*along*along);
     float front=abs(dot(v,n));
     float core=pow(front,1.8)*axial;
     rgb=vec3(.075,.115,.165)+vec3(.28,.33,.38)*front+vec3(.23,.29,.33)*s;
     rgb+=warm*power*(1.72*core+.28*axial)+.36*pow(strip,10.)+f*.26;
   }else{
     rgb+=warm*power*(m.b*2.6+exp(-cap*cap*3100.)*.48);
     rgb+=warm*power*.11*exp(-1100.*pow(abs(local.z-.122),2.));
   }
   frag=vec4(rgb,1.);
 }`,`#version 300 es
 layout(location=0) in vec3 pos;
 layout(location=1) in vec3 normal;
 layout(location=2) in vec4 tangent;
 layout(location=3) in vec2 tex;
 layout(location=4) in vec2 part;
 uniform mat3 axes,hinge[3];
 uniform vec3 origin,root[3];
 uniform vec2 lens;
 out vec3 xyz,N,T,local;
 out float signT,glass;
 out vec2 uv;
 void main(){
   local=pos/16384.;mat3 frame=axes;
   if(part.x>0.){
     int j=int(part.x)-1;
     local=root[j]+hinge[j]*(local-root[j]);frame=axes*hinge[j];
   }
   xyz=origin+axes*local;N=frame*normal;T=frame*tangent.xyz;
   signT=tangent.w/16384.;glass=part.y;uv=tex/16384.;uv.y=1.-uv.y;
   gl_Position=vec4(xyz.xy*lens,xyz.z-.04,xyz.z);
 }`);
 const get=name=>gl.getUniformLocation(p,name);
 const axes=get('axes'),origin=get('origin'),lens=get('lens'),hinge=get('hinge[0]'),power=get('power');
 const images=await Promise.all(['/*PROP_COLOR*/','/*PROP_DETAIL*/'].map(async b64=>{
   const img=new Image();img.src='data:image/webp;base64,'+b64;await img.decode();return img;
 }));
 gl.useProgram(p);gl.uniform3fv(get('root[0]'),prongs.flat());
 for(let i=0;i<2;i++){
   gl.activeTexture(gl.TEXTURE9+i);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,images[i]);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
   gl.generateMipmap(gl.TEXTURE_2D);
   gl.uniform1i(get(i?'detailMap':'colorMap'),9+i);
 }
 const arcs=installArcs();
 gl.useProgram(program);gl.activeTexture(gl.TEXTURE0);
 return function(w,h,o){
   const t=o.tool,up=ease(t.lift),down=1-up,bob=Math.sin(Math.PI*up),kick=Math.sin(Math.PI*t.kick)*t.kick;
   const {swing=0,dip=0}=t;
   const z=unit([-.274+.4*down+.24*swing,.202-.99*down+.126*bob+.23*kick+.16*dip,1]);
   const x=unit(cross([0,1,0],z)),y=cross(z,x),roll=-.016-.77*down-.30*swing;
   const co=Math.cos(roll),si=Math.sin(roll),basis=[linear(x,y,co,si),linear(y,x,co,-si),z];
   const off=[.182+.14*down+.029*swing,-.164-.39*down+.009*bob+.025*dip,.257-.037*kick-.015*dip];
   const joints=prongs.map((_,i)=>fingerFrame(i,-.105+.19*t.load+.19*kick));
   const lensX=2.12*Math.min(9/16,h/w);
   gl.useProgram(p);gl.bindVertexArray(vao);
   gl.uniformMatrix3fv(axes,false,basis.flat());gl.uniformMatrix3fv(hinge,false,joints.flat(2));
   gl.uniform3fv(origin,off);gl.uniform2f(lens,lensX,lensX*w/h);gl.uniform1f(power,.79+.38*t.load);
   gl.drawElements(gl.TRIANGLES,count,gl.UNSIGNED_SHORT,0);
   const toView=v=>add(off,project3(basis,v));
   const tips=terminals.map((v,i)=>toView(add(prongs[i],project3(joints[i],add(v,prongs[i],-1)))));
   arcs(w,h,o,lensX,tips,toView([0,.056,.022]));
   gl.bindVertexArray(null);gl.useProgram(program);
 };
}