from pathlib import Path
w=Path(__file__).resolve().parent
root=w.parents[1]
prev=w.parent/'chapter-five-matched-motion'
field=(prev/'field.js').read_text('utf8')
old=field[field.index('  const R=1.72'):field.index('  let A=oldA;')]
script=(w/'shot.js').read_text('utf8').replace('/*previous shot*/',old)
script=(prev/'timing.js').read_text('utf8')+'\n'+script
html=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
anchor='syncParameters();syncCameraUI();initialize();'
assert html.count(anchor)==1
(w/'scene.html').write_text(html.replace(anchor,'(()=>{'+script+'})();\n'+anchor),'utf8')
driver=(w.parent/'chapter-five-vertical-hinges/render.cjs').read_text('utf8')
driver=driver.replace("file=path.join(dir,mode==='desk'?'desk.html':'field.html')","file=path.join(dir,'scene.html')")
a=driver.index("if(mode!=='desk')");b=driver.index('const range=',a)
driver=driver[:a]+'''let state;
for(let j=0;j<900;j++){await delay(250);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break;}
if(!state?.ready)throw Error('Native renderer '+JSON.stringify(state));
const audit=await ev('beginSix('+JSON.stringify(process.argv.includes('--half')?960:1920)+')');
fs.writeFileSync(path.join(out,'scene.json'),JSON.stringify(audit,null,2));
'''+driver[b:]
driver=driver.replace('range(0,1764)','range(0,1053)').replace("(mode==='desk'?'deskFrame':'fieldFrame')+'('+i+')'","'sixFrame('+i+')'").replace("slice(0,900)","slice(0,3500)")
(w/'render.cjs').write_text(driver,'utf8')
