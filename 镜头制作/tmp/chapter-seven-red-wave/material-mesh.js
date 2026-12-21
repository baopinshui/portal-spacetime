// Draw the same texels as the intact ray-cast blocks, at their displaced positions.
function makeMaterialMesh(gl, cfg) {
  const previous = gl.getParameter(gl.CURRENT_PROGRAM), previousArray = gl.getParameter(gl.VERTEX_ARRAY_BINDING);
  const program = gl.createProgram();
  function attach(type, source) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source); gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
  }
  attach(gl.VERTEX_SHADER, `#version 300 es
    precision highp float;
    layout(location=0) in vec3 materialPoint;
    layout(location=1) in vec3 face;
    layout(location=2) in float node;
    layout(location=3) in float seamDist;
    uniform highp sampler2D displacement;
    uniform vec3 eye,forward,rightDir,up,base,offset;
    uniform float lens,angle,side,isGel,isGrain;
    out vec3 rest,normal,body; out float seam; out vec2 chipUV;
    void main() {
      rest=materialPoint; normal=face; seam=seamDist;
      body=rest-vec3(.5,.5,0.);
      if(isGel>.5){
        int id=int(node+.5);
        body+=texelFetch(displacement,ivec2(id%256,id/256),0).rgb *
              vec3(sign(body.xy),1.);
      }
      vec3 p=body+offset;
      p.xy=mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*p.xy;
      vec3 d=base+side*p-eye;
      if(isGrain>.5){
        d+=node*side*(face.x*rightDir+face.y*up);
        vec2 tile=vec2(mod(seamDist,16.),floor(seamDist/16.));
        chipUV=(tile+vec2(.001)+2.998*(face.xy*.5+.5))/16.;
      }
      float w=dot(d,forward);
      gl_Position=vec4(dot(d,rightDir)/(lens*16./9.),dot(d,up)/lens,w-.5,w);
    }`);
  attach(gl.FRAGMENT_SHADER, `#version 300 es
    precision highp float;
    in vec3 rest,normal,body; in float seam; in vec2 chipUV;
    uniform sampler2D slimeMap,rockSideMap,rockTopMap,rockBottomMap;
    uniform float isGel,isGrain,crack,openSeam;
    out vec4 color;
    vec2 uv(vec3 p,vec3 n) {
      if(n.x>.5)return p.yz;
      if(n.x<-.5)return vec2(1.-p.y,p.z);
      if(n.y>.5)return vec2(1.-p.x,p.z);
      if(n.y<-.5)return p.xz;
      if(n.z>.5)return p.xy;
      return vec2(p.x,1.-p.y);
    }
    void main() {
      if(isGrain>.5){ color=texture(rockSideMap,chipUV); return; }
      vec3 n=normalize(cross(dFdx(body),dFdy(body)));
      float shade=dot(n*n,vec3(.66,.83,1.));
      vec2 t=uv(rest,normal);
      if(isGel>.5){ color=texture(slimeMap,t); color.rgb*=shade; return; }
      bool broken=abs(normal.z)>1.5;
      if(broken)color=texture(rockBottomMap,t)*vec4(.81,.77,.72,1.);
      else if(normal.z>.5)color=texture(rockTopMap,t);
      else if(normal.z<-.5)color=texture(rockBottomMap,t);
      else color=texture(rockSideMap,t);
      float line=1.-smoothstep(.001,.008,abs(seam));
      color.rgb*=shade*(1.-crack*line*mix(.64,.38,openSeam));
    }`);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const loc = name => gl.getUniformLocation(program,name);
  const f = (name,value) => gl.uniform1f(loc(name),value);
  const v = (name,value) => gl.uniform3fv(loc(name),value);
  for (const [name,unit] of Object.entries({slimeMap:3,rockSideMap:4,rockTopMap:5,rockBottomMap:6,displacement:8}))
    gl.uniform1i(loc(name),unit);
  const texture = gl.createTexture(), rows = cfg.volume.texRows, n = cfg.volume.n;
  gl.activeTexture(gl.TEXTURE8); gl.bindTexture(gl.TEXTURE_2D,texture);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
  gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGB32F,256,rows);

  // The two fracture surfaces share exactly the same piecewise-linear height.
  // Four ridges support the settled fragment on either side of its centre of mass.
  const profileX=[-.012,-.01125,-.0075,.00425,-.037,-.03625,-.0325,-.02075,-.059];
  const profileY=[-.008,.013,.009,-.009,-.004,.017,.013,-.005,0];
  function profile(a,x){
    const u=Math.max(0,Math.min(1,x))*(a.length-1), j=Math.min(a.length-2,Math.floor(u));
    return a[j]+(a[j+1]-a[j])*(u-j);
  }
  const crackHeight=(x,y)=>.5+profile(profileX,x)+profile(profileY,y);
  function support(a,shift){
    // The difference attains its maximum at an endpoint or a knot of either surface.
    const lo=Math.max(0,shift),hi=Math.min(1,1+shift),knots=[lo,hi];
    for(let i=0;i<a.length;i++)knots.push(i/(a.length-1),i/(a.length-1)+shift);
    return Math.max(...knots.filter(x=>x>=lo&&x<=hi).map(x=>profile(a,x)-profile(a,x-shift)));
  }
  function build(shell) {
    const isGel=shell<2, data=[],lo=shell===0?window.pairAssets.innerMin[0]:0,hi=1-lo;
    const cells=isGel?Math.round(n*(hi-lo)):8;
    for(let axis=0;axis<3;axis++)for(const sign of [-1,1]){
      const along=(axis+1)%3,across=(axis+2)%3;
      const normal=[0,0,0]; normal[axis]=sign;
      const fracture=!isGel&&axis===2&&((shell===2&&sign===1)||(shell===3&&sign===-1));
      if(fracture)normal[axis]=2*sign;
      function point(i,j){
        const p=[0,0,0];
        p[axis]=sign<0?lo:hi; p[along]=lo+(hi-lo)*i/cells; p[across]=lo+(hi-lo)*j/cells;
        let index=0,separation=1;
        if(isGel){
          const [x,y,z]=p.map(t=>Math.round(t*n));
          index=(Math.abs(x-n/2)*(n/2+1)+Math.abs(y-n/2))*(n+1)+z;
        }else{
          const height=crackHeight(p[0],p[1]);
          p[2]=shell===2?p[2]*height:height+p[2]*(1-height);
          separation=fracture?1:p[2]-height;
        }
        return [...p,...normal,index,separation];
      }
      for(let i=0;i<cells;i++)for(let j=0;j<cells;j++){
        const a=point(i,j),b=point(i+1,j),c=point(i+1,j+1),d=point(i,j+1);
        data.push(...(sign>0?[...a,...b,...c,...a,...c,...d]:[...a,...c,...b,...a,...d,...c]));
      }
    }
    const vao=gl.createVertexArray(); gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);
    for(const [attribute,size,offset] of [[0,3,0],[1,3,12],[2,1,24],[3,1,28]]){
      gl.enableVertexAttribArray(attribute);gl.vertexAttribPointer(attribute,size,gl.FLOAT,false,32,offset);
    }
    return {vao,count:data.length/8};
  }
  const meshes=[0,1,2,3].map(build);
  // Use the original two bursts of square atlas chips. They leave the exposed
  // perimeter of the fracture, so the surviving halves can occlude the far side.
  let seed=987012;
  function random(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296;}
  const chips=Array.from({length:116},(_,index)=>{
    const main=index>=24,face=index%4,along=.035+.93*random();
    const nx=face===0?-1:face===1?1:0, ny=face===2?-1:face===3?1:0;
    const x=nx?(1+nx)/2:along, y=ny?(1+ny)/2:along;
    const outward=.34+.54*random(),tangent=(random()-.5)*.54;
    return {x,y,z:crackHeight(x,y)+(random()-.5)*(main?.095:.025),
      vx:nx*outward-ny*tangent,vy:ny*outward+nx*tangent,vz:.23+.78*random(),
      radius:main?.030+.034*random():.013+.017*random(),
      start:main?14:Math.floor(random()*6),life:37+Math.floor(34*random()),
      tile:Math.floor(random()*13)+16*Math.floor(random()*13)};
  });
  const chipVAO=gl.createVertexArray(), chipBuffer=gl.createBuffer();
  const chipVertices=new Float32Array(6*8*chips.length);
  gl.bindVertexArray(chipVAO);gl.bindBuffer(gl.ARRAY_BUFFER,chipBuffer);
  gl.bufferData(gl.ARRAY_BUFFER,chipVertices.byteLength,gl.STREAM_DRAW);
  for(const [attribute,size,offset] of [[0,3,0],[1,3,12],[2,1,24],[3,1,28]]){
    gl.enableVertexAttribArray(attribute);gl.vertexAttribPointer(attribute,size,gl.FLOAT,false,32,offset);
  }
  const corners=[[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]];
  function drawChips(age){
    let count=0;
    for(const chip of chips){
      const tick=age-chip.start;
      if(tick<0||tick>=chip.life)continue;
      const t=tick/60, gravity=4.1;
      const hit=(chip.vz+Math.sqrt(chip.vz**2+2*gravity*(chip.z-chip.radius)))/gravity;
      const flight=Math.min(t,hit),after=t-flight;
      const travel=flight+.22*(1-Math.exp(-4*after));
      const x=chip.x+chip.vx*travel,y=chip.y+chip.vy*travel;
      const shrink=Math.min(1,(chip.life-tick)/10), radius=chip.radius*shrink;
      const z=t<=hit?chip.z+chip.vz*t-.5*gravity*t*t:
        radius+Math.max(0,.18*(gravity*hit-chip.vz)*after-.5*gravity*after*after);
      for(const [a,b] of corners){
        chipVertices.set([x,y,z,a,b,0,radius,chip.tile],count*8);count++;
      }
    }
    if(!count)return;
    gl.bindVertexArray(chipVAO);gl.bindBuffer(gl.ARRAY_BUFFER,chipBuffer);
    gl.bufferSubData(gl.ARRAY_BUFFER,0,chipVertices,0,count*8);
    v('offset',[0,0,0]);f('isGrain',1);gl.drawArrays(gl.TRIANGLES,0,count);f('isGrain',0);
  }
  function draw(index){const m=meshes[index];gl.bindVertexArray(m.vao);gl.drawArrays(gl.TRIANGLES,0,m.count);}
  function restore(){gl.useProgram(previous);gl.bindVertexArray(previousArray);}
  restore();
  return (k,c,centers,side)=>{
    const frame=k-cfg.replay;
    if(frame<0)return;
    gl.useProgram(program);
    gl.activeTexture(gl.TEXTURE8); gl.bindTexture(gl.TEXTURE_2D,texture);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
    const stride=256*rows*3;
    gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,256,rows,gl.RGB,gl.FLOAT,window.gelMotion.subarray(frame*stride,(frame+1)*stride));
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
    v('eye',c.eye);v('forward',c.front);v('rightDir',c.right);v('up',c.up);f('lens',Math.tan(c.fov*Math.PI/360));f('side',side);
    gl.enable(gl.CULL_FACE);gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    const age=k-cfg.breakFrame;
    if(age>=-13){
      f('isGel',0);f('angle',.48);v('base',centers[1]);v('offset',[0,0,0]);
      const t=Math.max(0,age/60*.42), p=Math.min(1,t/.25), slide=p*(2-p);
      const dx=.24*slide,dy=-.045*slide;
      const z=support(profileX,dx)+support(profileY,dy)+Math.max(0,1.65*t-9.81/(2*cfg.length)*t*t);
      f('crack',Math.min(1,(age+13)/11));f('openSeam',slide);
      draw(2);v('offset',[dx,dy,z]);draw(3);
      if(age>=0)drawChips(age);
    }
    f('isGel',1);f('angle',1);v('base',centers[0]);v('offset',[0,0,0]);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
    for(const index of [0,1]){
      gl.colorMask(false,false,false,false);draw(index);
      gl.colorMask(true,true,true,true);draw(index);
    }
    gl.disable(gl.BLEND);gl.disable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);restore();
  };
}
