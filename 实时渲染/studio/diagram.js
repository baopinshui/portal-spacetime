(function(root){
'use strict';
const M=root.PortalStudioCore,{add,sub,mul,dot,norm,unit,mix,clamp}=M;
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
let cacheKey='',cached=null,markerLayer=null,arrowLayer=null,panelCache=null;
const faceYellow=[255,133,9],faceBlue=[6,117,255],faceColor=t=>mix(faceBlue,faceYellow,clamp(t));
// Diagram-only coordinates: preserve the rim scale while shortening the long
// planar span. The same map projects surfaces, markers and surface annotations.
function layout({R,a,h},unfold=0){
  const scale=Math.max(a,h),cut=R>4*scale,lo=.7*scale,hi=R-1.5*scale,width=.42*scale,removed=cut?hi-lo-width:0;
  const shorten=x=>!cut||x<=lo?x:x>=hi?x-removed:lo+(x-lo)*width/(hi-lo);
  const restore=x=>!cut||x<=lo?x:x>=lo+width?x+removed:lo+(x-lo)*(hi-lo)/width;
  const extension=.85*scale;
  return {cut,lo,hi,removed,extension,shorten,restore,warp:p=>[p.opposite?-shorten(-p[0])*unfold:shorten(p[0]),p[1],p[2]],target:[restore((shorten(R)+a+extension)/2)*(1-unfold),0,0]};
}
function oppositePoint(p){const q=[-p[0],p[1],p[2]];q.opposite=true;return q;}
function boundMarker(p,params,unfold=0){
  const {R,a,h}=params,L=layout(params),eps=1e-7*Math.max(R,a,h);
  // Exterior sheets lie at W = ±h. Clamp within that sheet, never in screen
  // coordinates: a far-away observer stays on the correct sheet's outer edge.
  if(Math.abs(Math.abs(p[2])-h)>eps)return p.slice();
  if(unfold>0&&p[0]<0){const q=boundMarker([-p[0],p[1],p[2]],params);return oppositePoint(q);}
  const x=Math.max(0,p[0]),dx=Math.max(0,x-R),d=Math.hypot(dx,p[1]),limit=a+L.extension;
  if(d<=limit)return [x,p[1],p[2]];
  const f=limit/d;return [x<=R?x:R+dx*f,p[1]*f,p[2]];
}
// Intrinsic coordinates: u winds around the entire stadium; v crosses the
// throat (0=A, 1=B) or extends outward on exterior sheet A/B.
function surfacePoint(patch,uv,params){const {R,a,h}=params,[u,v]=uv,L=layout(params),theta=(v-.5)*Math.PI;
  const r=patch==='throat'?a-h*Math.cos(theta):a+v*L.extension,z=patch==='throat'?h*Math.sin(theta):patch==='a'?-h:h;
  const q=((u%1)+1)%1*4;let x,y;
  if(q<1){x=-R+2*R*q;y=r;}
  else if(q<2){const t=(1.5-q)*Math.PI;x=R+r*Math.cos(t);y=r*Math.sin(t);}
  else if(q<3){x=R-2*R*(q-2);y=-r;}
  else{const t=(2.5-q)*Math.PI;x=-R+r*Math.cos(t);y=r*Math.sin(t);}
  const p=[x,y,z];p.opposite=q<.5||q>2.5;return p;
}
function surfaces(params){const {R,a,h}=params,key=[R,a,h].join('|');if(cacheKey===key)return cached;
  const L=layout(params),radial=v=>L.restore(L.shorten(R)*v);
  const b=t=>a-h*Math.cos(t),w=t=>h*Math.sin(t),th=u=>(u-.5)*Math.PI;
  const rim=(u,v)=>{const t=th(u),be=(v-.5)*Math.PI;return [R+b(t)*Math.cos(be),b(t)*Math.sin(be),w(t)];};
  const face=(sign,u,v)=>[radial(v),sign*b(th(u)),w(th(u))];
  const ring=(u,v)=>{const t=th(u),ph=v*Math.PI*2,r=R+b(t);return [r*Math.cos(ph),r*Math.sin(ph),w(t)];};
  function grid(fn,nu,nv,dst,color,patch,uv){for(let i=0;i<nu;i++)for(let j=0;j<nv;j++){const coords=[[i/nu,j/nv],[(i+1)/nu,j/nv],[(i+1)/nu,(j+1)/nv],[i/nu,(j+1)/nv]],p=coords.map(c=>fn(...c));p.color=typeof color==='function'?color((i+.5)/nu,(j+.5)/nv):color;p.patch=patch;if(uv)p.uv=coords.map(c=>uv(...c));dst.push(p);}}
  const left=[],right=[];grid(rim,24,12,left,(u,v)=>faceColor((1-Math.sin((v-.5)*Math.PI))/2),'throat',(u,v)=>[.5-v*.25,u]);grid((u,v)=>face(1,u,v),24,8,left,faceBlue,'throat',(u,v)=>[(1+radial(v)/R)/8,u]);grid((u,v)=>face(-1,u,v),24,8,left,faceYellow,'throat',(u,v)=>[.5+(1-radial(v)/R)/8,u]);grid(ring,24,28,right,[78,180,213]);
  for(const layer of [-1,1]){
    for(const sign of [-1,1])grid((u,v)=>[radial(u),sign*(a+v*L.extension),layer*h],12,3,left,sign>0?faceBlue:faceYellow,layer<0?'a':'b',(u,v)=>[sign>0?(1+radial(u)/R)/8:.5+(1-radial(u)/R)/8,v]);
    grid((u,v)=>{const angle=(u-.5)*Math.PI,r=a+v*L.extension;return [R+r*Math.cos(angle),r*Math.sin(angle),layer*h];},16,3,left,u=>faceColor((1-Math.sin((u-.5)*Math.PI))/2),layer<0?'a':'b',(u,v)=>[.5-u*.25,v]);
  }
  const opposite=left.map(poly=>{const p=poly.map(oppositePoint);p.color=poly.color;p.patch=poly.patch;p.uv=poly.uv.map(([u,v])=>[1.25-u,v]);p.opposite=true;return p;});
  cached={left,right,full:[...left,...opposite]};cacheKey=key;return cached;
}
// Use the same central four-direction as the renderer, including aberration.
function centerRay(camera,rayMix){
  if(!camera.E||!camera.U)return null;
  const U=camera.U,E=camera.E[2];let k=E.map((x,i)=>x-U[i]);
  if(U[0]>32&&camera._restDirections){
    const u=U.slice(1),speed=norm(u),axis=mul(u,1/speed),n=unit(camera._restDirections()[2]);
    const small=1/(U[0]+speed),oneMinusCos=.5*dot(sub(n,axis),sub(n,axis));
    k=[-small-speed*oneMinusCos,...add(sub(n,mul(axis,dot(n,axis))),mul(axis,small-U[0]*oneMinusCos))];
  }
  return k.map((x,i)=>x+clamp(rayMix)*U[i]);
}
function radialDirection(q,v){const r=Math.hypot(q[0],q[1]);return r>1e-12?(q[0]*v[0]+q[1]*v[1])/r:Math.hypot(v[0],v[1]);}
function marker(camera,g,selection='nearest',rayMix=0){const p=g,R=p.R,a=p.a,h=p.h,st=camera.state;let left,right,opacity=1,direction=null;
  const ray=centerRay(camera,rayMix);
  const fixed=Number.isInteger(selection)&&selection>=0&&selection<g.mouths.length/2;
  let pair=fixed?selection:(st.pair||0);
  if(st.chart===0){
    const local=g.mouths.map((m,i)=>g.localPoint(i,st.q,camera.coordinateTime));
    // Compare centers on the same exterior time slice, using its Euclidean
    // metric. Neither a portal shortcut nor a mouth's boosted rest distance
    // participates in choosing the pair.
    const dist=g.mouths.map((m,i)=>m.center?norm(sub(st.q,add(m.center,mul(m.velocity||[0,0,0],camera.coordinateTime||0)))):norm(local[i]));
    const candidates=dist.map((d,i)=>({d,i})).filter(x=>!fixed||Math.floor(x.i/2)===pair).sort((a,b)=>a.d-b.d);
    const {d,i}=candidates[0],q=local[i],side=i%2;pair=Math.floor(i/2);left=[Math.hypot(q[0],q[1]),q[2],side?h:-h];right=[q[0],q[1],side?h:-h];
    // Fade out on the old sheet before the nearest-mouth identity changes,
    // then fade in on the new sheet. Purely positional: deterministic on seek.
    const rival=candidates[1].d;opacity=M.ease(clamp(Math.abs(d-rival)/Math.max(.12*(d+rival),1e-9)));
    if(ray){const v=unit(g.localFour(i,ray).slice(1));direction=[radialDirection(q,v),v[2],0];}
  }
  else if(st.chart===1||st.chart===2){const [x,y,s]=st.q,b=a-h*Math.cos(s/h),w=h*Math.sin(s/h);left=[Math.hypot(x,y),(st.chart===1?1:-1)*b,w];right=[x,y,w];
    if(ray){const v=unit(ray.slice(1));direction=[radialDirection(st.q,v),(st.chart===1?1:-1)*Math.sin(s/h)*v[2],Math.cos(s/h)*v[2]];}
  }
  else{const [s,be,ph]=g.canonical(st).q,b=a-h*Math.cos(s/h),w=h*Math.sin(s/h),r=R+b*Math.cos(be);left=[r,b*Math.sin(be),w];right=[r*Math.cos(ph),r*Math.sin(ph),w];
    if(ray){let v=ray.slice(1);
      if(st.chart>=12)v=g.fromDev(st,v,[]).dir;
      else if(st.chart>=4&&st.chart<8)v=g.fromPatch(st,v,[]).dir;
      v=unit(v);const ds=Math.sin(s/h)*v[0],db=Math.sign(b)*v[1];
      direction=[ds*Math.cos(be)-db*Math.sin(be),ds*Math.sin(be)+db*Math.cos(be),Math.cos(s/h)*v[0]];
    }
  }
  if(st.chart!==0&&fixed&&pair!==(st.pair||0))opacity=0;
  // Choose the embedding's transverse orientation so the yellow/front side
  // faces the default diagram camera; +mouth normal and chart 1 share it.
  left[1]=-left[1];if(direction)direction[1]=-direction[1];
  return {left,right,opacity,pair,direction};
}
function state(spec,t,actual,params){const keys=spec?.keys,defaults={expand:0,angles:[0,0,0],eye:[3,-6,3.2],zoom:1,marker:actual.left,focusRadius:Math.max(params.a,params.h)*.7};
  const s={};for(const [key,fallback] of Object.entries(defaults))s[key]=M.value(keys,t,key,fallback);
  s.params={...params};for(const key of ['R','a','h'])s.params[key]=M.value(keys,t,key,params[key]);
  s.unfold=M.value(keys,t,'unfold',spec?.fullSurface?clamp(s.expand):0);
  s.target=M.value(keys,t,'target',layout(s.params,s.unfold).target);
  s.surfaceStyle=spec?.surfaceStyle||'original';s.annotations=spec?.annotations||[];s.visible=spec?.visible!==false;s.rect=M.value(keys,t,'rect',spec?.rect||[.046,.055,.18,.30]);
  s.animatedRect=!!keys?.some(k=>k.rect!==undefined);s.freezeBackground=spec?.freezeBackground!==false;
  s.dim=keys?.some(k=>k.dim!==undefined)?M.value(keys,t,'dim',spec?.dimBackground===false?0:.74*clamp(s.expand)):spec?.dimBackground===false?0:undefined;
  const independent=keys?.some(k=>k.marker!==undefined);
  s.markerOpacity=independent?1:(actual.opacity??1);
  s.markerDirection=independent?null:(actual.direction||null);
  return s;
}
function project(polys,rect,opts){const B=M.basis(M.quat(opts.angles||[0,0,0])),rotate=p=>[0,1,2].map(i=>dot([B[0][i],B[1][i],B[2][i]],p));
  const eye=unit(opts.eye||[3,-6,3]),right=unit(cross(Math.abs(eye[2])>.995?[0,1,0]:[0,0,1],eye)),up=unit(cross(eye,right));
  const warp=opts.warp||(p=>p),raw=p=>{p=rotate(warp(p));return [dot(p,right),dot(p,up),dot(p,eye)];};
  // A rotation-invariant scale avoids breathing while orbiting the diagram.
  const radius=Math.max(...polys.flat().map(p=>norm(sub(warp(p),warp(opts.target||[0,0,0])))),.01);
  const scale=Math.min(rect.w,rect.h)*.45/radius*(opts.zoom||1),target=raw(opts.target||[0,0,0]);
  const P=p=>{const q=raw(p);return [rect.x+rect.w/2+(q[0]-target[0])*scale,rect.y+rect.h/2-(q[1]-target[1])*scale,q[2]];};
  P.scale=scale;return P;
}
// Clip in projected 3D, not by a face's average depth. A sloping face can
// intersect the marker's depth plane inside the marker itself.
function clipDepth(points,depth){
  const out=[];for(let i=0;i<points.length;i++){
    const a=points[i],b=points[(i+1)%points.length],inside=a[2]>depth,next=b[2]>depth;
    if(inside)out.push(a);
    if(inside!==next)out.push(mix(a,b,(depth-a[2])/(b[2]-a[2])));
  }return out;
}
function projectedPath(ctx,points,depth=-Infinity,closed=false){
  ctx.beginPath();for(let i=0;i<points.length-(closed?0:1);i++){
    let a=points[i],b=points[(i+1)%points.length];if(a[2]<=depth&&b[2]<=depth)continue;
    if(a[2]<=depth)a=mix(a,b,(depth-a[2])/(b[2]-a[2]));
    else if(b[2]<=depth)b=mix(a,b,(depth-a[2])/(b[2]-a[2]));
    ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);
  }
}
function sheetLabels(params){
  const L=layout(params),x=L.restore(L.shorten(params.R)*.76),y=-params.a-L.extension*.6;
  return [{text:'A',point:[x,y,-params.h]},{text:'B',point:[x,y,params.h]}];
}
function drawSheetLabels(ctx,P,opts,rect){
  const font=Math.max(11,Math.min(22,Math.min(rect.w,rect.h)*.055));
  const labels=sheetLabels(opts.params).map(label=>({...label,anchor:P(label.point)}));
  const close=Math.hypot(...sub(labels[0].anchor,labels[1].anchor).slice(0,2))<font*1.3;
  ctx.save();ctx.font='600 '+font+'px system-ui, sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.lineJoin='round';
  labels.forEach((label,i)=>{
    const [x,y]=label.anchor,tx=x+(close?(i?1:-1)*font*.7:0);
    if(close){ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(tx,y);ctx.strokeStyle='rgba(240,245,250,.8)';ctx.lineWidth=1;ctx.stroke();}
    // These are diagram annotations anchored to each sheet. Keep the lettering
    // readable through the translucent explanatory mesh, like a figure label.
    ctx.strokeStyle='rgba(10,20,28,.95)';ctx.lineWidth=3;ctx.strokeText(label.text,tx,y);
    ctx.fillStyle='#fff5d5';ctx.fillText(label.text,tx,y);
  });ctx.restore();
}
function drawDirection(ctx,items,P,opts,point,q,rect,markerRadius,alpha){
  const v=opts.markerDirection;if(!v||!v.every(Number.isFinite))return;
  // Evaluate the shortening map at the displayed point. Do not differentiate
  // the exterior clamp: an outward-looking distant camera still has a bearing.
  const eps=1e-5*Math.max(opts.params.R,opts.params.a,opts.params.h),tip=P(add(point,mul(v,eps))),d=mul(sub(tip,q),1/eps);
  const screenLength=Math.hypot(d[0],d[1]),projectedLength=Math.hypot(d[0],d[1],d[2]*P.scale);
  const strength=clamp(norm(v)*screenLength/(projectedLength||1));
  const length=clamp(Math.min(rect.w,rect.h)*.09,18,52)*strength;
  if(length<=markerRadius+3)return;
  const fade=M.ease(clamp((length-markerRadius-3)/5)),dx=d[0]/screenLength,dy=d[1]/screenLength;
  const start=[q[0]+dx*(markerRadius+2),q[1]+dy*(markerRadius+2)],end=[q[0]+dx*length,q[1]+dy*length];
  const head=Math.min(7,length*.28),wing=head*.55;
  const points=[start,end,[end[0]-dx*head-dy*wing,end[1]-dy*head+dx*wing],[end[0]-dx*head+dy*wing,end[1]-dy*head-dx*wing]];
  const x0=Math.floor(Math.min(...points.map(p=>p[0]))-3),y0=Math.floor(Math.min(...points.map(p=>p[1]))-3);
  const x1=Math.ceil(Math.max(...points.map(p=>p[0]))+3),y1=Math.ceil(Math.max(...points.map(p=>p[1]))+3);
  arrowLayer=arrowLayer||document.createElement('canvas');
  if(arrowLayer.width!==x1-x0||arrowLayer.height!==y1-y0){arrowLayer.width=x1-x0;arrowLayer.height=y1-y0;}
  const a=arrowLayer.getContext('2d');a.clearRect(0,0,arrowLayer.width,arrowLayer.height);a.save();a.translate(-x0,-y0);
  a.lineCap='round';a.lineJoin='round';a.beginPath();a.moveTo(...start);a.lineTo(...end);a.moveTo(...points[2]);a.lineTo(...end);a.lineTo(...points[3]);
  a.strokeStyle='#13232e';a.lineWidth=4;a.stroke();a.strokeStyle='#fff498';a.lineWidth=2;a.stroke();
  // The arrow's depth changes along its projected tangent. Mask against that
  // plane, not the dot's constant depth, so it can pass behind either sheet.
  const slope=d[2]/screenLength,depth=q[2]+1e-7*Math.max(1,opts.params.R,opts.params.a,opts.params.h);
  const flatten=p=>[p[0],p[1],p[2]-slope*((p[0]-q[0])*dx+(p[1]-q[1])*dy)];
  const flatP=p=>flatten(P(p));a.globalCompositeOperation='destination-out';
  for(const item of items){
    if(item.maxX<x0||item.minX>x1||item.maxY<y0||item.minY>y1)continue;
    const p=item.p.map(flatten);if(p.every(v=>v[2]<=depth))continue;
    a.beginPath();for(const indices of [[0,1,2],[0,2,3]]){
      const face=clipDepth(indices.map(i=>p[i]),depth);if(face.length<3)continue;
      face.forEach((v,i)=>i?a.lineTo(v[0],v[1]):a.moveTo(v[0],v[1]));a.closePath();
    }
    a.globalAlpha=item.fade;a.fillStyle=item.fill;a.fill();projectedPath(a,p,depth,true);a.strokeStyle=item.stroke;a.lineWidth=.55;a.stroke();
  }
  a.globalAlpha=1;
  if(opts.warp){drawExteriorEdges(a,flatP,opts,depth);drawSingularLines(a,flatP,opts,depth);}
  if(opts.cut)drawBreak(a,flatP,opts,depth);
  a.restore();ctx.save();ctx.globalAlpha=alpha*fade;ctx.drawImage(arrowLayer,x0,y0);ctx.restore();
}
function panel(ctx,polys,rect,opts,point,alpha=1){if(alpha<=0)return null;
  const key=JSON.stringify([rect,opts.params,opts.angles,opts.eye,opts.target,opts.zoom,opts.expand,opts.unfold,opts.surfaceStyle]);
  if(panelCache?.key!==key){
    const P=project(polys,rect,opts),light=unit([-.4,-.5,1]);
    const items=polys.map(world=>{const p=world.map(P),normal=unit(cross(sub(world[1],world[0]),sub(world[3],world[0]))),shade=.60+.40*Math.abs(dot(normal,light));
      const path=new Path2D();p.forEach((v,i)=>i?path.lineTo(v[0],v[1]):path.moveTo(v[0],v[1]));path.closePath();
      return {world,p,path,depth:p.reduce((s,v)=>s+v[2],0)/4,center:mul(world.reduce(add,[0,0,0]),.25),
        minX:Math.min(...p.map(v=>v[0])),maxX:Math.max(...p.map(v=>v[0])),minY:Math.min(...p.map(v=>v[1])),maxY:Math.max(...p.map(v=>v[1])),maxZ:Math.max(...p.map(v=>v[2])),
        opacity:.34,fade:world.opposite?opts.unfold:1,fill:'rgba('+(world.color||[78,180,213]).map(x=>Math.round(x*shade)).join(',')+',.34)',stroke:'rgba(158,188,224,.48)'};
    }).sort((a,b)=>a.depth-b.depth);
    P.items=items;P.params=opts.params;P.unfold=opts.unfold;panelCache={key,P,items};
  }
  const {P,items}=panelCache;ctx.save();ctx.globalAlpha=alpha;ctx.beginPath();ctx.rect(rect.x,rect.y,rect.w,rect.h);ctx.clip();
  // The dark backing belongs to the animated panel, not its final bounds.
  // Keep the corner inset translucent and deepen it continuously on expansion.
  ctx.fillStyle='rgba(0,0,0,'+mix(.34,.94,clamp(opts.expand||0))+')';ctx.fillRect(rect.x,rect.y,rect.w,rect.h);
  const radius=Math.max(opts.focusRadius||1,.001);
  for(const q of items){
    if(opts.surfaceStyle==='focus'){
      const distance=norm(sub(q.center,point)),opacity=1-M.ease(clamp((distance-radius*.3)/(radius*1.8)));
      q.opacity=opacity;q.fill='rgba(255,255,255,'+opacity+')';q.stroke='rgba(0,0,0,.8)';
    }
    ctx.globalAlpha=alpha*q.fade;ctx.fillStyle=q.fill;ctx.fill(q.path);ctx.strokeStyle=q.stroke;ctx.lineWidth=.55;ctx.stroke(q.path);
  }
  ctx.globalAlpha=alpha;
  if(opts.warp){drawExteriorEdges(ctx,P,opts);drawSingularLines(ctx,P,opts);}
  if(opts.cut)drawBreak(ctx,P,opts);
  if(opts.warp)drawSheetLabels(ctx,P,opts,rect);
  const q=P(point);if(!opts.warp){q[0]=clamp(q[0],rect.x+6,rect.x+rect.w-6);q[1]=clamp(q[1],rect.y+6,rect.y+rect.h-6);}ctx.fillStyle='#fff498';ctx.strokeStyle='#13232e';ctx.lineWidth=1.2;
  const markerRadius=Math.max(3,Math.min(rect.w,rect.h)*.012);
  const onSheet=opts.warp&&Math.abs(Math.abs(point[2])-opts.params.h)<1e-7*Math.max(opts.params.R,opts.params.a,opts.params.h);
  const markerOpacity=clamp(opts.markerOpacity??1);
  if(markerOpacity>0){
  drawDirection(ctx,items,P,opts,point,q,rect,markerRadius,alpha*markerOpacity);
  const surfaceCtx=ctx,extent=markerRadius+3,ox=Math.floor(q[0]-extent),oy=Math.floor(q[1]-extent),size=Math.ceil(2*extent+2);
  markerLayer=markerLayer||document.createElement('canvas');if(markerLayer.width!==size||markerLayer.height!==size){markerLayer.width=size;markerLayer.height=size;}
  ctx=markerLayer.getContext('2d');ctx.clearRect(0,0,size,size);ctx.save();ctx.translate(-ox,-oy);ctx.fillStyle='#fff498';ctx.strokeStyle='#13232e';ctx.lineWidth=1.2;
  if(onSheet){ctx.beginPath();ctx.arc(q[0],q[1],markerRadius+1.5,0,Math.PI*2);ctx.fillStyle=point[1]<=0?'#ff8509':'#0675ff';ctx.fill();ctx.fillStyle='#fff498';}
  ctx.beginPath();ctx.arc(q[0],q[1],markerRadius,0,Math.PI*2);ctx.fill();ctx.stroke();
  // Mask the isolated marker by foreground opacity, then fade the whole marker.
  // Fading must never repaint/darken the underlying surface or leave a ghost.
  ctx.globalCompositeOperation='destination-out';
  const markerExtent=markerRadius+(onSheet?1.5:.6),depth=q[2]+1e-7*Math.max(1,...(opts.params?Object.values(opts.params):[1]));
  ctx.save();ctx.beginPath();ctx.arc(q[0],q[1],markerExtent,0,Math.PI*2);ctx.clip();
  for(const item of items){
    if(item.maxZ<=depth||item.maxX<q[0]-markerExtent||item.minX>q[0]+markerExtent||item.maxY<q[1]-markerExtent||item.minY>q[1]+markerExtent)continue;
    // Triangulation gives an unambiguous local depth for mildly nonplanar quads.
    ctx.beginPath();for(const indices of [[0,1,2],[0,2,3]]){
      const face=clipDepth(indices.map(i=>item.p[i]),depth);if(face.length<3)continue;
      face.forEach((p,i)=>i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]));ctx.closePath();
    }
    ctx.globalAlpha=item.fade;ctx.fillStyle=item.fill;ctx.fill();
    projectedPath(ctx,item.p,depth,true);ctx.strokeStyle=item.stroke;ctx.lineWidth=.55;ctx.stroke();
  }
  ctx.globalAlpha=1;
  if(opts.warp){drawExteriorEdges(ctx,P,opts,depth);drawSingularLines(ctx,P,opts,depth);}
  if(opts.cut)drawBreak(ctx,P,opts,depth);
  ctx.restore();
  ctx.restore();ctx=surfaceCtx;ctx.save();ctx.globalAlpha=alpha*markerOpacity;ctx.drawImage(markerLayer,ox,oy);ctx.restore();
  }
  ctx.restore();ctx.save();ctx.globalAlpha=alpha;ctx.strokeStyle='rgba(185,195,201,.6)';ctx.lineWidth=1;ctx.strokeRect(rect.x+.5,rect.y+.5,rect.w-1,rect.h-1);ctx.restore();return P;
}
function singularLines({R,a,h}){
  const lines=[];
  if(h>=a){
    const z=Math.sqrt(Math.max(0,h*h-a*a));
    for(const sign of z===0?[1]:[-1,1])lines.push({color:'#ffe177',points:[[0,0,sign*z],[R,0,sign*z]]});
  }
  if(h>=R+a){
    const limit=Math.acos((R+a)/h);
    for(const sign of [-1,1])lines.push({color:'#ff8ac9',points:Array.from({length:97},(_,i)=>{
      const t=-limit+2*limit*i/96,b=a-h*Math.cos(t);
      return [0,sign*Math.sqrt(Math.max(0,b*b-R*R)),h*Math.sin(t)];
    })});
  }
  return lines;
}
function drawSingularLines(ctx,P,opts,depth=-Infinity){
  for(const line of singularLines(opts.params)){
    projectedPath(ctx,line.points.map(P),depth);
    ctx.strokeStyle='#14202c';ctx.lineWidth=3;ctx.stroke();
    ctx.strokeStyle=line.color;ctx.lineWidth=1.35;ctx.stroke();
  }
  if(opts.unfold>0){ctx.save();ctx.globalAlpha*=opts.unfold;drawSingularLines(ctx,p=>P(oppositePoint(p)),{...opts,unfold:0},depth);ctx.restore();}
}
function drawExteriorEdges(ctx,P,opts,depth=-Infinity){
  const {R,a,h}=opts.params,r=a+layout(opts.params).extension;
  for(const layer of [-1,1]){
    const points=[[0,-r,layer*h],...Array.from({length:33},(_,i)=>{const angle=-Math.PI/2+i*Math.PI/32;return [R+r*Math.cos(angle),r*Math.sin(angle),layer*h];}),[0,r,layer*h]];
    const projected=points.map(P);ctx.lineWidth=1.2;
    for(let i=1;i<points.length;i++){
      projectedPath(ctx,[projected[i-1],projected[i]],depth);
      const blend=.5-(points[i-1][1]+points[i][1])/(4*r);
      ctx.strokeStyle=opts.surfaceStyle==='focus'?'rgba(0,0,0,.8)':'rgba('+faceColor(blend).map(Math.round).join(',')+',.67)';ctx.stroke();
    }
  }
  if(opts.unfold>0){ctx.save();ctx.globalAlpha*=opts.unfold;drawExteriorEdges(ctx,p=>P(oppositePoint(p)),{...opts,unfold:0},depth);ctx.restore();}
}
function drawBreak(ctx,P,opts,depth=-Infinity){
  const {lo,hi}=opts,{a,h}=opts.params,mid=(lo+hi)/2,extension=layout(opts.params).extension;
  for(const sign of [-1,1]){
    const points=[];
    // One continuous cut across the lower exterior plane, curved sheet and
    // upper exterior plane. Matching phases join the teeth at both seams.
    for(let i=0;i<=160;i++){
      let y,z,phase;
      if(i<32){const u=i/32;y=sign*(a+extension*(1-u));z=-h;phase=-4+4*u;}
      else if(i<=128){const u=(i-32)/96,theta=(u-.5)*Math.PI;y=sign*(a-h*Math.cos(theta));z=h*Math.sin(theta);phase=u*12;}
      else{const u=(i-128)/32;y=sign*(a+extension*u);z=h;phase=12+4*u;}
      const zig=1-4*Math.abs(phase-Math.floor(phase)-.5),p=P([mid+.21*(hi-lo)*zig,y,z]);
      points.push(p);
    }
    projectedPath(ctx,points,depth);
    ctx.strokeStyle='#14202c';ctx.lineWidth=3.5;ctx.stroke();ctx.strokeStyle='#ffe177';ctx.lineWidth=1;ctx.stroke();
  }
  if(opts.unfold>0){ctx.save();ctx.globalAlpha*=opts.unfold;drawBreak(ctx,p=>P(oppositePoint(p)),{...opts,unfold:0},depth);ctx.restore();}
}
function triangleHit(p,a,b,c){const d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);if(Math.abs(d)<1e-10)return null;
  const u=((b[1]-c[1])*(p[0]-c[0])+(c[0]-b[0])*(p[1]-c[1]))/d,v=((c[1]-a[1])*(p[0]-c[0])+(a[0]-c[0])*(p[1]-c[1]))/d,w=1-u-v;
  return Math.min(u,v,w)>=-1e-7?[u,v,w]:null;
}
function hitFaces(P,x,y,visit){for(const item of P.items||[]){if(item.fade<.01||x<item.minX||x>item.maxX||y<item.minY||y>item.maxY)continue;
  for(const ids of [[0,1,2],[0,2,3]]){const weights=triangleHit([x,y],...ids.map(i=>item.p[i]));if(!weights)continue;visit(item,ids,weights,weights.reduce((s,w,i)=>s+w*item.p[ids[i]][2],0));break;}
}}
function surfaceVisibility(P,p){let alpha=p.opposite?(P.unfold||0):1;const eps=.004*Math.max(P.params.a,P.params.h);
  hitFaces(P,p[0],p[1],(item,ids,weights,depth)=>{if(depth>p[2]+eps)alpha*=1-item.opacity*item.fade;});return alpha;
}
function annotationPoints(a,params){if(a.space!=='surface'||a.coordinates!=='uv')return a.points;
  const points=[];for(let i=1;i<a.points.length;i++){const p=a.points[i-1],q=a.points[i],count=Math.max(1,Math.ceil(Math.max(Math.abs(q[0]-p[0])*256,Math.abs(q[1]-p[1])*96)));
    for(let j=0;j<count;j++)points.push(surfacePoint(a.patch,mix(p,q,j/count),params));
  }points.push(surfacePoint(a.patch,a.points.at(-1),params));return points;
}
function annotation(ctx,a,t,rect,P){const start=a.start??0,end=a.end??Infinity;if(t<start||t>end)return;const fraction=a.drawDuration>0?clamp((t-start)/a.drawDuration):1;
  const surface=a.space==='surface',world=annotationPoints(a,P.params),pts=world.map(p=>surface?P(p):[rect.x+p[0]*rect.w,rect.y+p[1]*rect.h]);
  // Surface drawing progress uses embedded arc length, independent of the view.
  const metric=surface?world:pts,lengths=metric.slice(1).map((p,i)=>norm(sub(p,metric[i]))),total=lengths.reduce((s,x)=>s+x,0);let left=total*fraction;
  ctx.save();ctx.beginPath();ctx.rect(rect.x,rect.y,rect.w,rect.h);ctx.clip();ctx.strokeStyle=a.color||'#ff913f';ctx.lineWidth=(a.width||2)*Math.max(.6,rect.w/1100);ctx.lineCap='round';ctx.lineJoin='round';
  if(!surface){ctx.beginPath();ctx.moveTo(...pts[0].slice(0,2));}
  for(let i=0;i<lengths.length&&left>0;i++){const f=Math.min(1,left/Math.max(lengths[i],1e-12)),p=mix(pts[i],pts[i+1],f);
    if(surface){const n=Math.max(1,Math.ceil(Math.hypot(p[0]-pts[i][0],p[1]-pts[i][1])/3));for(let j=0;j<n;j++){
      const from=mix(pts[i],p,j/n),to=mix(pts[i],p,(j+1)/n),mid=mix(from,to,.5);mid.opposite=world[i].opposite;
      ctx.globalAlpha=surfaceVisibility(P,mid);if(ctx.globalAlpha<.005)continue;ctx.beginPath();ctx.moveTo(from[0],from[1]);ctx.lineTo(to[0],to[1]);ctx.stroke();
    }}else ctx.lineTo(p[0],p[1]);left-=lengths[i];
  }if(!surface)ctx.stroke();ctx.restore();
}
function draw(ctx,W,H,s,actual,t){if(!s.visible)return null;const expand=clamp(s.expand),[x,y,w,h]=s.rect;
  const miniature={x:x*W,y:y*H,w:w*W,h:h*H};
  const full={x:W*.035,y:H*.045,w:W*.93,h:H*.91},rect={};for(const k of ['x','y','w','h'])rect[k]=s.animatedRect?miniature[k]:mix(miniature[k],full[k],expand);
  const dim=clamp(s.dim??(.74*expand));if(dim>0){ctx.fillStyle='rgba(0,0,0,'+dim+')';ctx.fillRect(0,0,W,H);}
  const unfold=clamp(s.unfold||0),mesh=surfaces(s.params),L=layout(s.params,unfold),P=panel(ctx,unfold>0?mesh.full:mesh.left,rect,{...s,unfold,warp:L.warp,cut:L.cut,lo:L.lo,hi:L.hi},boundMarker(s.marker,s.params,unfold));
  for(const a of s.annotations)annotation(ctx,a,t,rect,P);return {rect,P};
}
root.PortalDiagram={surfaces,marker,state,draw,project,layout,boundMarker,singularLines,sheetLabels,surfacePoint,annotationPoints,surfaceVisibility};
if(typeof module!=='undefined')module.exports=root.PortalDiagram;
})(typeof globalThis!=='undefined'?globalThis:window);
