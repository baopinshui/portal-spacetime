// A spacetime simplex sliced at fraction t lies between the two endpoint
// boxes interpolated at t. Refit the existing hierarchy for short intervals;
// rays crossing an interval boundary can still use the complete swept tree.
function materialBinRange(b,bins){return [Math.max(0,(b-.0625)/bins),Math.min(1,(b+1.0625)/bins)];}
function materialSlices(tree,leaves,roots,L,maxBins=8){
 const nodes=tree.length/12;
 const bins=Math.min(maxBins,Math.floor(2097152/Math.max(1,2*nodes)));
 if(bins<2||!nodes)return {bins:0,data:new Float32Array(4)};
 const data=new Float32Array(bins*nodes*8);
 for(let rootIndex=0;rootIndex<roots.length;rootIndex++){
  const root=roots[rootIndex];if(root<0)continue;
  const chart=rootIndex%5,end=tree[12*root+10];
  for(let b=0;b<bins;b++){
   const bank=8*nodes*b,[from,to]=materialBinRange(b,bins);
   for(let n=end-1;n>=root;n--){
    const at=12*n,dst=bank+8*n;
    if(tree[at+9]>0){
     for(let k=0;k<6;k++){
      const a=leaves[at+k],z=leaves[at+6+k],p=a+(z-a)*from,q=a+(z-a)*to;
      const pad=1e-5*Math.max(1,Math.abs(a),Math.abs(z));
      data[dst+(k<3?k:k+1)]=k<3?Math.min(p,q)-pad:Math.max(p,q)+pad;
     }
     // On both faces and the rim the intrinsic s is also the clipping label.
     // Include the full barycentric acceptance and floating point margin.
     if(chart>=2){
      const s=chart===4?0:2,scale=Math.max(1,Math.abs(tree[at+s]),Math.abs(tree[at+4+s]));
      if(data[dst+s]>L+2e-4*scale||data[dst+s+4]<-L-2e-4*scale){
       for(let j=0;j<3;j++){data[dst+j]=1e30;data[dst+4+j]=-1e30;}
      }
     }
    }else{
     const left=bank+8*(n+1),right=bank+8*tree[12*(n+1)+10];
     for(let j=0;j<3;j++){
      data[dst+j]=Math.min(data[left+j],data[right+j]);
      data[dst+4+j]=Math.max(data[left+4+j],data[right+4+j]);
     }
    }
   }
  }
 }
 return {bins,data};
}
