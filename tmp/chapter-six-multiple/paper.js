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
  const colors=['#ab4828','#26729c','#938024','#815aa1','#278476','#b33c64'];
  const oldRays=route.previousRays,scale0=54;
  const follow=frames.map((p,k)=>{
    const heads=rays.map(r=>rayAt(r.pts,p.sourceT));
    const limits=i=>[Math.min(...heads.map(h=>h[i])),Math.max(...heads.map(h=>h[i]))];
    const [x0,x1]=limits(1),[z0,z1]=limits(3);
    const scale=1/Math.hypot((x1-x0)/720,(z1-z0)/710,1/1900);
    const u=ease(k,65,158),release=ease(k,418,450)*.34;
    return [mix(-10.4,(x0+x1)/2,u),mix(-2.52,(z0+z1)/2,u),mix(scale0,scale*(1-release),u)];
  });
  const views=follow.map((_,i)=>{
    let weight=0;const v=[0,0,0];
    for(let j=-9;j<=9;j++){
      const a=Math.exp(-.5*(j/4)**2),f=follow[Math.min(frames.length-1,Math.max(0,i+j))];
      weight+=a;for(let n=0;n<3;n++)v[n]+=a*f[n];
    }return v.map(x=>x/weight);
  });
  function labelHeads(heads){
    const angles=[130,55,177,235,300,0].map(t=>t*Math.PI/180);
    const labels=heads.map(([i,p])=>{
      const nearest=Math.min(Infinity,...heads.filter(([j])=>j!==i).map(([,q])=>Math.hypot(q[0]-p[0],q[1]-p[1])));
      const gap=22+19*Math.exp(-(nearest*nearest)/2400);
      return [p[0]+gap*Math.cos(angles[i]),p[1]+gap*Math.sin(angles[i])];
    });
    // Keep neighboring numerals and the photon heads separately readable at reception.
    for(let t=0;t<8;t++){
      for(let i=0;i<labels.length;i++){
        const a=labels[i];
        for(let j=0;j<i;j++){
          const b=labels[j],dx=(a[0]-b[0])/30,dy=(a[1]-b[1])/40,d=Math.hypot(dx,dy);
          if(d>=1||d<1e-8)continue;
          const amount=.5*(1-d)/d;
          a[0]+=30*dx*amount;a[1]+=40*dy*amount;b[0]-=30*dx*amount;b[1]-=40*dy*amount;
        }
        for(const [,p] of heads){
          const dx=(a[0]-p[0])/19,dy=(a[1]-p[1])/25,d=Math.hypot(dx,dy);
          if(d>=1||d<1e-8)continue;
          const amount=(1-d)/d;a[0]+=19*dx*amount;a[1]+=25*dy*amount;
        }
      }
    }
    pen.font='600 34px "Cambria Math",Cambria,serif';pen.textBaseline='middle';pen.textAlign='center';pen.lineJoin='round';
    pen.strokeStyle='#f6efda';pen.lineWidth=3.6;
    heads.forEach(([i,,count],j)=>{
      const digit=String(count);
      pen.strokeText(digit,...labels[j]);pen.fillStyle=colors[i];pen.fillText(digit,...labels[j]);
    });
  }
  return window.paperFrame=k=>{
    const p=frames[k],T=p.sourceT,[cx,cz,scale]=views[k],zoom=scale/scale0;
    const xy=(x,z)=>[480+scale*(x-cx),540+scale*(z-cz)],proj=q=>xy(q[1],q[3]);
    pen.save();pen.translate(480,540);pen.scale(zoom,zoom);pen.translate(-480-scale0*(cx+10.4),-540-scale0*(cz+2.52));pen.drawImage(paperBack,-480,0);pen.restore();
    const b=xy(ball.position[0],ball.position[2]),radius=scale*ball.size[0];
    pen.drawImage(ballInk,b[0]-radius,b[1]-radius,2*radius,2*radius);
    const c=xy(mouth.center[0],mouth.center[2]),angle=-p.phi,half=2*scale,span=p.a*scale;
    pen.save();pen.translate(...c);pen.rotate(angle);
    if(span<=.35){
      stroke([[-half,0],[half,0]],gold,3.8);
    }else{
      pen.beginPath();pen.roundRect(-half-span,-span,2*(half+span),2*span,span);
      pen.fillStyle='rgba(213,159,60,.23)';pen.fill();pen.strokeStyle=gold;pen.lineWidth=2.7;pen.stroke();
    }
    pen.restore();
    circle(c,5.8,'#fcf6e7',gold,2.7);
    for(const a of [angle,angle+Math.PI]){
      const r=half+span+13,arc=Math.min(.51,100/r),from=a+.57*arc,to=a-.43*arc;
      pen.beginPath();pen.arc(...c,r,from,to,true);pen.strokeStyle=gold;pen.lineWidth=3.3;pen.stroke();
      arrow(at(c,[Math.cos(to),Math.sin(to)],r),to-Math.PI/2);
    }
    pen.save();pen.globalAlpha=1-ease(k,1,50);
    if(pen.globalAlpha>0)for(const r of oldRays)stroke(r.pts.map(proj),'rgba(150,67,37,.6)',3.6);
    pen.restore();
    const heads=[];
    for(const [i,r] of rays.entries()){
      if(T<r.pts[0][0])continue;
      const head=rayAt(r.pts,T),history=r.pts.filter(q=>q[0]<head[0]).concat([head]);
      pen.save();pen.globalAlpha=.56;stroke(history.map(proj),colors[i],3.2);pen.restore();
      const lo=Math.max(r.pts[0][0],head[0]-.11);
      const tail=[rayAt(r.pts,lo),...history.filter(q=>q[0]>lo&&q[0]<head[0]),head];
      stroke(tail.map(proj),colors[i],5.1);
      const reflected=r.events.filter(ev=>ev.end<=T);
      heads.push([i,proj(head),reflected.length]);
      const exit=reflected.at(-1);
      if(exit){
        const age=T-exit.end;
        if(age>=0&&age<.105){
          const v=age/.105,pos=proj(rayAt(r.pts,exit.end));
          pen.save();pen.globalAlpha=.75*(1-v);pen.beginPath();pen.arc(...pos,8+v*11,0,2*Math.PI);
          pen.strokeStyle=colors[i];pen.lineWidth=2.6;pen.stroke();pen.restore();
        }
      }
    }
    marker(xy(p.eye[0],p.eye[2]),[p.f[0],p.f[2]]);
    for(const [i,pos] of heads){circle(pos,6.6,colors[i],'#fff3d8',1.9);circle(pos,2.15,'#fff8e4');}
    labelHeads(heads);
    const tip=ease(k,121,146);
    if(tip>0){
      pen.save();
      pen.globalAlpha=tip;
      pen.font='700 37px "Microsoft YaHei"';
      pen.lineJoin='round';pen.lineWidth=5;pen.strokeStyle='#182029';pen.fillStyle='white';
      pen.textAlign='left';pen.textBaseline='middle';
      const lines=['*这些光束中有些先从门下缘下绕到了门前，','俯视看起来像穿过了门，其实不是'];
      lines.forEach((line,i)=>{
        const y=80+50*i;
        pen.strokeText(line,38,y);pen.fillText(line,38,y);
      });
      pen.restore();
    }
    return screen.toDataURL('image/jpeg',.98).split(',')[1];
  };
}
