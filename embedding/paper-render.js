(function(root){
'use strict';
const C=root.PortalStudioCore,F=root.PortalPaperFilm;
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
// Half of the previous radius at its 50% coverage contour (.016 × .89).
const inkRadius=.00712;
const vertex=`#version 300 es
precision highp float;
precision highp int;
layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec2 chart;
layout(location=3) in vec4 finish;
uniform int kind;
uniform bool shadowPass;
uniform mat4 lightMatrix;
uniform float deskZ;
uniform vec3 eye,right,up,forward;
uniform vec4 lens,stock;
uniform float fold;
out vec3 world,N;
out vec2 uv;
out float leaf;
flat out vec4 surface;
void main(){
  uv=chart;world=position;N=normal;leaf=0.;surface=finish;
  if(kind==0)world.z+=deskZ;
  if(kind==1){
    float s=position.y,h=stock.y,bend=3.14159265*h;
    float lengthOnArc=clamp(s,0.,bend),theta=fold*lengthOnArc/h;
    float halfAngle=.5*theta;
    float sinc=halfAngle<.0001?1.-halfAngle*halfAngle/6.:sin(halfAngle)/halfAngle;
    vec2 ys=vec2(stock.w,-h)+lengthOnArc*sinc*vec2(cos(halfAngle),sin(halfAngle));
    ys+=(s-lengthOnArc)*vec2(cos(theta),sin(theta));
    world=vec3(position.x,ys);N=vec3(0.,-sin(theta),cos(theta));
    leaf=normal.z;
  }
  if(kind==3)world+=.0012*N;
  if(shadowPass){gl_Position=lightMatrix*vec4(world,1.);return;}
  vec3 d=world-eye;
  float z=dot(d,forward);
  gl_Position=vec4(dot(d,right)*lens.x,dot(d,up)*lens.y,lens.z*z+lens.w,z);
}`;
const fragment=`#version 300 es
precision highp float;
precision highp int;
uniform int kind;
uniform vec3 eye;
uniform vec4 stock;
uniform vec4 build; // cut, meridian, sweep, guide opacity
uniform float ink,fold;
uniform sampler2D fibres;
uniform sampler2D stationery,contacts;
uniform vec3 barA,barB,aim,shelfLight;
uniform float roomScale,deskZ;
uniform highp sampler2DShadow depthMap;
uniform mat4 shadowMatrices[3];
uniform bool shadowPass;
flat in vec4 surface;
in vec3 world,N;
in vec2 uv;
in float leaf;
out vec4 color;
float stadium(vec2 p,float R){return length(vec2(max(abs(p.x)-R,0.),p.y));}
float noisePaper(vec2 p){return texture(fibres,p).r-.5;}
float shadow(vec3 n,int i){
  vec4 clip=shadowMatrices[i]*vec4(world+n*(.009*roomScale),1.);
  if(clip.w<=0.)return 1.;
  vec3 p=clip.xyz/clip.w*.5+.5;
  if(any(greaterThan(abs(p.xy-.5),vec2(.498))) || p.z>=1.)return 1.;
  vec2 texel=1./vec2(textureSize(depthMap,0));
  vec2 uv=vec2((p.x+float(i))/3.,p.y);
  float result=0.;
  for(int j=0;j<4;j++){
    vec2 offset=vec2((j&1)*2-1,(j>>1)*2-1)*texel*1.15;
    result+=texture(depthMap,vec3(uv+offset,p.z-.00013));
  }
  return result*.25;
}
// Resolve the continuous bar, interpolating occlusion between the three
// shadow views. More lighting samples keep its specular reflection continuous.
void areaLight(vec3 n,vec3 v,float gloss,out float irradiance,out float highlight){
  irradiance=0.;highlight=0.;
  vec3 vis=vec3(shadow(n,0),shadow(n,1),shadow(n,2));
  for(int i=0;i<12;i++){
    float t=(float(i)+.5)/12.;
    vec3 delta=(mix(barA,barB,t)-world)/roomScale;
    float d2=dot(delta,delta);
    vec3 l=delta*inversesqrt(max(d2,.000001));
    float cosine=max(dot(n,l),0.);
    float alignment=dot(-l,aim);
    float beam=max(alignment,0.)*smoothstep(-.22,.55,l.z*.76+alignment*.24);
    float visibility=mix(vis.x,vis.y,smoothstep(.1127,.50,t))+(vis.z-vis.y)*smoothstep(.5,.8873,t);
    float incoming=beam*14.8/(2.+d2)*visibility;
    irradiance+=incoming*cosine;
    highlight+=incoming*smoothstep(0.,.055,cosine)*pow(max(dot(n,normalize(l+v)),0.),gloss);
  }
}
void main(){
  if(shadowPass){
    if(kind==1 && build.x>0. && build.x<1. && abs(leaf)>.99 && stadium(world.xy,stock.x*build.x)<build.x)discard;
    if(kind==2 && ((build.z<1. && uv.x>max(.0038,build.z)) || (build.y<1. && uv.y>build.y)))discard;
    return;
  }
  if(kind==0){
    int material=int(surface.w+.5);
    if(material==5){color=vec4(1.,.945,.814,1.);return;}
    vec3 n=normalize(N),v=normalize(eye-world);
    vec3 p=world/roomScale;
    vec3 albedo=surface.rgb;
    float gloss=18.,spec=.035;
    if(material==1){
      float grit=noisePaper(p.xy*.058)*.24+noisePaper(p.xy*.21)*.15;
      albedo*=1.+grit;gloss=7.;spec=.055;
    }else if(material==2){
      albedo*=1.+.22*noisePaper((p.xy+p.z*.43)*1.8);
    }else if(material==3){
      float freq=490.;
      albedo*=.96+.064*sin(freq*p.z)*(1.-smoothstep(.65,3.,freq*fwidth(p.z)))+.025*sin(65.*p.z);
    }else if(material==4){gloss=68.;spec=.34;}
    else if(material==6){
      if(dot(n,v)<0.)n=-n;
      float midrib=1.-smoothstep(.013,.045+fwidth(uv.y),abs(uv.y));
      float veins=abs(fract(uv.x*9.-abs(uv.y)*1.8)-.5);
      albedo*=.90+.18*uv.x+.08*(1.-smoothstep(.018,.085+fwidth(uv.x)*9.,veins));
      albedo+=vec3(.085,.089,.028)*midrib;
      gloss=27.;spec=.13;
    }else if(material==7 || material==8){gloss=material==8?196.:76.;spec=material==8?.25:.14;}
    else if(material==9)albedo=texture(stationery,uv).rgb*(1.+.10*noisePaper(p.xy*1.42));
    else if(material==11)albedo*=1.+.028*sin(p.x*47.+2.6*sin(p.y*.33))+.12*noisePaper(p.xy*vec2(.72,.08));
    float key,shine;areaLight(n,v,gloss,key,shine);
    vec3 mid=.5*(barA+barB);
    float bounced=exp(-dot(p.xy-mid.xy/roomScale,p.xy-mid.xy/roomScale)*.015);
    float ambient=.11+.085*max(n.z,0.)+.15*bounced;
    float contact=material==1 && n.z>.94?texture(contacts,uv).r:1.;
    vec3 linear=pow(albedo,vec3(2.2))*(vec3(.81,.88,1.)*ambient*contact+vec3(1.,.70,.42)*key*mix(.70,1.,contact));
    vec3 toShelf=(shelfLight-world)/roomScale;
    float shelfDist=dot(toShelf,toShelf);
    vec3 shelfDir=toShelf*inversesqrt(max(.0001,shelfDist));
    float accent=19.*max(dot(n,shelfDir),0.)*smoothstep(.1,.85,shelfDir.z)/(1.+shelfDist);
    linear+=pow(albedo,vec3(2.2))*vec3(1.,.54,.24)*accent;
    linear+=vec3(1.,.76,.50)*shine*spec;
    if(material==4 || material==7 || material==8){
      vec3 reflection=reflect(-v,n);
      float strip=pow(max(dot(reflection,normalize(vec3(-.69,-.23,.70))),0.),12.);
      float fresnel=pow(1.-abs(dot(n,v)),3.);
      linear+=vec3(.86,.77,.62)*((material==4?.22:.055)*strip+(.01+.07*fresnel)*bounced);
      if(material==4){
        vec3 r=reflection;
        float ceiling=smoothstep(.05,.68,r.z);
        float warmBand=exp(-8.*abs(r.z+.23))*(.55+.45*r.y);
        linear+=vec3(.18,.17,.165)*ceiling+vec3(.30,.20,.115)*warmBand*bounced;
      }
    }
    color=vec4(pow(vec3(1.)-exp(-linear*1.08),vec3(1./2.2)),1.);return;
  }
  if(kind==3){
    const float baseRadius=${inkRadius};
    // In this surface chart both coordinates are lengths. Beyond either end
    // the distance field draws the semicircle with the radius at that end.
    float station=clamp(uv.x,0.,ink);
    vec2 frequency=vec2(61.,137.);
    vec2 resolved=1.-smoothstep(vec2(.24),vec2(.5),frequency*fwidth(uv.x));
    vec2 phase=6.2831853*frequency*station+vec2(.6*sin(37.*station),1.1+.5*sin(83.*station));
    float radius=baseRadius*(1.+dot(resolved*sin(phase),vec2(.052,.032)));
    float distanceToEdge=length(vec2(uv.x-station,uv.y))-radius;
    float aa=max(.5*fwidth(distanceToEdge),1.e-7);
    if(distanceToEdge>=aa || dot(N,eye-world)<=0.)discard;
    float coverage=1.-smoothstep(-aa,aa,distanceToEdge);
    float pigment=noisePaper(vec2(uv.x*1.7,uv.y/baseRadius*.11));
    color=vec4(vec3(.71,.130,.101)+pigment*.056,coverage*.97*smoothstep(0.,baseRadius,ink));return;
  }
  float R=stock.x,h=stock.y;
  vec3 n=normalize(N),view=normalize(eye-world);
  if(dot(n,view)<0.)n=-n;
  float cut=build.x,guide=0.,rimEdge=0.,cavity=0.;
  vec2 tex;
  if(kind==1){
    float r=stadium(world.xy,R*cut)-cut;
    if(cut>0. && cut<1. && abs(leaf)>.99 && r<0.)discard;
    float aa=max(fwidth(r),.0001);
    if(abs(leaf)>.99 && cut>0.)
      rimEdge=(1.-smoothstep(0.,max(.009,aa*1.5),abs(r)))*smoothstep(0.,.08,cut)*(1.-build.z);
    float edgeDist=min(stock.z-abs(world.x),min(uv.y+2.*stock.w,3.14159265*h+2.*stock.w-uv.y));
    rimEdge=max(rimEdge,.48*(1.-smoothstep(0.,max(.008,fwidth(edgeDist)),edgeDist)));
    tex=uv;
    // Indirect shade on the two faces looking into the folded sheet.
    float inner=smoothstep(.0,.65,-n.z*world.z/h);
    float margin=min(stock.w-abs(world.y),stock.z-abs(world.x));
    float opening=mix(1.,.6+.4*smoothstep(0.,.72,r),cut);
    cavity=fold*inner*(.23+.46*smoothstep(0.,1.65,margin))*opening;
  }else{
    float band=max(.0038,build.z);
    if((band<1. && uv.x>band) || (build.y<1. && uv.y>build.y) || build.y<=0.)discard;
    // Lines of constant perimeter and meridian distance form the surface chart.
    vec2 grid=uv*vec2(64.,7.),pixel=max(fwidth(grid),vec2(.00001));
    vec2 dist=abs(fract(grid+.5)-.5);
    vec2 lines=1.-smoothstep(vec2(.026)-pixel*.48,vec2(.032)+pixel*.55,dist);
    float pencil=max(lines.x,lines.y);
    float edge=(1.-smoothstep(0.,max(fwidth(uv.x)*1.4,.0034),band-uv.x))*smoothstep(0.,.012,1.-band);
    guide=build.w*max(.58*pencil,max(.78*edge,1.-smoothstep(.002,.009,band)));
    tex=vec2(uv.x*(4.*R+6.2831853),uv.y*3.14159265*h);
    float inner=smoothstep(0.,.65,-n.z*world.z/h);
    cavity=.26*sin(3.14159265*uv.y)+.414*inner;
    float theta=3.14159265*uv.y;
    float sheetV=uv.y<.5 ? 3.14159265*h+stock.w-world.y : world.y-stock.w;
    tex=mix(vec2(world.x,sheetV),tex,smoothstep(.0,.21,sin(theta)));
  }
  float hemi=.5+.5*n.z;
  float direct,shine;areaLight(n,view,20.,direct,shine);
  float shade=.55+.11*hemi+.28*(1.-exp(-direct*.95))-.22*cavity;
  float grain=noisePaper(tex*.85)*.132+noisePaper(tex*.17+vec2(.42,.66))*.047;
  vec3 warm=mix(vec3(.925,.902,.847),vec3(.979,.964,.918),hemi);
  vec3 paper=warm*vec3(1.,.958,.872)*shade+grain+vec3(-.022,.006,.018)*(1.-hemi);
  paper=mix(paper,vec3(.38,.32,.245),.48*rimEdge);
  paper=mix(paper,vec3(.335,.281,.232),guide*.80);
  color=vec4(paper,1.);
}`;
function compile(gl,type,source){
  const shader=gl.createShader(type);gl.shaderSource(shader,source);gl.compileShader(shader);
  if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
  return shader;
}
function paperTexture(gl){
  const size=512,c=document.createElement('canvas');c.width=c.height=size;
  const ctx=c.getContext('2d'),pixels=ctx.createImageData(size,size);
  let seed=0x36e792;
  const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
  for(let i=0;i<pixels.data.length;i+=4){
    const value=128+(random()+random()-1)*85;
    pixels.data[i]=pixels.data[i+1]=pixels.data[i+2]=value;pixels.data[i+3]=255;
  }
  ctx.putImageData(pixels,0,0);
  for(let i=0;i<14000;i++){
    const x=random()*size,y=random()*size,l=1.3+random()**2*9,ang=random()*Math.PI;
    const dx=l*Math.cos(ang),dy=l*Math.sin(ang)*.76;
    ctx.strokeStyle=i%2?'rgba(34,32,29,.30)':'rgba(249,248,240,.43)';
    ctx.lineWidth=.45+random()*.65;
    for(const ox of (x<10?[0,size]:x>size-10?[0,-size]:[0]))
      for(const oy of (y>size-10?[0,-size]:[0])){
        ctx.beginPath();ctx.moveTo(x+ox,y+oy);ctx.quadraticCurveTo(x+ox+dx*.51-.35*dy,y+oy+dy*.45,x+ox+dx,y+oy+dy);ctx.stroke();
      }
  }
  const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,c);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  const ext=gl.getExtension('EXT_texture_filter_anisotropic');
  if(ext)gl.texParameterf(gl.TEXTURE_2D,ext.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(8,gl.getParameter(ext.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
}
function meshes(g){
  const {X,Y,R,h}=g,data=[],ranges={};
  function range(name,emit){const start=data.length/8;emit();ranges[name]=[start,data.length/8-start];}
  function quads(nu,nv,point){
    for(let i=0;i<nu;i++)for(let j=0;j<nv;j++){
      const a=point(i/nu,j/nv),b=point((i+1)/nu,j/nv),c=point((i+1)/nu,(j+1)/nv),d=point(i/nu,(j+1)/nv);
      data.push(...a,...b,...d,...b,...c,...d);
    }
  }
  range('sheet',()=>{
    const bend=Math.PI*h;
    for(const [start,end,n,side] of [[-2*Y,0,1,-1],[0,bend,72,0],[bend,bend+2*Y,1,1]]){
      quads(1,n,(u,v)=>{const x=(2*u-1)*X,s=C.mix(start,end,v);return [x,s,0,0,0,side,x,s];});
    }
  });
  // Use a physical opening once the cut is complete. Its rim uses the same
  // 80 segments per semicircle as the collar, so coverage agrees per MSAA sample.
  range('cutSheet',()=>{
    const bend=Math.PI*h,columns=[[-X,0],[-R-1,0]];
    for(let i=1;i<=40;i++){const a=i*Math.PI/80;columns.push([-R-Math.cos(a),Math.sin(a)]);}
    for(const x of [-.5*R,0,.5*R,R])columns.push([x,1]);
    for(let i=1;i<=40;i++){const a=i*Math.PI/80;columns.push([R+Math.sin(a),i===40?0:Math.cos(a)]);}
    columns.push([X,0]);
    const emit=(x,y,side)=>{const s=side>0?Y+bend-y:y-Y;return [x,s,0,0,0,side,x,s];};
    for(let i=1;i<columns.length;i++){
      const [x0,v0]=columns[i-1],[x1,v1]=columns[i];
      for(const side of [-1,1])for(const half of [-1,1]){
        quads(1,1,(u,v)=>{const x=u===0?x0:x1,edge=u===0?v0:v1;
          return emit(x,half*(v===0?edge:Y),side);});
      }
      quads(1,72,(u,v)=>{const x=u===0?x0:x1,s=v*bend;return [x,s,0,0,0,0,x,s];});
    }
  });
  range('rim',()=>{
    // Put vertices exactly at all four straight/arc junctions.
    const breaks=[0,R,R+Math.PI,3*R+Math.PI,3*R+2*Math.PI,g.perimeter].map(x=>x/g.perimeter);
    for(let i=0;i<5;i++)quads(i%2===1?80:2,56,(u,v)=>{
      const turn=C.mix(breaks[i],breaks[i+1],u),theta=v*Math.PI,s=Math.sin(theta),c=Math.cos(theta);
      const {p,n}=g.rim(turn,1-h*s);return [p[0],p[1],h*c,-n[0]*s,-n[1]*s,c,turn,v];
    });
  });
  range('ink',()=>{
    const padding=inkRadius*2.5,rows=g.rows;
    function stripRow(i,extension=0){
      const row=rows[i],tangent=C.unit(C.sub(rows[Math.min(i+1,rows.length-1)].p,rows[Math.max(i-1,0)].p));
      const lateral=C.unit(cross(row.n,tangent)),center=C.add(row.p,C.mul(tangent,extension));
      return [-padding,padding].map(y=>[...C.add(center,C.mul(lateral,y)),...row.n,row.dist+extension,y]);
    }
    let previous=stripRow(0,-padding);
    for(let i=0;i<=rows.length;i++){
      const current=i===rows.length?stripRow(i-1,padding):stripRow(i);
      data.push(...previous[0],...previous[1],...current[0],...previous[1],...current[1],...current[0]);
      previous=current;
    }
  });
  return {data:new Float32Array(data),ranges};
}
function geometryBuffer(gl,environment){
  const vao=gl.createVertexArray(),buffer=gl.createBuffer();
  gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
  const attributes=[[0,3,0],[1,3,12],[2,2,24]];
  if(environment)attributes.push([3,4,32]);
  for(const [i,count,offset] of attributes){
    gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,count,gl.FLOAT,false,environment?48:32,offset);
  }
  return {vao,buffer};
}
function shadowTarget(gl){
  const size=1024,texture=gl.createTexture(),framebuffer=gl.createFramebuffer();
  gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,texture);
  gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,size*3,size);
  for(const axis of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,axis,gl.CLAMP_TO_EDGE);
  for(const filter of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,filter,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE);
  gl.bindFramebuffer(gl.FRAMEBUFFER,framebuffer);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,texture,0);
  gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('台灯阴影缓冲初始化失败。');
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.activeTexture(gl.TEXTURE0);
  return {size,texture,framebuffer};
}
function lightView(position,axis,scale){
  const right=C.unit(cross(axis,[0,0,1])),up=cross(right,axis);
  const depth=1.025,offset=-.50625*scale,focal=.50;
  const rows=[C.mul(right,focal),C.mul(up,focal),C.mul(axis,depth),axis];
  const m=[];
  for(let i=0;i<3;i++)for(const row of rows)m.push(row[i]);
  rows.forEach((row,i)=>m.push(-C.dot(row,position)+(i===2?offset:0)));
  return m;
}
function create(){
  const canvas=document.createElement('canvas');
  const gl=canvas.getContext('webgl2',{alpha:false,antialias:true,depth:true,preserveDrawingBuffer:false});
  if(!gl)throw Error('纸面镜头需要 WebGL 2。');
  const program=gl.createProgram();
  for(const [type,source] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]){
    const shader=compile(gl,type,source);gl.attachShader(program,shader);gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const names='kind eye right up forward lens stock fold build ink deskZ aim lightMatrix shadowMatrices[0] shadowPass depthMap stationery contacts roomScale barA barB shelfLight'.split(' ');
  const U=Object.fromEntries(names.map(n=>[n,gl.getUniformLocation(program,n)]));
  const paper=geometryBuffer(gl,false),environment=geometryBuffer(gl,true),depth=shadowTarget(gl);
  paperTexture(gl);root.PortalDesk.textures(gl);
  gl.uniform1i(U.depthMap,1);gl.uniform1i(U.stationery,2);gl.uniform1i(U.contacts,3);gl.clearColor(.039,.049,.060,1.);
  let key,g,ranges,ratio,track,desk;
  return function draw(width,height,f){
    if(gl.isContextLost())throw Error('纸面渲染的 WebGL 上下文已丢失，请重新打开页面。');
    if(width!==canvas.width||height!==canvas.height){canvas.width=width;canvas.height=height;}
    const params=f.params,next=[params.R/params.a,params.h/params.a].join(',');
    if(key!==next){
      g=F.geometry(params);const m=meshes(g);ranges=m.ranges;
      ratio=16/9;track=F.cameraTrack(g,ratio);desk=root.PortalDesk.build(g);
      if(key===undefined)root.PortalDesk.contactTexture(gl,desk.contacts);
      gl.uniform1f(U.roomScale,desk.scale);
      gl.bindBuffer(gl.ARRAY_BUFFER,paper.buffer);gl.bufferData(gl.ARRAY_BUFFER,m.data,gl.STATIC_DRAW);
      gl.bindBuffer(gl.ARRAY_BUFFER,environment.buffer);gl.bufferData(gl.ARRAY_BUFFER,desk.data,gl.STATIC_DRAW);
      key=next;
    }
    const aspect=width/height;
    if(ratio!==aspect){track=F.cameraTrack(g,aspect);ratio=aspect;}
    const progress=C.clamp(f.local/f.shot.duration);
    const s=F.animation(g,progress*F.duration),cam=track(progress);
    const forward=C.unit(C.sub(cam.target,cam.eye)),right=C.unit(cross(forward,[0,0,1])),up=cross(right,forward);
    const focal=1/Math.tan(cam.fov*Math.PI/360),near=.018,far=120+10*Math.max(g.X,g.Y,g.h);
    gl.uniform4f(U.stock,g.R,g.h,g.X,g.Y);gl.uniform4f(U.lens,focal/aspect,focal,(far+near)/(far-near),-2*near*far/(far-near));
    for(const [name,value] of Object.entries({eye:cam.eye,forward,right,up}))gl.uniform3fv(U[name],value);
    gl.uniform1f(U.fold,s.fold);gl.uniform4f(U.build,s.cut,s.arc,s.sweep,s.guide);gl.uniform1f(U.ink,s.ink);
    const deskZ=-g.h-.032-5.1*C.ease((progress*F.duration-44)/7);
    const shift=[0,0,deskZ],center=C.mix(desk.emitterA,desk.emitterB,.5);
    const aim=C.unit(C.sub(desk.aim,center));
    gl.uniform3fv(U.barA,C.add(desk.emitterA,shift));gl.uniform3fv(U.barB,C.add(desk.emitterB,shift));
    gl.uniform3fv(U.shelfLight,C.add(desk.shelfLight,shift));
    gl.uniform1f(U.deskZ,deskZ);gl.uniform3fv(U.aim,aim);
    const lights=[.11270167,.5,.88729833].map(t=>C.add(C.mix(desk.emitterA,desk.emitterB,t),shift));
    const matrices=lights.map(light=>lightView(light,aim,desk.scale));
    gl.uniformMatrix4fv(U['shadowMatrices[0]'],false,matrices.flat());
    function drawPaper(){
      gl.bindVertexArray(paper.vao);gl.uniform1i(U.kind,1);gl.drawArrays(gl.TRIANGLES,...(s.cut===1?ranges.cutSheet:ranges.sheet));
      if(s.arc>0){gl.uniform1i(U.kind,2);gl.drawArrays(gl.TRIANGLES,...ranges.rim);}
    }
    gl.enable(gl.DEPTH_TEST);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,null);
    gl.bindFramebuffer(gl.FRAMEBUFFER,depth.framebuffer);
    gl.clear(gl.DEPTH_BUFFER_BIT);gl.uniform1i(U.shadowPass,1);
    // Cover the comparison filter's footprint on a grazing paper plane.
    gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(2.8,2.);
    for(let i=0;i<matrices.length;i++){
      gl.viewport(i*depth.size,0,depth.size,depth.size);
      gl.uniformMatrix4fv(U.lightMatrix,false,matrices[i]);
      gl.bindVertexArray(environment.vao);gl.uniform1i(U.kind,0);
      gl.drawArrays(gl.TRIANGLES,0,desk.deskCount);gl.drawArrays(gl.TRIANGLES,...desk.casters);
      drawPaper();
    }
    gl.disable(gl.POLYGON_OFFSET_FILL);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.bindTexture(gl.TEXTURE_2D,depth.texture);gl.activeTexture(gl.TEXTURE0);
    gl.uniform1i(U.shadowPass,0);gl.viewport(0,0,width,height);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    gl.bindVertexArray(environment.vao);gl.uniform1i(U.kind,0);gl.drawArrays(gl.TRIANGLES,0,desk.count);
    drawPaper();
    if(s.ink>0){
      // An ink decal has no volume. Bias only its depth to resolve differences
      // between the sampled stroke and the polygonal approximation to the wall.
      gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(-2,-10);
      gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
      gl.uniform1i(U.kind,3);gl.drawArrays(gl.TRIANGLES,...ranges.ink);
      gl.disable(gl.BLEND);gl.disable(gl.POLYGON_OFFSET_FILL);
    }
    return canvas;
  };
}
let renderer;
root.PortalPaperRender={frame:(width,height,f)=>(renderer||=create())(width,height,f)};
})(globalThis);
