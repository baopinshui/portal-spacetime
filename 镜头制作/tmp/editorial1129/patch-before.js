function coneDemonstration(tip,world,a,h){
  const pi=Math.PI,R0=.215,phi=Math.acos(a/h),s0=-h*phi,k=Math.sin(phi),c=a/h;
  const half=pi*(1+k)/2;
  const smooth=(n,lo,hi)=>{let t=Math.max(0,Math.min(1,(n-lo)/(hi-lo)));return t*t*t*(10+t*(-15+6*t))};
  const dot=(p,q)=>p.reduce((s,x,i)=>s+x*q[i],0), sub=(p,q)=>p.map((x,i)=>x-q[i]);
  const cross=(p,q)=>[p[1]*q[2]-p[2]*q[1],p[2]*q[0]-p[0]*q[2],p[0]*q[1]-p[1]*q[0]];
  const unit=v=>v.map(x=>x/Math.hypot(...v)),mix=(x,y,t)=>x+(y-x)*t;
  const center=world(tip), W=1920,H=1080;
  // Use the actual meridian metric B(v)^2 dβ²+dv². e→0 magnifies the
  // physical neighbourhood about its apex and gives the limiting cone.
  function meridian(v,e){
    const z=e*v/(2*h),sinc=z===0?1:Math.sin(z)/z;
    return [v*sinc*Math.sin(s0/h+z),-v*sinc*Math.cos(s0/h+z)];
  }
  const glc=document.createElement('canvas');glc.width=W;glc.height=H;
  const gl=glc.getContext('webgl2',{alpha:true,antialias:true,premultipliedAlpha:false,preserveDrawingBuffer:true});
  const prog=gl.createProgram();
  for(const [type,source] of [[gl.VERTEX_SHADER,`#version 300 es
    layout(location=0) in vec4 pos;layout(location=1) in vec3 tone;layout(location=2) in vec2 polar;
    out vec3 colorV;out vec2 param;
    void main(){gl_Position=pos;colorV=tone;param=polar;}`],[gl.FRAGMENT_SHADER,`#version 300 es
    precision highp float;in vec3 colorV;in vec2 param;out vec4 color;
    void main(){
      vec3 ink=colorV;
      if(param.x>=0.){
        vec2 g=param*vec2(4.,12.);vec2 d=abs(fract(g+.5)-.5)/max(fwidth(g),vec2(.0001));
        float line=(1.-smoothstep(.0,1.15,min(d.x,d.y)))*smoothstep(.025,.17,param.x);
        ink=mix(ink,vec3(.82,.91,.88),line*.28);
      }color=vec4(ink,1.);
    }`]]){
    const sh=gl.createShader(type);gl.shaderSource(sh,source);gl.compileShader(sh);
    if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));gl.attachShader(prog,sh);
  }
  gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
  for(const [i,size,off] of [[0,4,0],[1,3,16],[2,2,28]]){
    gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,size,gl.FLOAT,false,36,off);
  }
  gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
  const angle=.56,cs=Math.cos(angle),sn=Math.sin(angle);
  function path(impact,e,whole){
    const endBeta=whole?-pi/2:0;
    const first=-Math.sqrt(R0*R0-impact*impact),stop=impact*Math.tan(angle),out=[];
    for(let j=0;j<=65;j++){
      const t=mix(first,stop,j/65),x=t*cs-impact*sn,y=t*sn+impact*cs;
      out.push([Math.hypot(x,y),Math.atan2(y,-x),t-first]);
    }
    const v0=impact/cs,side=Math.sign(v0),ell=-cs*Math.abs(meridian(v0,e)[0]);
    function deriv(q){
      const B=meridian(q[0],e)[0],bp=Math.sin((s0+e*q[0])/h);
      return [q[1],ell*ell*bp/(B*B*B),ell/(B*B)];
    }
    function add(q,v,t){return q.map((x,i)=>x+t*v[i]);}
    let q=[v0,sn,pi/2],dist=stop-first;const dl=.00085;
    for(let j=0;j<700;j++){
      const d1=deriv(q),d2=deriv(add(q,d1,dl/2)),d3=deriv(add(q,d2,dl/2)),d4=deriv(add(q,d3,dl));
      const next=q.map((x,i)=>x+dl*(d1[i]+2*d2[i]+2*d3[i]+d4[i])/6);
      let frac=1;
      if(next[2]<endBeta)frac=Math.min(frac,(q[2]-endBeta)/(q[2]-next[2]));
      if(Math.abs(next[0])>=R0)frac=Math.min(frac,(side*R0-q[0])/(next[0]-q[0]));
      q=q.map((x,i)=>mix(x,next[i],frac));dist+=dl*frac;
      out.push([Math.abs(q[0]),side*(pi/2+k*(pi/2-q[2])),dist]);
      if(frac<1)break;
    }
    return out;
  }
  function rotate(v,axis,t){const co=Math.cos(t),si=Math.sin(t),cr=cross(axis,v),d=dot(axis,v);return v.map((x,i)=>x*co+cr[i]*si+axis[i]*d*(1-co));}
  function turnView(original,final,t){
    const axis=unit(cross(original[2],final[2])),angle=Math.acos(Math.max(-1,Math.min(1,dot(original[2],final[2]))));
    const endRight=rotate(original[0],axis,angle),twist=Math.atan2(dot(cross(endRight,final[0]),final[2]),dot(endRight,final[0]));
    const z=rotate(original[2],axis,t*angle),x=rotate(rotate(original[0],axis,t*angle),z,t*twist);
    return [x,cross(z,x),z];
  }
  return function render(ctx,n,cam){
    const isolate=.72*smooth(n,76,112)+.28*smooth(n,140,162),alpha=smooth(n,66,94),limit=smooth(n,131,152),unroll=smooth(n,152,225);
    ctx.save();ctx.fillStyle='rgb(17,22,25)';ctx.globalAlpha=isolate;ctx.fillRect(0,0,W,H);ctx.globalAlpha=1;
    const endView=smooth(n,145,222),e=1-limit;
    function surface(r,g,other=false){
      const side=g<0?-1:1,ag=Math.abs(g);
      const onFace=ag<=pi/2+1e-9;
      const v=onFace?r*Math.sin(g):side*r;
      let v3;
      if(onFace){const [b,z]=meridian(v,e);v3=[r*Math.cos(g),b,z];}
      else if(unroll===0){
        const be=pi/2-(ag-pi/2)/k,[b,z]=meridian(v,e);
        v3=[-b*Math.cos(be),b*Math.sin(be),z];
      }else{
        const kk=mix(k,1,unroll),zeta=(ag-pi/2)/kk,cm=1-Math.cos(zeta);
        const ey=[0,-side*k,-side*c],ex=[side,0,0],en=[0,side*c,-side*k];
        const turn=side>0?pi*unroll:0,exr=rotate(ex,ey,turn),enr=rotate(en,ey,turn);
        v3=ey.map((x,i)=>r*((1-kk*kk*cm)*x+kk*Math.sin(zeta)*exr[i]+kk*Math.sqrt(1-kk*kk)*cm*enr[i]));
      }
      if(other)v3[1]*=-1;
      return world(v3.map((x,i)=>x+tip[i]));
    }
    const back=unit(sub(cam.eye,cam.target)),rt=unit(cross([0,0,1],back)),up=cross(back,rt);
    const cb=Math.cos(.87),sb=Math.sin(.87),fx=[1,0,0],fy=[0,-k,c];
    const finalX=fx.map((x,i)=>cb*x+sb*fy[i]),finalY=fx.map((x,i)=>-sb*x+cb*fy[i]);
    const basis=turnView([rt,up,back],[finalX,finalY,cross(finalX,finalY)],endView);
    const target=cam.target.map((x,i)=>mix(x,center[i],endView));
    const range=mix(Math.hypot(...sub(cam.eye,cam.target)),.65,endView);
    const focal=1/Math.tan(cam.fov*pi/360);
    function project(p){
      const q=sub(p,target),z=range-dot(q,basis[2]);
      return [dot(q,basis[0])*focal*H/W,dot(q,basis[1])*focal,(z-.036),z];
    }
    const verts=[];
    function vertex(p,col,uv){verts.push(...p,...col,...uv);}
    function addLine(points,w,col,bias){
      const proj=points.map(q=>project(q)), left=[],right=[];
      for(let i=0;i<proj.length;i++){
        const p=proj[i],a=proj[Math.max(i-1,0)],b=proj[Math.min(i+1,proj.length-1)];
        const dx=(b[0]/b[3]-a[0]/a[3])*W,dy=(b[1]/b[3]-a[1]/a[3])*H,mag=Math.hypot(dx,dy)||1;
        const ox=-dy/mag*w/W*p[3],oy=dx/mag*w/H*p[3];
        left.push([p[0]+ox,p[1]+oy,p[2]-bias*p[3],p[3]]);right.push([p[0]-ox,p[1]-oy,p[2]-bias*p[3],p[3]]);
      }
      for(let i=1;i<points.length;i++)for(const p of [left[i-1],right[i-1],left[i],left[i],right[i-1],right[i]])vertex(p,col,[-1,0]);
    }
    const rows=18;
    const angles=[];for(const [lo,hi,count] of [[-half,-pi/2,28],[-pi/2,pi/2,78],[pi/2,half,28]]){
      for(let i=0;i<count;i++)angles.push(mix(lo,hi,i/count));}angles.push(half);
    function drawSheet(other){
    const rings=Array.from({length:rows+1},(_,j)=>angles.map((g,i)=>{
      const r=R0*j/rows,p=surface(r,g,other);
      const tan=sub(surface(Math.max(r,.001),g+.0002,other),surface(Math.max(r,.001),g-.0002,other)),normal=unit(cross(sub(surface(r+.0001,g,other),p),tan));
      const diffuse=.77+.20*Math.abs(dot(normal,unit([.3,.5,.8]))),tone=other?[.41,.47,.50]:Math.abs(g)<=pi/2?[.37,.61,.59]:[.31,.55,.55];
      return [project(p),tone.map(x=>x*diffuse),[j/rows,g/(2*half)]];
    }));
    for(let j=1;j<=rows;j++)for(let i=1;i<angles.length;i++)
      for(const q of [rings[j-1][i-1],rings[j][i-1],rings[j][i],rings[j-1][i-1],rings[j][i],rings[j-1][i]])vertex(...q);
    addLine(angles.map(g=>surface(R0,g,other)),3.8,other?[.56,.64,.63]:[.8,.88,.80],.00035);
    }
    const secondOpacity=1-smooth(n,137,160);
    if(secondOpacity>0)drawSheet(true);
    const secondary=verts.length/9;
    drawSheet(false);
    for(const g of [-half,half])addLine(Array.from({length:32},(_,i)=>surface(R0*i/31,g)),3.8,[.97,.67,.32],.0004);
    const draw=smooth(n,83,151);
    for(const impact of [-.041,.041]){
      const line=path(impact,e,false),wanted=draw*.52,points=[];
      for(let i=0;i<line.length;i++){
        const q=line[i];if(q[2]>wanted){if(i){const a=line[i-1],f=(wanted-a[2])/(q[2]-a[2]);points.push(surface(mix(a[0],q[0],f),mix(a[1],q[1],f)));}break;}
        points.push(surface(q[0],q[1]));
      }
      if(points.length>1){addLine(points,10,[.14,.25,.25],.0008);addLine(points,6.3,[1.,.985,.89],.00093);}
    }
    const mainEnd=verts.length/9;
    if(secondOpacity>0)for(const impact of [-.041,.041]){
      const pts=path(impact,e,true).filter(q=>Math.abs(q[1])>half && q[2]<=draw*.52).map(q=>surface(q[0],Math.sign(q[1])*(2*half-Math.abs(q[1])),true));
      if(pts.length>1){addLine(pts,9,[.16,.25,.25],.00065);addLine(pts,5.4,[.98,.96,.82],.00093);}
    }
    const extraEnd=verts.length/9, hiddenRuns=[];
    for(const impact of [-.041,.041]){
      const ray=path(impact,e,false);
      let run=[];
      for(const q of ray){
        if(q[2]<draw*.52 && Math.floor(q[2]/.007)%2===0){run.push(surface(q[0],q[1]));continue;}
        if(run.length>1)hiddenRuns.push(run);run=[];
      }
      if(run.length>1)hiddenRuns.push(run);
    }
    for(const run of hiddenRuns)addLine(run,3.5,[.82,.86,.75],.0010);
    const dashEnd=verts.length/9;
    const cp=project(center);
    for(let j=0;j<32;j++)for(const t of [null,2*pi*j/32,2*pi*(j+1)/32]){
      const p=cp.slice();if(t!==null){p[0]+=Math.cos(t)*.009*p[3]*H/W;p[1]+=Math.sin(t)*.009*p[3];}p[2]-=.0012*p[3];vertex(p,[1.,.56,.30],[-1,0]);
    }
    gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(verts),gl.DYNAMIC_DRAW);
    function paint(both){
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.depthFunc(gl.LEQUAL);
      gl.drawArrays(gl.TRIANGLES,both?0:secondary,(both?extraEnd:mainEnd)-(both?0:secondary));
      gl.depthFunc(gl.GREATER);gl.depthMask(false);gl.drawArrays(gl.TRIANGLES,extraEnd,dashEnd-extraEnd);gl.depthMask(true);
      gl.depthFunc(gl.LEQUAL);gl.drawArrays(gl.TRIANGLES,dashEnd,verts.length/9-dashEnd);
    }
    if(secondOpacity===1||secondOpacity===0){paint(secondOpacity===1);ctx.globalAlpha=alpha;ctx.drawImage(glc,0,0);}
    else{
      const base=document.createElement('canvas');base.width=W;base.height=H;
      const bc=base.getContext('2d');bc.drawImage(ctx.canvas,0,0);paint(true);bc.drawImage(glc,0,0);
      paint(false);ctx.globalAlpha=1;ctx.drawImage(glc,0,0);ctx.globalAlpha=secondOpacity;ctx.drawImage(base,0,0);
    }
    ctx.globalAlpha=smooth(n,157,186);ctx.fillStyle='#e6ece9';ctx.font='bold 36px Microsoft YaHei';ctx.fillText('对称半片的局部展开',90,105);
    ctx.restore();
  };
}

