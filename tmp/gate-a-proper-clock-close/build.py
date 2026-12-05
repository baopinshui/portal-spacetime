from pathlib import Path
d=Path('tmp/gate-a-proper-clock-close')
src=Path('tmp/holonomy-split-emphasis')
s=(src/'shot.js').read_text('utf-8-sig')
a=s.index('  const focus=W.worldEvent');s=s[:a]+'''  const firstWorldFrame=1579;
  const from=[2.1,4.7,-29],fromAim=[.6,-.3,1.7],toAim=C.add(A,[0,.05,0]);
  const bearing=Math.atan2(from[0]-fromAim[0],fromAim[2]-from[2]);
  const radius=Math.hypot(from[0]-fromAim[0],from[2]-fromAim[2]);
  window.returnFrame=j=>{
    const k=firstWorldFrame+j,open=ease(j-4,85),edge=960+Math.round(960*open);
    const u=ease(j-4,226),settle=ease(j-195,153);
    const aim=C.mix(fromAim,toAim,u);
    const r=Math.exp((1-u)*Math.log(radius)+u*Math.log(7.1))-.17*settle;
    const b=bearing+(.49-bearing)*u+.05*Math.sin(Math.PI*u)+.025*settle;
    const eye=[aim[0]+Math.sin(b)*r,aim[1]+(from[1]-fromAim[1])*(1-u)+1.12*u,
               aim[2]-Math.cos(b)*r];
    camera.reset({chart:0,pair:0,q:eye},C.unit(C.sub(aim,eye)),[0,1,0]);
    const tau=start+530*dt+dt*k+.060*rampDistance(k,330)-.128*rampDistance(k-820,120);
    camera.coordinateTime=tau;camera.properTime=tau;
    const lens=(1-u)*Math.tan(24*Math.PI/180)/960+u*Math.tan(29.5*Math.PI/180)/1920;
    settings.fov=2*Math.atan(lens*edge)*180/Math.PI;
    draw({rect:[0,0,edge,1080],origin:[0,0],size:[edge,1080]},true);
    ctx.drawImage(canvas,0,0);
    if(edge<1920){
      desk.holeOffset=2.95*Math.sin(2*Math.PI*k/840);
      ctx.drawImage(desk.PortalPaperRender.frame(960,1080,{params:S.params,local:0,shot:{duration:54}}),edge,0);
      ctx.fillStyle='rgba(24,28,33,.62)';ctx.fillRect(edge-3,0,6,1080);
      ctx.fillStyle='#edf3f5';ctx.fillRect(edge-2,0,4,1080);
    }
    return film.toDataURL('image/jpeg',.97).split(',')[1];
  };
  return {frames:403};
};
'''
(d/'shot.js').write_text(s,'utf8')
r=(src/'render.cjs').read_text('utf-8-sig').replace('[971,1015,1250,1440,1578]:Array.from({length:608},(_,i)=>i+971)','[0,52,123,190,230,320,402]:Array.from({length:403},(_,i)=>i)')
(d/'render.cjs').write_text(r,'utf8')
