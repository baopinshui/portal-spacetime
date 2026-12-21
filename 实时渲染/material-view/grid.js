// Index exterior prisms in world coordinates. The same cells are usable by
// first rays, moving observers and any later straight ray leaving a mouth.
function materialGrid(points,tree,roots,slices,groups=slices.bins){
 const bins=slices.bins,nodes=tree.length/12,head=new Float32Array(8*bins*roots.length);
 const maxFloats=Math.min(16000000,5000000*Math.max(1,roots.length/5));
 const parts=[head];let length=head.length;
 for(let i=0;i<roots.length;i++){
  const root=roots[i];if(root<0||i%5>1||!bins)continue;
  const end=tree[12*root+10],first=tree[12*(end-1)+8]+tree[12*(end-1)+9];
  let leaf=root;while(tree[12*leaf+9]===0)leaf++;
  const begin=tree[12*leaf+8],count=first-begin;if(count<128)continue;
  // Cache endpoint extents once for all time slices of this exterior root.
  const boxes=new Float32Array(12*count),spans=new Uint8Array(6*count);
  for(let t=0;t<count;t++)for(let s=0;s<2;s++)for(let d=0;d<3;d++){
   const p=24*(begin+t)+12*s+d,at=12*t+6*s+d;
   boxes[at]=Math.min(points[p],points[p+4],points[p+8]);
   boxes[at+3]=Math.max(points[p],points[p+4],points[p+8]);
  }
  for(let b=0;b<bins;){
   const beginBin=b; b=Math.min(bins,b+Math.ceil(bins/groups));
   const from=materialBinRange(beginBin,bins)[0],to=materialBinRange(b-1,bins)[1];
   const low=[Infinity,Infinity,Infinity],high=[-Infinity,-Infinity,-Infinity];
   for(let bin=beginBin;bin<b;bin++){
    const at=8*(bin*nodes+root);
    for(let j=0;j<3;j++){
     low[j]=Math.min(low[j],slices.data[at+j]);high[j]=Math.max(high[j],slices.data[at+4+j]);
    }
   }
   const origin=low,extent=high.map((v,j)=>v-low[j]);
   const step=Math.fround(Math.max(...extent)/Math.min(48,Math.ceil(Math.sqrt(count/12))));
   if(!(step>0))continue;
   const dim=extent.map(x=>Math.max(1,Math.ceil(x/step))),cells=dim[0]*dim[1]*dim[2];
   if(length+4*cells>maxFloats)continue;
   const cursor=new Int32Array(cells);let refs=0;
   for(let t=0;t<count;t++){
    const k=6*t,p=12*t;
    for(let j=0;j<6;j++){
     const axis=j%3,a=boxes[p+j],z=boxes[p+6+j],p0=a+(z-a)*from,p1=a+(z-a)*to;
     const pad=2e-5*Math.max(1,Math.abs(a),Math.abs(z));
     const edge=j<3?Math.min(p0,p1)-pad:Math.max(p0,p1)+pad;
     spans[k+j]=Math.max(0,Math.min(dim[axis]-1,Math.floor((edge-origin[axis])/step)));
    }
    refs+=(spans[k+3]-spans[k]+1)*(spans[k+4]-spans[k+1]+1)*(spans[k+5]-spans[k+2]+1);
    if(length+4*cells+refs>maxFloats)break;
    for(let z=spans[k+2];z<=spans[k+5];z++)for(let y=spans[k+1];y<=spans[k+4];y++){
     const row=dim[0]*(y+dim[1]*z);for(let x=spans[k];x<=spans[k+3];x++)cursor[row+x]++;
    }
   }
   if(length+4*cells+refs>maxFloats)continue;
   const block=new Float32Array(4*cells+4*Math.ceil(refs/4));
   let offset=4*cells;
   for(let c=0;c<cells;c++){
    const n=cursor[c];block[4*c]=length+offset;block[4*c+1]=n;cursor[c]=offset;offset+=n;
   }
   for(let t=0;t<count;t++){
    const k=6*t;
    for(let z=spans[k+2];z<=spans[k+5];z++)for(let y=spans[k+1];y<=spans[k+4];y++){
     const row=dim[0]*(y+dim[1]*z);for(let x=spans[k];x<=spans[k+3];x++)block[cursor[row+x]++]=begin+t;
    }
   }
   for(let bin=beginBin;bin<b;bin++)head.set([...origin,step,...dim,length/4],8*(i*bins+bin));
   parts.push(block);length+=block.length;
  }
 }
 const packed=new Float32Array(Math.max(4,length));let offset=0;
 for(const block of parts){packed.set(block,offset);offset+=block.length;}
 return packed;
}
