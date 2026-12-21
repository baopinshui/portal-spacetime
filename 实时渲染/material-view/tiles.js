// Project an outward-padded spatial box into pixel coordinates. Bounds crossing
// the eye plane use the whole view, including insets and mirrored portal views.
function materialProjection(tree,at,eye,basis,size,tan){
 const [w,h]=size;
 let l=Infinity,r=-Infinity,b=Infinity,t=-Infinity,minZ=Infinity,maxZ=-Infinity;
 for(let k=0;k<8;k++){
  const x=tree[at+((k&1)?4:0)]-eye[0],y=tree[at+1+((k&2)?4:0)]-eye[1],z=tree[at+2+((k&4)?4:0)]-eye[2];
  const along=v=>x*v[0]+y*v[1]+z*v[2], depth=along(basis[2]);
  minZ=Math.min(minZ,depth);maxZ=Math.max(maxZ,depth);
  if(depth<=0)continue;
  const px=w*.5*(1+along(basis[0])/(tan*depth)),py=h*.5+w*.5*along(basis[1])/(tan*depth);
  l=Math.min(l,px);r=Math.max(r,px);b=Math.min(b,py);t=Math.max(t,py);
 }
 if(maxZ<=0)return null;
 if(minZ<=1e-7){
  // Perspective bounds extend to infinity only on the side reached by an
  // edge at z=0. A box beside the camera need not cover a single pixel.
  const corners=Array.from({length:8},(_,k)=>{
   const x=tree[at+((k&1)?4:0)]-eye[0],y=tree[at+1+((k&2)?4:0)]-eye[1],z=tree[at+2+((k&4)?4:0)]-eye[2];
   return basis.map(v=>x*v[0]+y*v[1]+z*v[2]);
  });
  for(let k=0;k<8;k++)for(const bit of [1,2,4]){
   if(k&bit)continue;
   const a=corners[k],c=corners[k|bit];
   if(Math.min(a[2],c[2])>1e-7||Math.max(a[2],c[2])<0)continue;
   const f=a[2]===c[2]?0:Math.max(0,Math.min(1,-a[2]/(c[2]-a[2])));
   const x=a[0]+f*(c[0]-a[0]),y=a[1]+f*(c[1]-a[1]);
   const eps=1e-7*(1+Math.max(...a.map(Math.abs),...c.map(Math.abs)));
   if(x<=eps)l=-Infinity;if(x>=-eps)r=Infinity;
   if(y<=eps)b=-Infinity;if(y>=-eps)t=Infinity;
  }
 }
 l=Math.max(0,Math.floor(l-2));r=Math.min(w,Math.ceil(r+2));b=Math.max(0,Math.floor(b-2));t=Math.min(h,Math.ceil(t+2));
 return l<r&&b<t?[l,b,r,t]:null;
}
function materialTileView(view){
 if(camera.state.chart!==0||camera.U.slice(1).some(x=>x!==0))return null;
 const size=view?.size||[canvas.width,canvas.height],basis=camera._restDirections(),eye=camera.state.q;
 const tan=Math.tan(settings.fov*Math.PI/360),ratio=(1-PortalStudioCore.rayVisual(settings.rayMix??settings.rayMode).blend)/lightC();
 return {size,basis,eye,tan,ratio,key:[...size,...basis.flat(),...eye,tan,ratio].join(',')};
}
function materialTileBins(p){return Math.min(6,Math.max(1,Math.ceil((p.end-p.start)*30-1e-9)));}
function materialTileSpan(p,b,n){
 const dt=(p.end-p.start)/n;
 return [p.start+b*dt,b===n-1?p.end:p.start+(b+1)*dt];
}
function materialBuildTiles(tree,leaves,roots,atlas,timeNodes,{size,basis,eye,tan,ratio},from,to){
 const cols=Math.ceil(size[0]/32),rows=Math.ceil(size[1]/32),counts=new Uint32Array(cols*rows);
 const candidates=[];let total=0;
 const slice=new Float64Array(8);
 function collect(chart,node,end,base){
  while(node<end){
   const at=12*(base+node),stop=tree[at+10];
   if(!(stop>node&&stop<=end))throw Error('无效的材料子树索引');
   let near2=0,far2=0;
   for(let j=0;j<3;j++){
    const lo=tree[at+j]-eye[j],hi=tree[at+4+j]-eye[j];
    near2+=Math.max(lo,-hi,0)**2;far2+=Math.max(Math.abs(lo),Math.abs(hi))**2;
   }
   const near=Math.sqrt(near2),pad=2e-5+2e-6*Math.max(Math.abs(tree[at+3]),Math.abs(tree[at+7]));
   if(tree[at]>tree[at+4]||to-near*ratio<tree[at+3]-pad||from-Math.sqrt(far2)*ratio>tree[at+7]+pad){node=stop;continue;}
   if(leaves?tree[at+9]===0:stop-node>15&&(atlas||tree[at+9]>=0)){node++;continue;}
   let positions=tree,offset=at;
   if(leaves){
    // Broad optical range over the entire camera-time bucket. Upper and
    // lower endpoint times in the BVH were rounded outward separately.
    const low=tree[at+3],high=tree[at+7],dt=high-low;
    if(dt>0){
     const t0=Math.max(0,Math.min(1,(from-Math.sqrt(far2)*ratio-low-pad)/dt));
     const t1=Math.max(0,Math.min(1,(to-near*ratio-low+pad)/dt));
     for(let j=0;j<6;j++){
      const a=leaves[at+j],b=leaves[at+6+j],v=a+(b-a)*t0,w=a+(b-a)*t1;
      const eps=2.e-6*Math.max(1,Math.abs(a),Math.abs(b));
      slice[j<3?j:j+1]=j<3?Math.min(v,w)-eps:Math.max(v,w)+eps;
     }
     positions=slice;offset=0;
    }
   }
   const box=materialProjection(positions,offset,eye,basis,size,tan);
   if(box){
    const x0=box[0]>>5,y0=box[1]>>5,x1=Math.ceil(box[2]/32),y1=Math.ceil(box[3]/32);
    total+=(x1-x0)*(y1-y0);if(total>262144)return false;
    candidates.push([node,stop,chart,near,x0,y0,x1,y1]);
    for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++)counts[y*cols+x]++;
   }
   node=stop;
  }
  return true;
 }
 let ok=true;
 if(atlas){for(let i=0;i<roots.length&&ok;i++){const n=roots[i];if(i%5<2&&n>=0)ok=collect(i%5,n,tree[12*n+10],0);}}
 else for(let ch=0;ch<2&&ok;ch++)ok=collect(ch,0,timeNodes,ch*timeNodes);
 let cells=0;
 if(ok){
  const packed=new Float32Array(4*(counts.length+total));let pos=counts.length;
  for(let i=0;i<counts.length;i++){
   const count=counts[i];if(!count)continue;
   packed[4*i]=pos;packed[4*i+1]=count;counts[i]=pos;pos+=count;cells++;
  }
  // Sort each candidate once, then scatter it into every covered tile in
  // that same order. The counts array doubles as per-tile write cursors.
  candidates.sort((a,b)=>a[3]-b[3]);
  for(const [node,stop,chart,near,x0,y0,x1,y1] of candidates){
   for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){
    const at=4*counts[y*cols+x]++;
    packed[at]=node;packed[at+1]=stop;packed[at+2]=chart;packed[at+3]=near;
   }
  }
  return {packed,cols,cells};
 }
 return null;
}
function materialTileLists(d,view){
 const tree=d.tileTree||d.timeTree;if(!tree)return null;
 const pose=materialTileView(view);if(!pose)return null;
 const T=camera.coordinateTime/lightC(),ids=d.loadedIDs,bucket=Math.floor(T*60);
 let from=bucket/60,to=(bucket+1)/60,saved;
 if(ids?.length===1){
  const p=d.meta.packets[ids[0]];
  if(T>=p.start&&T<=p.end){
   const n=materialTileBins(p),bin=Math.min(n-1,Math.floor((T-p.start)*n/(p.end-p.start)));
   [from,to]=materialTileSpan(p,bin,n);
   const active=d.active;
   if(active?.payload.poseKey===pose.key)saved=active.payload.screen[ids[0]-active.first]?.[bin];
  }
 }
 const key=[pose.key,from,to,d.loadedKey].join(',');
 if(d.tileCache?.key===key&&d.tileCache.tree===tree)return d.tileCache.result;
 const data=saved===undefined?materialBuildTiles(tree,d.leafBounds,d.roots,!!d.tileTree,d.timeNodes,pose,from,to):saved;
 const owned=saved===undefined;
 const result=data?{texture:owned?solidTexture(data.packed):d.active.textures[data.index],cols:data.cols,cells:data.cells}:null;
 if(d.tileCache?.owned&&d.tileCache.result)gl.deleteTexture(d.tileCache.result.texture);
 d.tileCache={tree,key,result,owned};return result;
}
let currentMaterialTiles=null;
function bindMaterialTiles(){
 uniform('uTileColumns','uniform1i',currentMaterialTiles?.cols||0);
 if(currentMaterialTiles){
  gl.activeTexture(gl.TEXTURE14);gl.bindTexture(gl.TEXTURE_2D,currentMaterialTiles.texture);
  uniform('uMaterialTiles','uniform1i',14);gl.activeTexture(gl.TEXTURE0);
 }
}
function releaseMaterialTiles(){
 const d=elasticState.dataset;if(d?.tileCache?.owned&&d.tileCache.result)gl.deleteTexture(d.tileCache.result.texture);
 currentMaterialTiles=null;
}
