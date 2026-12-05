const config=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const accepted=await ev('portalDebug.loadDocument('+JSON.stringify(config)+').then(()=>{portalDebug.setPaused(true);return portalDebug.prepareRenderer()}).then(()=>true)');
if(!accepted)throw Error('Scene import failed');
const measured=await ev(`(()=>{
  portalDebug.setPaused(true);
  const p=portalDebug,g=p.geometry,C=ProperPortal,s=p.getState(),cam=s.camera;
  const unit=v=>C.mul(v,1/C.norm(v)),savedEnter=g._enter4,savedExit=g._exit4,trace=[];
  g._enter4=function(hit,k,vs){trace.push({in:hit.i,face:hit.face,T:hit.localTime});return savedEnter.call(this,hit,k,vs);};
  g._exit4=function(st,t,k,vs,side){
    const res=savedExit.call(this,st,t,k,vs,side);
    trace.push({out:2*(st.pair||0)+(side>0?1:0),chart:st.chart,T:t,position:res.state.q,k:res.k});
    return res;
  };
  const ball=s.objects.find(o=>o.id==='sphere2'),test=[];
  try{
    for(const [x,y] of [[1213,451],[1170,520],[1190,400],[421,513]]){
      trace.length=0;
      const f=Math.tan(s.settings.fov*Math.PI/360),n=unit([(2*(x+.5)-1920)/1920*f,(1080-2*(y+.5))/1920*f,1]);
      const dir=[0,1,2].map(j=>n.reduce((sum,a,i)=>sum+a*cam.E[i][1+j],0));
      const result=g.advance4(cam.state,cam.coordinateTime,[-1,...dir],14);
      if(!result.ok)throw Error(result.reason);
      const exit=trace.find(v=>v.out!==undefined);
      const origin=exit?exit.position:cam.state.q, outgoing=exit?unit(exit.k.slice(1)):dir;
      const to=C.sub(ball.position,origin),along=C.dot(to,outgoing);
      const miss=C.norm(C.sub(to,C.mul(outgoing,along)));
      if(miss>=ball.size[0]||along<=0)throw Error('Ray missed the ball '+[x,y,miss]);
      if(x>960&&(trace.length!==2||trace[0].in!==0||exit?.out!==0||exit.chart===3))throw Error('Unexpected reflection '+JSON.stringify(trace));
      if(x<960&&trace.length)throw Error('Obscured direct ray');
      test.push({pixel:[x,y],events:trace.slice(),ballImpactParameter:miss});
    }
  }finally{g._enter4=savedEnter;g._exit4=savedExit;}
  return {camera:cam,params:s.params,settings:s.settings,test};
})()`);
fs.writeFileSync(path.join(out,'verified.json'),JSON.stringify(measured,null,2));
console.log(JSON.stringify({pose:measured.camera.state.q,finalT:measured.camera.coordinateTime,tests:measured.test.map(t=>[t.pixel,t.events.map(e=>e.in??e.out),t.ballImpactParameter])}));
