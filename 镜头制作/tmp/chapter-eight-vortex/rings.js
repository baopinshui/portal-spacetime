  // Both horizontal curves have decreasing cylindrical azimuth. Tube and
  // conical tip share a Frenet frame; the column occludes the far arcs.
  function arrows(o){
    if(o.flow<=0||o.opacity<=0)return;
    const R=4.895,N=18;
    const C=[1,.15,.13],theta=(199.7-157.5)*Math.PI/180;
    const wh=.032*Math.min(1,o.flow*14)*o.opacity;
    const nSeg=352;
    function row(a,z,r){
      const u=a+theta,cs=Math.cos(u),sn=Math.sin(u);
      let arr=[];
      for(let j=0;j<=N;j++){
        const v=j*2*Math.PI/N,ox=Math.cos(v),oz=Math.sin(v);
        const p=[(R+r*ox)*cs/.17,((R+r*ox)*sn-5.86)/.17,(z+r*oz)/.17-8.84];
        arr.push([p,[ox*cs,ox*sn,oz]]);
      }
      return arr;
    }
    function join(a,b){
      for(let j=0;j<N;j++){
        for(const [p,n] of [a[j],b[j],b[j+1],a[j],b[j+1],a[j+1]])vertex(p,n,plain,C,24);
      }
    }
    for(const [h,phase] of [[3.65,0],[2.26,0]]){
      const top=-.30+phase,stop=top-(2*Math.PI-.60)*o.flow;
      const tip=stop+wh*9/R;
      let prev=row(top,h,0);
      const count=Math.max(2,Math.ceil(nSeg*o.flow));
      for(let i=0;i<=count;i++){
        const next=row(top+(tip-top)*i/count,h,wh);
        join(prev,next);prev=next;
      }
      const shoulder=row(tip,h,wh*3.20);
      join(prev,shoulder);prev=shoulder;
      for(let j=1;j<=8;j++){
        const q=j/8,end=row(tip+(stop-tip)*q,h,wh*3.20*(1-q));
        join(prev,end);prev=end;
      }
    }
  }