(function(root){
'use strict';
const C=root.PortalStudioCore,D=root.PortalDiagram,M=root.PortalEmbeddingModel,{add,sub,mul,dot,norm,unit,mix,clamp}=C;
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],blue=[6,117,255],orange=[255,133,9];
const tag=p=>Object.assign(p,{opposite:p[0]<0});
function grid(dst,fn,nu,nv,color,opacity=1){for(let i=0;i<nu;i++)for(let j=0;j<nv;j++){const p=[fn(i/nu,j/nv),fn((i+1)/nu,j/nv),fn((i+1)/nu,(j+1)/nv),fn(i/nu,(j+1)/nv)];p.color=typeof color==='function'?color((i+.5)/nu,(j+.5)/nv):color;p.opacity=opacity;dst.push(p);}}
function colorAt(u){const q=((u%1)+1)%1*4,y=q<1?1:q<2?Math.sin((1.5-q)*Math.PI):q<3?-1:Math.sin((2.5-q)*Math.PI);return mix(orange,blue,clamp(.5+.5*y));}
function construction(f){const {R,a,h}=f.params,mesh=[],L=D.layout(f.params),outerX=R+a+L.extension*1.5,outerY=a+L.extension*2;
  const tint=u=>mix([255,255,255],colorAt(u),f.paint),opacity=mix(2.8,1,f.paint);
  for(const patch of ['a','b']){
    const edge=u=>D.surfacePoint(patch,[u,0],f.params);
    grid(mesh,(u,v)=>{const p=edge(u),s=Math.min(outerX/Math.max(Math.abs(p[0]),1e-9),outerY/Math.max(Math.abs(p[1]),1e-9));return tag([mix(p[0],p[0]*s,v),mix(p[1],p[1]*s,v),p[2]]);},80,6,tint,opacity*f.planeOpacity);
    if(f.cut<1)grid(mesh,(u,v)=>{const p=edge(u);return tag([p[0]*v,p[1]*v,p[2]]);},80,5,tint,(1-f.cut)*opacity*f.planeOpacity);
  }
  for(const face of mesh)face.plane=true;
  if(f.join>0&&f.connectSweep>0)grid(mesh,(u,v)=>D.surfacePoint('throat',[M.sweepU(u*f.connectSweep,f.params),v*f.join],f.params),96,20,u=>tint(M.sweepU(u*f.connectSweep,f.params)),opacity);
  return mesh;
}
function paper(f){const {R,a,h}=f.params,mesh=[];grid(mesh,(u,v)=>M.paperPoint((u-.5)*2*R,(v-.5)*Math.PI*h,f.fold,h,a),24,24,orange);return mesh;}
function revolved(f){const mesh=[],half=D.surfaces(f.params).left,steps=8,sweep=f.sweep*2*Math.PI;
  // These are two-dimensional meridional slices of a 3-manifold in R4.
  // Their 3D projection is illustrative; no false 3D embedding is asserted.
  for(let i=0;i<steps;i++){const phi=i*2*Math.PI/steps;for(const face of half){const p=face.map(v=>M.projection4(M.lift(v,phi),f.projection4D));p.color=face.color;p.opacity=phi<=sweep?.15:0;mesh.push(p);}}
  for(const face of half){const p=face.map(v=>M.projection4(M.lift(v,sweep),f.projection4D));p.color=face.color;p.opacity=.85;mesh.push(p);}return mesh;
}
function paintPlane(ctx,P,f,z){
  const {R,a}=f.params,L=D.layout(f.params),X=R+a+L.extension*1.5,Y=a+L.extension*2,patch=z>0?'b':'a';
  const pathFor=points=>{const path=new Path2D();points.map(p=>P(tag(p))).forEach((p,i)=>i?path.lineTo(...p.slice(0,2)):path.moveTo(...p.slice(0,2)));path.closePath();return path;};
  const outer=pathFor([[-X,-Y,z],[X,-Y,z],[X,Y,z],[-X,Y,z]]),hole=pathFor(Array.from({length:160},(_,i)=>D.surfacePoint(patch,[i/160,0],f.params)));
  const outside=new Path2D(outer);outside.addPath(hole);
  // Fill each plane once: translucent tessellation would accumulate alpha at seams.
  const shade=.60+.40*Math.abs(dot([0,0,1],unit([-.4,-.5,1]))),opacity=Math.min(1,.34*mix(2.8,1,f.paint))*f.planeOpacity;
  for(const side of [-1,1]){ctx.save();ctx.clip(pathFor([[-X,0,z],[X,0,z],[X,side*Y,z],[-X,side*Y,z]]));ctx.fillStyle='rgb('+mix([255,255,255],side>0?blue:orange,f.paint).map(v=>Math.round(v*shade)).join(',')+')';const base=opacity*(1-f.cut);if(base>0){ctx.globalAlpha=base;ctx.fill(outer);}if(f.cut>0){ctx.globalAlpha=(opacity-base)/Math.max(1e-9,1-base);ctx.fill(outside,'evenodd');}ctx.restore();}
}
function meshPanel(ctx,W,H,mesh,f,options={}){const rect={x:.035*W,y:.045*H,w:.93*W,h:.91*H},L=D.layout(f.params,1),P=D.project(options.projectionMesh||mesh,rect,{eye:f.eye,angles:f.angles,zoom:f.zoom,target:options.target||[0,0,0],warp:options.uncompressed?undefined:L.warp});
  const light=unit([-.4,-.5,1]);P.items=[];P.params=f.params;P.unfold=1;
  for(const face of mesh){const p=face.map(P),n=unit(cross(sub(face[1],face[0]),sub(face[3],face[0]))),shade=.60+.40*Math.abs(dot(n,light)),fade=face.opacity??1;
    const path=new Path2D();p.forEach((v,i)=>i?path.lineTo(v[0],v[1]):path.moveTo(v[0],v[1]));path.closePath();
    P.items.push({p,path,world:face,depth:p.reduce((s,v)=>s+v[2],0)/4,opacity:Math.min(1,.34*fade),fade:fade>0?1:0,strokeAlpha:Math.min(1,fade),color:face.color||blue,shade,minX:Math.min(...p.map(v=>v[0])),maxX:Math.max(...p.map(v=>v[0])),minY:Math.min(...p.map(v=>v[1])),maxY:Math.max(...p.map(v=>v[1]))});
  }
  P.items.sort((a,b)=>a.depth-b.depth);ctx.save();ctx.beginPath();ctx.rect(rect.x,rect.y,rect.w,rect.h);ctx.clip();
  const hasPlanes=mesh.some(face=>face.plane),nearZ=P([0,0,f.params.h])[2]>P([0,0,-f.params.h])[2]?f.params.h:-f.params.h;
  if(hasPlanes)paintPlane(ctx,P,f,-nearZ);
  for(const item of P.items){if(item.fade<=0||item.world.plane)continue;ctx.globalAlpha=1;ctx.fillStyle='rgba('+item.color.map(x=>Math.round(x*item.shade)).join(',')+','+item.opacity+')';ctx.fill(item.path);ctx.globalAlpha=item.strokeAlpha;ctx.strokeStyle='rgba(158,188,224,.48)';ctx.lineWidth=.55;ctx.stroke(item.path);}
  if(hasPlanes)paintPlane(ctx,P,f,nearZ);
  ctx.restore();return {P,rect};
}
function label(ctx,text,x,y,color,size=20,align='center'){ctx.save();ctx.font='500 '+size+'px "Segoe UI","Microsoft YaHei",sans-serif';ctx.textAlign=align;ctx.textBaseline='middle';ctx.lineJoin='round';ctx.strokeStyle='rgba(0,0,0,.95)';ctx.lineWidth=4;ctx.strokeText(text,x,y);ctx.fillStyle=color||'#e8f3ff';ctx.fillText(text,x,y);ctx.restore();}
function visibility(P,p){if(!P.visibilityTiles){const tiles=new Map();for(const item of P.items){const x0=Math.max(-256,Math.floor(item.minX/32)),x1=Math.min(256,Math.floor(item.maxX/32)),y0=Math.max(-256,Math.floor(item.minY/32)),y1=Math.min(256,Math.floor(item.maxY/32));for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){const key=x+','+y;if(!tiles.has(key))tiles.set(key,[]);tiles.get(key).push(item);}}P.visibilityTiles=tiles;}
  return D.surfaceVisibility({params:P.params,unfold:P.unfold,items:P.visibilityTiles.get(Math.floor(p[0]/32)+','+Math.floor(p[1]/32))||[]},p);
}
function curve(ctx,P,points,color,width=3,alpha=1){ctx.save();ctx.strokeStyle=color;ctx.lineWidth=width;ctx.lineCap='round';
  const pts=points.map(P);for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i],m=mix(a,b,.5);m.opposite=points[i-1].opposite;ctx.globalAlpha=alpha*visibility(P,m);ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke();}ctx.restore();
}
function dotAt(ctx,P,p,color,r=5){const q=P(p);q.opposite=p.opposite;ctx.save();ctx.globalAlpha=visibility(P,q);ctx.fillStyle=color;ctx.strokeStyle='#101d2b';ctx.lineWidth=1.5;ctx.beginPath();ctx.arc(q[0],q[1],r,0,2*Math.PI);ctx.fill();ctx.stroke();ctx.restore();return q;}
function measure(ctx,P,a,b,text,W){const p=P(tag(a.slice())),q=P(tag(b.slice())),d=unit([q[0]-p[0],q[1]-p[1]]),n=[-d[1],d[0]],off=W*.025,A=[p[0]+n[0]*off,p[1]+n[1]*off],B=[q[0]+n[0]*off,q[1]+n[1]*off];
  ctx.save();ctx.strokeStyle='#fff5a0';ctx.lineWidth=Math.max(1,W/950);ctx.setLineDash([5,4]);ctx.beginPath();ctx.moveTo(p[0],p[1]);ctx.lineTo(A[0]+n[0]*8,A[1]+n[1]*8);ctx.moveTo(q[0],q[1]);ctx.lineTo(B[0]+n[0]*8,B[1]+n[1]*8);ctx.stroke();ctx.setLineDash([]);ctx.beginPath();ctx.moveTo(...A);ctx.lineTo(...B);for(const [v,sign] of [[A,1],[B,-1]]){ctx.moveTo(v[0]+d[0]*sign*9+n[0]*4,v[1]+d[1]*sign*9+n[1]*4);ctx.lineTo(...v);ctx.lineTo(v[0]+d[0]*sign*9-n[0]*4,v[1]+d[1]*sign*9-n[1]*4);}ctx.stroke();label(ctx,text,(A[0]+B[0])/2+n[0]*W*.018,(A[1]+B[1])/2+n[1]*W*.018,'#fff5a0',Math.max(13,W*.017));ctx.restore();
}
function shared(ctx,W,H,f){const actual={left:[f.params.R*.4,-f.params.a,-f.params.h],opacity:0,direction:null},spec=f.shot.diagram||{fullSurface:true,keys:[{t:0,expand:1,dim:1,angles:f.angles,eye:f.eye,zoom:f.zoom}]};
  const state=D.state(spec,f.local,actual,f.params);return D.draw(ctx,W,H,state,actual,f.local);
}
function footer(ctx,W,H,lines,alpha=1){ctx.save();ctx.globalAlpha=alpha;const size=Math.max(13,W*.016);lines.forEach((s,i)=>label(ctx,s,W*.5,H*.84+i*size*1.6,i?'#acc1d1':'#e9f4ff',size));ctx.restore();}
function planeGrid(ctx,P,f){const {R,a,h}=f.params,L=D.layout(f.params),X=R+a+L.extension*1.5,Y=a+L.extension*2;
  const segment=(from,to,alpha)=>{if(alpha<.001)return;const points=Array.from({length:25},(_,i)=>tag(mix(from,to,i/24)));curve(ctx,P,points,'#96acc1',.55,.42*alpha*f.planeOpacity);};
  for(const z of [-h,h]){
    for(let i=0;i<=24;i++){const x=mix(-X,X,i/24),dx=Math.max(0,Math.abs(x)-R),b=dx<a?Math.sqrt(a*a-dx*dx):0;segment([x,-Y,z],[x,-b,z],1);segment([x,b,z],[x,Y,z],1);if(b)segment([x,-b,z],[x,b,z],1-f.cut);}
    for(let i=0;i<=16;i++){const y=mix(-Y,Y,i/16),b=Math.abs(y)<a?R+Math.sqrt(a*a-y*y):0;segment([-X,y,z],[-b,y,z],1);segment([b,y,z],[X,y,z],1);if(b)segment([-b,y,z],[b,y,z],1-f.cut);}
  }
}
function draw(ctx,W,H,f){if(f.shot.kind==='paperFilm'){ctx.drawImage(root.PortalPaperRender.frame(W,H,f),0,0);return;}
  ctx.save();ctx.setTransform(1,0,0,1,0,0);ctx.globalAlpha=1;ctx.fillStyle='#000';ctx.fillRect(0,0,W,H);
  const {shot,params,local}=f;let view;
  if(shot.kind==='construction')view=meshPanel(ctx,W,H,construction(f),f);
  else if(shot.kind==='paper'){const center=[0,-(params.a-params.h),0],bounds=[];for(const x of [-params.R,params.R])for(const y of [-params.h,params.h])for(const z of [-Math.PI*params.h/2,Math.PI*params.h/2])bounds.push([x,center[1]+y,z]);view=meshPanel(ctx,W,H,paper(f),f,{uncompressed:true,target:center,projectionMesh:[bounds]});}
  else if(shot.kind==='revolve')view=meshPanel(ctx,W,H,revolved(f),f,{uncompressed:true});
  else view=shared(ctx,W,H,f);
  const {P}=view,scale=W/1920,font=Math.max(14,W*.016);
  if(shot.kind==='bridge'){ctx.restore();return view;}
  if(shot.kind==='construction'){
    planeGrid(ctx,P,f);
    for(const patch of ['a','b']){const line=Array.from({length:161},(_,i)=>D.surfacePoint(patch,[i/160,0],params));curve(ctx,P,line,patch==='a'?'#ffb556':'#8adcf8',Math.max(1.2,scale*3),f.cut);}
    if(f.join>0){const u=M.sweepU(f.connectSweep,params);curve(ctx,P,Array.from({length:97},(_,i)=>D.surfacePoint('throat',[u,i/96*f.join],params)),'#ff799e',Math.max(2,scale*5));for(const v of [0,1])dotAt(ctx,P,D.surfacePoint('throat',[u,v],params),'#ffb1c7',Math.max(3,scale*7));}
    footer(ctx,W,H,shot.note||[],f.overlay);
  }
  if(shot.kind==='requirements')footer(ctx,W,H,['曲率集中于有限区域    ·    门内平直    ·    入口为盘状'],f.overlay);
  if(shot.kind==='regions'){
    for(const [u0,u1,col] of [[.125,.25,'#7ff8ce'],[.25,.5,'#ff8fc3']])for(const v of [.15,.5,.85])curve(ctx,P,Array.from({length:81},(_,i)=>D.surfacePoint('throat',[mix(u0,u1,i/80),v],params)),col,Math.max(1.5,scale*4));
    footer(ctx,W,H,['直边 → 圆柱面，K = 0','曲边 → 圆环面；曲率局限于门框附近'],f.overlay);
  }
  if(shot.kind==='paper'){
    const path=Array.from({length:161},(_,i)=>M.paperPoint((i/160-.5)*1.6*params.R,(i/160-.5)*.8*Math.PI*params.h,f.fold,params.h,params.a));curve(ctx,P,path,'#90ffd8',Math.max(2,scale*4));
    const u=clamp(local/shot.duration);dotAt(ctx,P,M.paperPoint((u-.5)*1.6*params.R,(u-.5)*.8*Math.PI*params.h,f.fold,params.h,params.a),'#fff28d',Math.max(3,scale*7));
    footer(ctx,W,H,['dℓ² = dx² + ds²     ·     K = 0','弯曲改变外形，不改变纸面内的距离'],f.overlay);
  }
  if(shot.kind==='metric'){
    for(const [du,dv,col] of [[.065,0,'#ffb858'],[0,.22,'#8cecf5']])curve(ctx,P,Array.from({length:61},(_,i)=>D.surfacePoint('throat',[.34+du*i/60,.37+dv*i/60],params)),col,Math.max(2,scale*6));
    footer(ctx,W,H,['gᵢⱼ = ∂ᵢX · ∂ⱼX','柱面：dx² + h²dθ²       环面：h²dθ² + (a − h cos θ)²dβ²'],f.overlay);
  }
  if(shot.kind==='time'){
    const path=u=>D.surfacePoint('throat',[.53+.07*u,.12+.76*u],params);curve(ctx,P,Array.from({length:121},(_,i)=>path(i/120)),'#f0efd1',Math.max(1.5,scale*3));
    const colors=['#ffa864','#8ceeff','#e59aff'],speeds=[.55,1,1.45];
    speeds.forEach((speed,i)=>{const u=clamp(local/shot.duration*speed),q=dotAt(ctx,P,path(u),colors[i],Math.max(3,scale*7));if(shot.geodesics)label(ctx,['类时','类光','类空'][i],q[0]+W*.03,q[1]+(i-1)*H*.04,colors[i],font);});
    footer(ctx,W,H,['ds² = −dt² + dℓ²     ·     2+1d 超静态度规',shot.geodesics?'同一初始空间方向：同一条空间测地线':'每处静态时钟以相同速率前进'],f.overlay);
    if(!shot.geodesics)for(let i=0;i<3;i++){const x=W*(.22+.28*i),y=H*.74,r=H*.035;ctx.save();ctx.strokeStyle=colors[i];ctx.lineWidth=2;ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.moveTo(x,y);ctx.lineTo(x+r*.8*Math.sin(local),y-r*.8*Math.cos(local));ctx.stroke();ctx.restore();label(ctx,'τ = '+local.toFixed(2),x,y+r+font,colors[i],font*.85);}
  }
  if(shot.kind==='energy')footer(ctx,W,H,['gμν  →  Gμν  →  Tμν     ·     Gμν = 8πTμν（G = c = 1）','嵌入图描述内禀几何；不意味着周围平直空间凭空产生物质'],f.overlay);
  if(shot.kind==='revolve'){
    for(const uv of [[.375,.15],[.375,.5],[.375,.85],[.2,.5]]){const meridian=D.surfacePoint('throat',uv,params),line=Array.from({length:129},(_,i)=>M.projection4(M.lift(meridian,i/128*f.sweep*2*Math.PI),f.projection4D));curve(ctx,P,line,'#94efda',Math.max(1,scale*2));}
    footer(ctx,W,H,['(ρ, z, W)  →  (ρ cos φ, ρ sin φ, z, W)','4 维空间中的 3 维超曲面；当前显示切片族的 3 维投影'],f.overlay);
  }
  if(shot.kind==='parameters'){
    const name=shot.measure||'R',[a,b]=M.dimensions(params)[name];measure(ctx,P,a,b,(name==='R'?'R':'2'+name)+' = '+((name==='R'?1:2)*params[name]).toFixed(2),W);
    footer(ctx,W,H,shot.note||[],f.overlay);
  }
  if(f.dimensionOpacity>0){ctx.save();ctx.globalAlpha=f.dimensionOpacity;for(const name of ['R','a','h']){const [a,b]=M.dimensions(params)[name];measure(ctx,P,a,b,name==='R'?'R':'2'+name,W);}ctx.restore();}
  for(const g of shot.geodesicLines||[]){if(local<(g.start||0)||local>(g.end??Infinity))continue;
    const all=M.geodesicUV(g).map(uv=>D.surfacePoint('throat',uv,params)),lengths=all.slice(1).map((p,i)=>norm(sub(p,all[i])));let left=lengths.reduce((s,x)=>s+x,0)*(g.drawDuration?clamp((local-(g.start||0))/g.drawDuration):1);const points=[all[0]];
    for(let i=0;i<lengths.length&&left>0;i++){if(left>=lengths[i])points.push(all[i+1]);else {const p=mix(all[i],all[i+1],left/lengths[i]);p.opposite=all[i].opposite;points.push(p);}left-=lengths[i];}curve(ctx,P,points,g.color||'#9affdf',Math.max(1.5,scale*(g.width||4)));
  }
  ctx.save();ctx.globalAlpha=f.overlay;label(ctx,shot.title||'',W*.055,H*.095,'#e8f5ff',Math.max(18,W*.023),'left');if(shot.subtitle)label(ctx,shot.subtitle,W*.055,H*.14,'#9db8cb',Math.max(12,W*.013),'left');ctx.restore();ctx.restore();return view;
}
root.PortalEmbeddingRender={draw,construction,paper,revolved};
})(typeof globalThis!=='undefined'?globalThis:window);
