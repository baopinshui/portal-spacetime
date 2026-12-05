// Conservative FIRST-segment coverage: all recorded exterior material plus all
// mouths. Including mouths retains every possible reflected/transmitted view.
// Unbounded trajectories and moving observers deliberately use the full view.
let materialPass=false;
function materialCover(view){
 const d=elasticState.dataset,size=view?.size||[canvas.width,canvas.height],full=[0,0,...size];
 if(!d)return null;
 if(camera.state.chart!==0||Math.hypot(...camera.U.slice(1))>1e-12)return full;
 const boxes=[];
 if(d.coverBounds)boxes.push(...d.coverBounds);
 else if(d.timeTree){
  const tree=d.timeTree,n=d.timeNodes,T=camera.coordinateTime/lightC(),ratio=(1-PortalStudioCore.rayVisual(settings.rayMix??settings.rayMode).blend)/lightC(),eye=camera.state.q;
  for(let ch=0;ch<2;ch++){
   let node=0;while(node<n){
    const off=(ch*n+node)*12,lo=tree.subarray(off,off+4),hi=tree.subarray(off+4,off+8),skip=Math.round(tree[off+10]);
    if(lo[0]>hi[0]){node=skip;continue;}
    let near2=0,far2=0;for(let j=0;j<3;j++){near2+=Math.max(lo[j]-eye[j],0,eye[j]-hi[j])**2;far2+=Math.max((lo[j]-eye[j])**2,(hi[j]-eye[j])**2);}
    if(T-ratio*Math.sqrt(near2)<lo[3]-2e-5||T-ratio*Math.sqrt(far2)>hi[3]+2e-5){node=skip;continue;}
    // Each short time-block owns one spatial tree. Descend only the temporal
    // hierarchy here; spatial material intersection remains on the GPU.
    if(skip-node>(d.currentNodes||d.meta.nodes)+1){node++;continue;}
    boxes.push([Array.from(lo.subarray(0,3)),Array.from(hi.subarray(0,3))]);node=skip;
   }
  }
 }
 else return full;
 const info=ProperPortal.setup(geometry),r=params.R+params.a;
 for(let i=0;i<geometry.mouths.length;i++){
  const m=geometry.mouths[i],tr=info.tracks[i];
  if(tr.active){
   if(!tr.loop||Math.hypot(...tr.drift)>1e-12)return full;
   const b=tr.materialCoverBounds??=unitsMouthBounds(tr);boxes.push([b.lo.slice(1),b.hi.slice(1)]);
  }else{
   if(Math.hypot(...(m.velocity||[0,0,0]))>0)return full;
   boxes.push([m.center.map(x=>x-r),m.center.map(x=>x+r)]);
  }
 }
 const basis=camera._restDirections(),eye=camera.state.q,tan=Math.tan(settings.fov*Math.PI/360),[w,h]=size;
 let x0=w,y0=h,x1=0,y1=0;
 for(const [lo,hi] of boxes){
  if(lo.some((x,j)=>x>hi[j]))continue;
  let near=Infinity,far=-Infinity,left=Infinity,right=-Infinity,bottom=Infinity,top=-Infinity;
  for(let i=0;i<8;i++){
   const p=lo.map((x,j)=>(i&(1<<j)?hi[j]:x)-eye[j]),v=basis.map(b=>b.reduce((s,x,j)=>s+x*p[j],0));
   near=Math.min(near,v[2]);far=Math.max(far,v[2]);
   const x=w*(.5+v[0]/(2*tan*v[2])),y=h*.5+w*v[1]/(2*tan*v[2]);
   left=Math.min(left,x);right=Math.max(right,x);bottom=Math.min(bottom,y);top=Math.max(top,y);
  }
  if(far<=0)continue;if(near<=1e-7)return full;
  if(right<0||left>w||top<0||bottom>h)continue;
  x0=Math.min(x0,Math.max(0,Math.floor(left-2)));x1=Math.max(x1,Math.min(w,Math.ceil(right+2)));
  y0=Math.min(y0,Math.max(0,Math.floor(bottom-2)));y1=Math.max(y1,Math.min(h,Math.ceil(top+2)));
 }
 return x1>x0&&y1>y0?[x0,y0,x1-x0,y1-y0]:null;
}
function materialDraw(view){
 materialPass=false;
 if(!elasticState.dataset){diagnostics.materialCoverage=0;if(!drawProperMapped(view))drawPass(properProgram,properLocations,view);return;}
 const rect=materialCover(view),size=view?.size||[canvas.width,canvas.height],origin=view?.origin||[0,0];
 diagnostics.materialCoverage=rect?rect[2]*rect[3]/(size[0]*size[1]):0;
 if(!rect){drawPass(properPrograms.finite.program,properPrograms.finite.locations,view);return;}
 const [x,y,w,h]=rect,[W,H]=size;
 currentMaterialTiles=materialTileLists(elasticState.dataset,view);
 const ordinary=[[0,0,W,y],[0,y+h,W,H-y-h],[0,y,x,h],[x+w,y,W-x-w,h]].filter(r=>r[2]>0&&r[3]>0);
 const scissor=gl.isEnabled(gl.SCISSOR_TEST),box=gl.getParameter(gl.SCISSOR_BOX);
 let draws=0;
 function region(r){
  const left=Math.max(origin[0]+r[0],scissor?box[0]:-Infinity),bottom=Math.max(origin[1]+r[1],scissor?box[1]:-Infinity);
  const right=Math.min(origin[0]+r[0]+r[2],scissor?box[0]+box[2]:Infinity),top=Math.min(origin[1]+r[1]+r[3],scissor?box[1]+box[3]:Infinity);
  if(right<=left||top<=bottom)return;
  gl.enable(gl.SCISSOR_TEST);gl.scissor(left,bottom,right-left,top-bottom);gl.drawArrays(gl.TRIANGLES,0,3);draws++;
 }
 try{
  if(ordinary.length)drawPass(properPrograms.finite.program,properPrograms.finite.locations,view,()=>{for(const r of ordinary)region(r);});
  // These are screen tiles, not integration subdivisions. Empty screen bands
  // make one ordinary draw; material work never expands to the whole screen.
  materialPass=true;
  const atlas=elasticState.dataset.meta.schema==='portal-material-atlas-1'&&!geometry.proper?.moving&&geometry.mouths.every(m=>!m.velocity?.some(v=>v!==0));
  const tracer=atlas?properPrograms.atlas:properPrograms.solid,direct=atlas?properPrograms.atlasExterior:properPrograms.exterior;
  const covered=()=>{for(let j=y;j<y+h;j+=256)for(let i=x;i<x+w;i+=256)region([i,j,Math.min(256,x+w-i),Math.min(256,y+h-j)]);};
  // We own stencil only on the normal display framebuffer, outside any
  // enclosing stencil operation. Recording/inset targets keep the same BVH.
  const exterior=camera.state.chart===0&&settings.debug===0&&(!atlas||currentMaterialTiles)&&!view&&properTransferSupported()&&!gl.isEnabled(gl.STENCIL_TEST);
  if(exterior){
   const clear=gl.getParameter(gl.STENCIL_CLEAR_VALUE),mask=gl.getParameter(gl.STENCIL_WRITEMASK),backMask=gl.getParameter(gl.STENCIL_BACK_WRITEMASK);
   try{
    gl.enable(gl.SCISSOR_TEST);gl.scissor(x,y,w,h);gl.enable(gl.STENCIL_TEST);gl.stencilMask(1);gl.clearStencil(0);gl.clear(gl.STENCIL_BUFFER_BIT);
    gl.stencilFunc(gl.ALWAYS,1,1);gl.stencilOp(gl.KEEP,gl.KEEP,gl.REPLACE);
    drawPass(direct.program,direct.locations,view,covered);
    gl.stencilMask(0);gl.stencilFunc(gl.EQUAL,0,1);gl.stencilOp(gl.KEEP,gl.KEEP,gl.KEEP);
    drawPass(tracer.program,tracer.locations,view,()=>{if(atlas)uniform('uAtlasContinuation','uniform1i',1);try{covered();}finally{if(atlas)uniform('uAtlasContinuation','uniform1i',0);}});
   }finally{gl.disable(gl.STENCIL_TEST);gl.clearStencil(clear);gl.stencilMaskSeparate(gl.FRONT,mask);gl.stencilMaskSeparate(gl.BACK,backMask);}
  }else drawPass(tracer.program,tracer.locations,view,covered);
  diagnostics.materialDrawCalls=draws;
 }finally{materialPass=false;currentMaterialTiles=null;gl.scissor(...box);if(scissor)gl.enable(gl.SCISSOR_TEST);else gl.disable(gl.SCISSOR_TEST);}
}
