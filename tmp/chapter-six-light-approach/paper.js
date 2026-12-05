function prepareSheet(route,rays){
  const frames=route.frames,mouth=route.cfg.mouths[0],ball=route.cfg.objects.find(o=>o.id==='sphere2');
  const screen=document.createElement('canvas');screen.width=960;screen.height=1080;
  const pen=screen.getContext('2d',{alpha:false});
  const ballInk=document.createElement('canvas');ballInk.width=ballInk.height=288;
  const bc=ballInk.getContext('2d'),tex=bc.createImageData(288,288);
  for(let y=0;y<288;y++)for(let x=0;x<288;x++){
    const u=(x-143.5)/143,v=(y-143.5)/143,r2=u*u+v*v;
    if(r2>1)continue;
    const n=Math.sqrt(1-r2),latitude=Math.asin(.94*v+.34117*n);
    const longitude=Math.atan2(u,.94*n-.34117*v);
    const tile=(Math.floor(longitude*8/Math.PI)+Math.floor(latitude*8/Math.PI))&1;
    const light=.73+.27*Math.max(0,-.35*u-.48*v+.80*n),idx=4*(y*288+x);
    const rgb=tile?[155,226,222]:[43,132,145];
    for(let j=0;j<3;j++)tex.data[idx+j]=light*rgb[j];
    tex.data[idx+3]=255*Math.min(1,(1-Math.sqrt(r2))*143);
  }
  bc.putImageData(tex,0,0);
  const ease=(x,a,b)=>{const u=Math.max(0,Math.min(1,(x-a)/(b-a)));return u**3*(10+u*(-15+6*u));};
  const mix=(a,b,t)=>a+(b-a)*t;
  const gold='#aa640b',dark='#202d31';
  function stroke(points,col,width){
    pen.beginPath();points.forEach(([x,y],i)=>i?pen.lineTo(x,y):pen.moveTo(x,y));
    pen.strokeStyle=col;pen.lineCap=pen.lineJoin='round';pen.lineWidth=width;pen.stroke();
  }
  function circle(p,r,fill,edge,width=1){
    pen.beginPath();pen.arc(...p,r,0,2*Math.PI);pen.fillStyle=fill;pen.fill();
    if(edge){pen.strokeStyle=edge;pen.lineWidth=width;pen.stroke();}
  }
  function marker(p,v){
    const norm=Math.hypot(...v),d=v.map(t=>t/norm),side=[-d[1],d[0]];
    const ring=vertices=>{vertices.forEach(([x,y],i)=>{
      const xx=p[0]+110*(side[0]*x+d[0]*y),yy=p[1]+110*(side[1]*x+d[1]*y);
      if(i)pen.lineTo(xx,yy);else pen.moveTo(xx,yy);
    });pen.closePath();};
    const inner=[[0,.04],[-.143,.155],[.143,.155]];
    pen.beginPath();ring([[0,0],[-.21,.18],[.21,.18]]);ring(inner);pen.fillStyle='#0e1214';pen.fill('evenodd');
    pen.beginPath();ring(inner);pen.fillStyle='#faedc7';pen.fill();
  }
  const at=(p,d,t)=>[p[0]+d[0]*t,p[1]+d[1]*t];
  function arrow(p,theta){
    const d=[Math.cos(theta),Math.sin(theta)],n=[-d[1],d[0]],base=at(p,d,-13);
    pen.beginPath();pen.moveTo(...p);pen.lineTo(...at(base,n,5));pen.lineTo(...at(base,n,-5));pen.closePath();pen.fillStyle=gold;pen.fill();
  }
  function rayAt(pts,T){
    if(T<=pts[0][0])return pts[0];
    for(let j=1;j<pts.length;j++)if(T<=pts[j][0]){
      const a=pts[j-1],b=pts[j],u=(T-a[0])/(b[0]-a[0]);
      return a.map((x,i)=>mix(x,b[i],u));
    }
    return pts.at(-1);
  }
  return window.paperFrame=k=>{
    const p=frames[k],T=p.T,back=ease(k,700,873);
    const zoom=1+(3.2*ease(k,195,310)+19*ease(k,295,427))*(1-back);
    // Blend the pan in screen space as the lens pulls out, keeping reception in frame.
    const focus=ease(k,194,399)*(1-back/zoom);
    const heads=rays.map(ray=>rayAt(ray.pts,T));
    const middle=i=>heads.reduce((sum,head)=>sum+head[i],0)/heads.length;
    const cx=mix(-10.4,mix(-9.39,middle(1),.58),focus);
    const cz=mix(-2.52,mix(1.58,middle(3),.58),focus),scale=54*zoom;
    const xy=(x,z)=>[480+scale*(x-cx),540+scale*(z-cz)];
    pen.save();pen.translate(480,540);pen.scale(zoom,zoom);
    pen.translate(-480-54*(cx+10.4),-540-54*(cz+2.52));pen.drawImage(paperBack,-480,0);pen.restore();
    const b=xy(ball.position[0],ball.position[2]),radius=scale*ball.size[0];
    pen.drawImage(ballInk,b[0]-radius,b[1]-radius,2*radius,2*radius);
    const c=xy(mouth.center[0],mouth.center[2]),a=-p.phi,half=route.cfg.params.R*scale;
    // Two boundaries enclose exactly the unrolled semicylinder, pi*h=2*a.
    const span=p.a*scale;
    pen.save();pen.translate(...c);pen.rotate(a);
    pen.beginPath();pen.roundRect(-half-span,-span,2*(half+span),2*span,span);
    pen.fillStyle='rgba(213,159,60,.23)';pen.fill();pen.strokeStyle=gold;pen.lineWidth=2.7;pen.stroke();pen.restore();
    circle(c,5.8,'#fcf6e7',gold,2.7);
    for(const angle of [a,a+Math.PI]){
      const r=half+span+13,arc=Math.min(.51,100/r),from=angle+.57*arc,to=angle-.43*arc;
      pen.beginPath();pen.arc(...c,r,from,to,true);pen.strokeStyle=gold;pen.lineWidth=3.3;pen.stroke();
      arrow(at(c,[Math.cos(to),Math.sin(to)],r),to-Math.PI/2);
    }
    const toPaper=q=>xy(q[1],q[3]);
    for(const ray of rays){
      if(T<ray.emitted)continue;
      const head=rayAt(ray.pts,T),past=ray.pts.filter(q=>q[0]<head[0]).concat([head]).map(toPaper);
      // Historical ink is light. Only the bright point denotes the current lab-time event.
      stroke(past,'rgba(150,67,37,.60)',3.6);
      const lo=head[0]-.30,tail=[rayAt(ray.pts,lo),...ray.pts.filter(q=>q[0]>lo&&q[0]<head[0]),head].map(toPaper);
      if(T<=ray.arrival){
        stroke(tail,'#b94f27',7.4);stroke(tail,'#ffe8a3',3.6);
      }
    }
    marker(xy(p.eye[0],p.eye[2]),[p.f[0],p.f[2]]);
    for(const ray of rays){
      if(T<ray.emitted||T>ray.arrival)continue;
      const head=toPaper(rayAt(ray.pts,T));
      circle(head,8.5,'#ffdf88','#a94323',2.9);circle(head,3.5,'#fffef3');
    }
    return screen.toDataURL('image/jpeg',.98).split(',')[1];
  };
}
