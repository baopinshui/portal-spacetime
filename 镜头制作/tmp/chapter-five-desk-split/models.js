  // Two paths are inlaid just above the existing desk mat.
  const track=.030, orbit=[4.05,2.85], slider=[5.35,-1.55], radius=1.22, amplitude=1.42;
  function washer(x,y,z,r0,r1,col){
    for(let j=0;j<96;j++){
      const e=(t,r)=>[x+r*Math.cos(t),y+r*Math.sin(t),z];
      const a=tau*j/96,b=tau*(j+1)/96;
      quad(e(a,r0),e(a,r1),e(b,r1),e(b,r0),col,M.matte);
    }
  }
  const brass=[.86,.65,.39], blueInk=[.52,.77,.83];
  washer(...orbit,track,radius-.018,radius+.018,brass);
  lathe(...orbit,[[0,track+.003],[.064,track+.003],[.06,track+.024],[0,track+.024]],brass,M.metal,32);
  slab(slider[0],slider[1],track,2*amplitude,.033,.007,0,blueInk,M.matte,.006);
  for(const x of [-amplitude,0,amplitude])slab(slider[0]+x,slider[1],track+.001,.030,x===0?.115:.19,.008,0,blueInk,M.matte,.005);
