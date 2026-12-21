function drawEncounter(ctx,project,sheet,k){
  const W=800,H=900,co=Math.cos(sheet.angle),si=Math.sin(sheet.angle);
  function xy(u,v){
    const x=(u/W-.5)*sheet.w,y=(.5-v/H)*sheet.h;
    return project([sheet.x+co*x-si*y,sheet.y+si*x+co*y,.056]);
  }
  const p=xy(0,0),rx=xy(W,0),dy=xy(0,H);
  ctx.save();ctx.setTransform((rx[0]-p[0])/W,(rx[1]-p[1])/W,(dy[0]-p[0])/H,(dy[1]-p[1])/H,p[0],p[1]);
  const unit=a=>[Math.cos(a),Math.sin(a)],at=(p,d,s)=>[p[0]+d[0]*s,p[1]+d[1]*s];
  const fade=(a,b)=>{const u=Math.min(1,Math.max(0,(k-a)/(b-a)));return u*u*(3-2*u);};
  const A=[403,267],B=[468,646],impact=222,omega=.0030,speed=.68,radius=124;
  const alpha=.90,angle=alpha-omega*(k-impact),beta=Math.PI/2-.052;
  const ta=unit(angle),na=unit(angle+Math.PI/2),tb=unit(beta),nb=unit(beta+Math.PI/2);
  const dirA=unit(sheet.angle),dirB=[.725*tb[0]+Math.sqrt(1-.725**2)*nb[0],.725*tb[1]+Math.sqrt(1-.725**2)*nb[1]];
  const eyeA=at(at(A,unit(alpha),-radius),dirA,speed*(k-impact)),eyeB=at(at(B,tb,-radius),dirB,speed*(k-impact));
  const gold='#ae6a0b',blue='#16779d',ink='#202d31';
  function line(a,b,color,width){
    ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.lineCap='round';ctx.stroke();
  }
  function head(tip,d,color,len,wide){
    const n=[-d[1],d[0]],base=at(tip,d,-len);
    ctx.beginPath();ctx.moveTo(...tip);ctx.lineTo(...at(base,n,wide));ctx.lineTo(...at(base,n,-wide));ctx.closePath();
    ctx.fillStyle=color;ctx.fill();
  }
  function gate(c,t,color){
    line(at(c,t,-162),at(c,t,162),color,8.5);
  }
  function axle(c,color){
    ctx.beginPath();ctx.arc(...c,6.5,0,2*Math.PI);ctx.fillStyle='#faf1d9';ctx.fill();
    ctx.strokeStyle=color;ctx.lineWidth=3.1;ctx.stroke();
  }
  function curved(a){
    const from=a+.34,to=a-.27;
    ctx.beginPath();ctx.arc(...A,178,from,to,true);ctx.strokeStyle=gold;ctx.lineWidth=4.6;ctx.stroke();
    head(at(A,unit(to),178),unit(to-Math.PI/2),gold,15,7);
  }
  function connector(c,e,color,opacity){
    if(opacity<=0)return;
    ctx.save();ctx.globalAlpha=opacity;ctx.setLineDash([8,7]);line(c,e,color,3.5);ctx.restore();
  }
  function arrow(base,d,color,opacity,labelSide){
    if(opacity<=0)return;
    ctx.save();ctx.globalAlpha=opacity;
    const n=[-d[1],d[0]],tip=at(base,d,57);
    line(base,at(tip,d,-11),color,5);head(tip,d,color,14,7);
    const label=at(at(base,d,30),n,labelSide*25);
    ctx.font='italic 48px "Cambria Math",Cambria,serif';ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.lineWidth=4;ctx.lineJoin='round';ctx.strokeStyle='#fcf6e6';ctx.strokeText('v',...label);
    ctx.fillStyle=ink;ctx.fillText('v',...label);ctx.restore();
  }
  function half(c,t,n,sgn){
    const lo=at(c,t,-1500),hi=at(c,t,1500);
    ctx.beginPath();ctx.moveTo(...lo);ctx.lineTo(...hi);ctx.lineTo(...at(hi,n,sgn*1800));ctx.lineTo(...at(lo,n,sgn*1800));ctx.closePath();ctx.clip();
  }
  const size=110*W/Math.hypot(rx[0]-p[0],rx[1]-p[1]);
  const outer=[[0,0],[-.21,.18],[.21,.18]],inner=[[0,.04],[-.143,.155],[.143,.155]];
  function camera(e,d){
    const side=[-d[1],d[0]];
    function contour(pts){
      pts.forEach(([x,y],i)=>{const v=at(at(e,d,size*y),side,size*x);if(!i)ctx.moveTo(...v);else ctx.lineTo(...v);});ctx.closePath();
    }
    ctx.beginPath();contour(outer);contour(inner);ctx.fillStyle='rgb(14,18,20)';ctx.fill('evenodd');
    ctx.beginPath();contour(inner);ctx.fillStyle='rgba(250,237,199,.88)';ctx.fill();
  }
  const visA=fade(61,92)*(1-fade(impact-13,impact+29)),visB=fade(impact+7,impact+38);
  connector(A,eyeA,'#875813',visA);connector(B,eyeB,'#196383',visB);
  gate(A,ta,gold);gate(B,tb,blue);curved(angle);curved(angle+Math.PI);
  axle(A,gold);axle(B,blue);
  if(k<impact+65){ctx.save();half(A,ta,na,1);camera(eyeA,dirA);ctx.restore();}
  if(k>impact-65){ctx.save();half(B,tb,nb,1);camera(eyeB,dirB);ctx.restore();}
  const sideA=[-dirA[1],dirA[0]];
  arrow(at(at(eyeA,sideA,38),dirA,-41),dirA,'#854d06',visA,1);
  const sideB=[-dirB[1],dirB[0]];
  arrow(at(eyeB,sideB,30),dirB,'#125c7a',visB,1);
  ctx.restore();
}
