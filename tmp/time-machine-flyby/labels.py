from pathlib import Path
d=Path('tmp/time-machine-flyby');p=d/'shot.js'
s=p.read_text('utf-8-sig')
i=s.index('  window.returnFrame =') if '  window.returnFrame =' in s else s.index('  window.returnFrame=')
s=s[:i]+'''  function fade(j,a,b,n){const u=Math.max(0,Math.min(1,(j-a)/n,(b-j)/n));return u*u*(3-2*u);}
  function label(point,caption,side,alpha){
    if(alpha<=0)return;
    const [x,y]=point, tx=Math.max(110,Math.min(1790,x+(side?86:-80))), ty=y+(side?-107:100);
    ctx.save();ctx.globalAlpha=alpha;ctx.lineCap='round';ctx.lineJoin='round';
    ctx.beginPath();ctx.moveTo(x+(side?16:-14),y+(side?-17:19));
    ctx.lineTo(tx+(side?-13:13),ty+(side?13:-15));
    for(const [col,w] of [['rgba(13,21,29,.87)',6],['#fff5dc',2.3]]){ctx.lineWidth=w;ctx.strokeStyle=col;ctx.stroke();}
    ctx.font='bold 33px Microsoft YaHei';ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.lineWidth=6;ctx.strokeStyle='#24303b';ctx.strokeText(caption,tx,ty);
    ctx.fillStyle='#fff5dc';ctx.fillText(caption,tx,ty);ctx.restore();
  }
'''+s[i:]
s=s.replace('    window.frameDiagnostics=', '''    label(screen(waiting),'等待 B 门',1,fade(j,-16,804,14));
    label(screen(apparent(t)),'从 A 门飞出',0,fade(j,88,422,14));
    if(j>423&&j<656){
      ctx.save();ctx.globalAlpha=fade(j,423,656,16);ctx.font='bold 30px Microsoft YaHei';ctx.lineWidth=5;ctx.strokeStyle='#202830';ctx.fillStyle='#fff';
      ctx.strokeText('时间加速',70,85);ctx.fillText('时间加速',70,85);ctx.restore();
    }
    window.frameDiagnostics=''')
s=s.replace('  return {frames:900,yaw:', '''  camera.coordinateTime=showFlyby;camera.properTime=showFlyby;
  const snapshot=getState();
  window.flybyScene={params:snapshot.params,mouths:scene.mouths,objects:scene.objects,camera:snapshot.camera,settings:{...scene.settings,fov:settings.fov,timeScale:0}};
  setScene(window.flybyScene);
  const reloaded=ClockWorldlines.build(scene.objects[scene.objects.length-1],geometry);
  if(Math.abs(reloaded.events[0].event[0]-enter)>1e-7||Math.abs(reloaded.events[1].event[0]-exit)>1e-7)throw Error('场景重载后事件变化');
  return {frames:900,yaw:''')
p.write_text(s,'utf8')
p=d/'render.cjs';s=p.read_text('utf-8-sig').replace("console.log(JSON.stringify(info));","console.log(JSON.stringify(info));fs.writeFileSync(path.join(dir,'飞出的方块擦过自己.json'),JSON.stringify(await ev('flybyScene'),null,2));");p.write_text(s,'utf8')
