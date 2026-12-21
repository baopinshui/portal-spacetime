const $=id=>document.getElementById(id);
const stage=$('stage'),film=$('film'),rail=$('tracks');
const ink='#e4eceb',muted='#a1b0b6',mint='#8ce1c6',amber='#f0bb72';
let pick=[],marks=[],railMap,external,curveCache=null;
let cameraView={kind:'orbit',yaw:2.45,pitch:.55,zoom:1.15,focus:[-1.25,.98,-.65],size:6.3};
function canvasSize(canvas){
  const box=canvas.getBoundingClientRect(),w=box.width,h=box.height,dpr=Math.min(devicePixelRatio||1,2);
  if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr)}
  const ctx=canvas.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
  ctx.lineJoin='round';ctx.lineCap='round';return {ctx,w,h};
}
function line(ctx,points,color,width=1,dash=[]){
  ctx.strokeStyle=color;ctx.lineWidth=width;ctx.setLineDash(dash);ctx.beginPath();
  let open=false;for(const p of points){if(!p){open=false;continue}if(open)ctx.lineTo(p[0],p[1]);else ctx.moveTo(p[0],p[1]);open=true}
  ctx.stroke();ctx.setLineDash([]);
}
function poly(ctx,points,color){
  if(points.some(p=>!p))return;
  ctx.beginPath();ctx.moveTo(...points[0].slice(0,2));for(const p of points.slice(1))ctx.lineTo(...p.slice(0,2));ctx.closePath();ctx.fillStyle=color;ctx.fill();
  ctx.strokeStyle=color;ctx.lineWidth=.55;ctx.stroke();
}
function circle(ctx,x,y,r,fill,stroke,width=1.4){
  ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.lineWidth=width;ctx.strokeStyle=stroke;ctx.stroke()}
}
function diamond(ctx,x,y,r,fill,stroke){
  const a=[[x,y-r],[x+r,y],[x,y+r],[x-r,y]];poly(ctx,a,fill);if(stroke)line(ctx,[...a,a[0]],stroke,1);
}
function viewBasis(w,h){
  const {kind,yaw,pitch,focus,size,zoom}=cameraView, cp=Math.cos(pitch);
  let back=[cp*Math.sin(yaw),Math.sin(pitch),cp*Math.cos(yaw)],up=[0,1,0];
  if(kind==='top'){back=[0,1,0];up=[0,0,-1]}
  if(kind==='front')back=[0,0,1];if(kind==='side')back=[1,0,0];
  const f=mul(back,-1),r=norm(cross(f,up)),y=cross(r,f),dist=size*2.45,eye=add(focus,mul(back,dist));
  const scale=Math.min(w/(size*1.25),h/size)*zoom,ortho=kind!=='orbit';
  const project=p=>{
    const d=sub(p,eye),z=dot(d,f);if(z<.02)return null;
    const s=scale*(ortho?1:dist/z);return [w*.5+s*dot(d,r),h*.51-s*dot(d,y),z];
  };
  return {project,eye,r,y,f,dist,scale,ortho};
}
const moveV=REF.seg.U.slice(1).map(x=>x/REF.seg.U[0]);
const movingBasis=REF.seg.E.map(e=>sub(e.slice(1),mul(moveV,e[0])));
const stillBasis=[[1,0,0],[0,1,0],[0,0,1]];
const centerAt=t=>sub(add(REF.seg.O.slice(1),mul(moveV,t-REF.seg.O[0])),REF.waiting);
function lightDelay(d,v){
  const d2=dot(d,d);if(d2===0)return 0;const dv=dot(d,v);
  return d2/(Math.sqrt(dv*dv+(1-dot(v,v))*d2)+dv);
}
function buildCubes(t,viewer,optical){
  const cubes=[{center:zero(),axes:stillBasis,v:zero(),moving:false},{center:centerAt(t),axes:movingBasis,v:moveV,moving:true}];
  const faces=[];
  for(const cube of cubes){
    const {center,axes,v,moving}=cube;
    const point=q=>{let p=center;for(let j=0;j<3;j++)p=add(p,mul(axes[j],q[j]));
      return optical&&moving?sub(p,mul(v,lightDelay(sub(p,viewer),v))):p};
    const delay=optical?lightDelay(sub(center,viewer),v):0;
    const reading=Math.max(0,Math.floor((moving?(t-delay-REF.seg.O[0])/REF.seg.U[0]:t-delay)/UNIT));
    for(let axis=0;axis<3;axis++)for(const sign of [-1,1]){
      const i=(axis+1)%3,j=(axis+2)%3;
      // Keep the face lettering upright on the vertical walls.
      const a=axis===1?0:axis===2?0:2,b=axis===1?2:1;
      const horizontal=axis===2?sign:axis===0?-sign:1;
      const uv=(x,y)=>{const q=zero();q[axis]=sign*.54;q[a]=x*.54*horizontal;q[b]=y*.54;return point(q)};
      const mid=uv(0,0),edgeA=sub(uv(.001,0),mid),edgeB=sub(uv(0,.001),mid);
      let n=norm(cross(edgeA,edgeB));const outward=mul(cross(axes[i],axes[j]),sign);
      if(dot(n,outward)<0)n=mul(n,-1);
      if(dot(n,sub(viewer,mid))<=0)continue;
      faces.push({uv,axis,sign,moving,reading,depth:length(sub(mid,viewer))});
    }
  }
  return faces.sort((a,b)=>b.depth-a.depth);
}
const glyphs=['1111110','0110000','1101101','1111001','0110011','1011011','1011111','1110000','1111111','1111011'];
const segments=[[[0,1],[1,1]],[[1,1],[1,.5]],[[1,.5],[1,0]],[[0,0],[1,0]],[[0,.5],[0,0]],[[0,1],[0,.5]],[[0,.5],[1,.5]]];
function drawCubes(ctx,faces,project,detail){
  for(const face of faces){
    const {uv,axis,sign,moving,reading}=face, p=(x,y)=>project(uv(x,y));
    const quad=(x0,y0,x1,y1,color)=>poly(ctx,[p(x0,y0),p(x1,y0),p(x1,y1),p(x0,y1)],color);
    const palettes=moving?[['#a78358','#dfb981'],['#c19e6b','#f2d8a2'],['#997b55','#d3af78']]:
      [['#758e83','#a3b8a8'],['#b1c4b2','#d2ddc7'],['#80988b','#b0c0ac']];
    const colors=palettes[axis];
    for(let i=0;i<4;i++)for(let j=0;j<4;j++)quad(i/2-1,j/2-1,(i+1)/2-1,(j+1)/2-1,colors[(i+j+(sign>0?1:0))%2]);
    // Subdivide the face bands because aberration bends projected straight edges.
    for(let i=0;i<6;i++)quad(-.94+i*1.88/6,-.39,-.94+(i+1)*1.88/6,.39,moving?'#44382e':'#293a36');
    const chars=('+'+reading).split(''),unit=1.36/chars.length;
    chars.forEach((ch,i)=>{
      const left=-.68+i*unit+unit*.10,wide=unit*.74;
      const stroke=(x0,y0,x1,y1)=>{
        const h=.04;
        if(y0===y1)quad(left+wide*x0-h*.3,-.26+.52*y0-h,left+wide*x1+h*.3,-.26+.52*y1+h,'#f3f1d6');
        else quad(left+wide*x0-h,-.26+.52*Math.min(y0,y1),left+wide*x1+h,-.26+.52*Math.max(y0,y1),'#f3f1d6');
      };
      if(ch==='+'){stroke(.1,.5,.85,.5);stroke(.48,.2,.48,.8)}
      else segments.forEach((seg,j)=>{if(glyphs[Number(ch)]?.[j]==='1')stroke(...seg[0],...seg[1])});
    });
    if(!detail)line(ctx,[p(-1,-1),p(1,-1),p(1,1),p(-1,1),p(-1,-1)],'#24312d',.9);
  }
}
function absoluteTime(){return REF.t0+time*UNIT}
function knotPoint(key){return add(base(key.u),key.offset)}
function handlePoint(keys,i,side){
  const j=side==='in'?i-1:i+1;if(j<0||j>=keys.length)return null;
  const k=keys[i],factor=(keys[j].u-k.u)/3;
  return add(knotPoint(k),mul(add(baseD(k.u),k.tangent),factor));
}
function drawExternal(state){
  const {ctx,w,h}=canvasSize(stage);external=viewBasis(w,h);const proj=external.project;
  const bg=ctx.createLinearGradient(0,0,0,h);bg.addColorStop(0,'#1b252c');bg.addColorStop(1,'#11191e');ctx.fillStyle=bg;ctx.fillRect(0,0,w,h);
  for(let i=-7;i<=7;i++){
    line(ctx,[proj([i,-.55,-7]),proj([i,-.55,7])],i===0?'#40524e':'#2a343a',i===0?1.1:.7);
    line(ctx,[proj([-7,-.55,i]),proj([7,-.55,i])],i===0?'#48514f':'#2a343a',i===0?1.1:.7);
  }
  const keys=model.position;
  if(!curveCache||curveCache.track!==keys)curveCache={track:keys,points:Array.from({length:151},(_,i)=>pathGeometry(keys,i/150).p)};
  line(ctx,curveCache.points.map(proj),'#0c2621',5);
  line(ctx,curveCache.points.map(proj),mint,2.25);
  drawCubes(ctx,buildCubes(absoluteTime(),external.eye,false),proj,false);
  if(state.axes){
    const [r,y,f]=state.axes,span=Math.tan(rad(state.fov/2)),inv=mul(state.v,-1);
    const corners=[[-1,1],[1,1],[1,-1],[-1,-1]].map(([x,z])=>{
      const ray=norm(add(f,add(mul(r,span*x),mul(y,span*9/16*z))));
      return proj(add(state.p,mul(aberrate(ray,inv),.65)));
    });
    const origin=proj(state.p);line(ctx,[...corners,corners[0]],amber,1.5);
    for(const c of corners)line(ctx,[origin,c],amber,1);
  }
  pick=[];
  if(mode==='position'){
    const pos=proj(knotPoint(keys[selected.position]));
    for(const side of ['in','out']){
      const world=handlePoint(keys,selected.position,side);if(!world)continue;const point=proj(world);
      if(!pos||!point)continue;
      line(ctx,[pos,point],'#cadbd4',1.2,[4,3]);
      if(Math.hypot(pos[0]-point[0],pos[1]-point[1])>3){
        circle(ctx,...point.slice(0,2),5,part===side?'#d7ebe2':'#252e31','#b1c6bd',1.7);
        pick.push({point,world,kind:side,i:selected.position});
      }
    }
  }
  keys.forEach((key,i)=>{
    const world=knotPoint(key),point=proj(world);if(!point)return;
    const active=i===selected.position&&mode==='position';
    circle(ctx,...point.slice(0,2),active?7:5,active?mint:'#1c3731',mint,active?2:1.5);
    if(active){circle(ctx,...point.slice(0,2),2,'#24433a');ctx.fillStyle=ink;ctx.font='11px Consolas';ctx.fillText('P'+(i+1),point[0]+10,point[1]-9)}
    pick.push({point,world,kind:'node',i});
  });
  const eye=proj(state.p);if(eye){circle(ctx,...eye.slice(0,2),3,amber);circle(ctx,...eye.slice(0,2),11,'transparent','#cb9f6555',1)}
  const anchor=[w-42,h-34];
  for(const [v,label,color] of [[[1,0,0],'X','#d69989'],[[0,1,0],'Y','#97b89e'],[[0,0,1],'Z','#91b0cc']]){
    const dx=dot(v,external.r)*20,dy=-dot(v,external.y)*20;
    if(Math.hypot(dx,dy)<3)continue;
    line(ctx,[anchor,[anchor[0]+dx,anchor[1]+dy]],color,1.4);
    ctx.fillStyle=color;ctx.font='10px Consolas';ctx.fillText(label,anchor[0]+dx*1.25-3,anchor[1]+dy*1.25+3);
  }
}
function drawFilm(state){
  const {ctx,w,h}=canvasSize(film);
  const W=Math.min(w,h*16/9),H=W*9/16,ox=(w-W)/2,oy=(h-H)/2;
  ctx.fillStyle='#10161b';ctx.fillRect(0,0,w,h);
  ctx.save();ctx.beginPath();ctx.rect(ox,oy,W,H);ctx.clip();
  const bg=ctx.createLinearGradient(0,oy,0,oy+H);bg.addColorStop(0,'#29343c');bg.addColorStop(1,'#1b242b');ctx.fillStyle=bg;ctx.fillRect(ox,oy,W,H);
  if(state.axes){
    const [r,y,f]=state.axes,scale=W/2/Math.tan(rad(state.fov/2));
    const project=p=>{const ray=aberrate(norm(sub(p,state.p)),state.v),z=dot(ray,f);if(z<.0001)return null;
      return [w/2+scale*dot(ray,r)/z,h/2-scale*dot(ray,y)/z,z]};
    drawCubes(ctx,buildCubes(absoluteTime(),state.p,true),project,true);
    const cx=w/2,cy=h/2;line(ctx,[[cx-4,cy],[cx+4,cy]],'#e0f4e044',1);line(ctx,[[cx,cy-4],[cx,cy+4]],'#e0f4e044',1);
  }else{
    ctx.font='14px "Microsoft YaHei UI"';ctx.fillStyle=amber;ctx.textAlign='center';ctx.fillText(state.error,w/2,h/2);ctx.textAlign='left';
  }
  ctx.restore();$('lens').textContent=state.fov.toFixed(1)+'° HFOV  ·  '+length(state.v).toFixed(2)+' c';
}
function drawTime(){
  const {ctx,w,h}=canvasSize(rail),left=48,right=w-18,span=right-left;
  const x=t=>left+t/T*span;railMap={left,right,seconds:px=>clamp((px-left)/span*T,0,T)};
  ctx.font='11px Consolas';ctx.fillStyle=muted;
  for(let ms=0;ms<=700;ms+=100){const X=x(ms/1000);ctx.fillText((ms/1000).toFixed(1),X-8,13);line(ctx,[[X,20],[X,h-2]],'#39434a',.7)}
  marks=[];
  for(const [name,label,y,color] of [['position','位置',39,mint],['orientation','朝向',70,amber]]){
    ctx.fillStyle=muted;ctx.font='12px "Microsoft YaHei UI"';ctx.fillText(label,1,y+4);line(ctx,[[left,y],[right,y]],'#4a565f',1);
    model[name].forEach((k,i)=>{const X=x(k.time),active=mode===name&&selected[name]===i;
      if(active)circle(ctx,X,y,10,'#343e43','#657174',.8);
      diamond(ctx,X,y,active?6:5,active?color:'#293238',color);marks.push({x:X,y,name,i});
    });
  }
  const head=x(time);line(ctx,[[head,19],[head,h-2]],'#eff7f2',1.1);
  poly(ctx,[[head-4,18],[head+4,18],[head,24]],'#eff7f2');
}
