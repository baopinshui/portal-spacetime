from pathlib import Path
d=Path('tmp/bound-audit');base=Path('tmp/cone-readability')
html=(base/'delivery/scene.html').read_text('utf8')
i=html.index('window.startOrbit = function');j=html.index('syncParameters();syncCameraUI();initialize();',i)
s=(base/'orbit.js').read_text('utf-8-sig')
time=s[s.index('  const knots='):s.index('  window.orbitFrame=function')]
view=s[s.index(' const norm=v=>'):s.index('  const hFinal=')]
code="""window.beginAudit=function(){
 cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();setParameters({R:2,a:.36,h:2.28},false);
 window.ballSize=0;
 const ease=x=>{x=Math.max(0,Math.min(1,x));return x*x*x*(10+x*(-15+6*x));},mix=(a,b,x)=>a+(b-a)*x;
"""+view+time+"""
 window.probe=(frame,budget,debug,step,stride)=>{
 settings.budget=budget;settings.debug=debug;settings.step=step;
 const n=sourceTime(frame),b=n-252,zoom=ease((b-221)/255);
 const w=960/stride,h=1080/stride,fov=Math.exp(mix(Math.log(78),Math.log(13),zoom));
 renderView({chart:1,pair:0,q:[1.38,0,.72*2.28]},mix(3.065,2.94,zoom),mix(-.16,-.32,zoom),fov,350+b/60,w,h);
 const buf=new Uint8Array(4*w*h);gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,buf);
 let txt='';for(let k=0;k<buf.length;k+=16384)txt+=String.fromCharCode(...buf.subarray(k,k+16384));
 return btoa(txt);
 };return true;
};
"""
# Centre each sample on a real source pixel.
code=code.replace('origin:[0,0],size:[w,h]','origin:[-.5*(w/960),-.5*(h/1080)],size:[w,h]')
html=(html[:i]+code+html[j:]).replace('clamp(settings.budget|0,1,4096)','clamp(settings.budget|0,1,32768)')
(d/'scene.html').write_text(html,'utf8')
s=(base/'render.cjs').read_text('utf-8-sig')
s=s[:s.index('const dir=')]+"""const dir=__dirname,file=path.join(dir,'scene.html'),prof=fs.mkdtempSync(path.join(dir,'chrome-'));
"""+s[s.index('const chrome='):]
i=s.index('await ev("window.rayDesk');j=s.index('ws.close();',i)
s=s[:i]+"""await ev('beginAudit()');
for(const f of [704,876,1109]){
for(const [budget,step] of [[512,.10],[2048,.10],[8192,.10],[32768,.10],[32768,.05]]){
 for(const debug of [5,0]){
  const name=path.join(dir,[f,budget,step,debug].join('_')+'.bin');if(fs.existsSync(name))continue;
  fs.writeFileSync(name,Buffer.from(await ev('probe('+[f,budget,debug,step,8].join(',')+')'),'base64'));
 }
 console.log(f,budget,step);
}}
"""+s[j:];(d/'probe.cjs').write_text(s,'utf8')

