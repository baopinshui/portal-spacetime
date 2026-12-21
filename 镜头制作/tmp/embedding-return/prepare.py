from pathlib import Path

p=Path('tmp/embedding-return')
s=Path('tmp/rim-si/render.cjs').read_text('utf-8-sig')
start=s.index("const hook=")
end=s.index("const chrome=",start)
s=s[:start]+'''const hook=fs.readFileSync(path.join(dir,'shot.js'),'utf8');
fs.writeFileSync(file,html.replace('syncParameters();syncCameraUI();initialize();',()=>hook+'\\nsyncParameters();syncCameraUI();initialize();'));
'''+s[end:]
start=s.index("const info=await ev(")
end=s.index("if(!process.argv.includes('--probe'))",start)
s=s[:start]+'''await ev("window.returnDesk=document.createElement('iframe');returnDesk.style.display='none';document.body.appendChild(returnDesk);returnDesk.srcdoc="+JSON.stringify(fs.readFileSync('tmp/orbit-live-split/desk.html','utf8'))+";true");
for(let i=0;i<200;i++){if(await ev('!!returnDesk.contentWindow.portalEmbedding?.getStatus().total'))break;await delay(100)}
const scene=JSON.parse(fs.readFileSync('tmp/single-rim/storyboard.json','utf8')).scene;
const pose=JSON.parse(fs.readFileSync(path.join(dir,'previous-pose.json'),'utf8'));
const info=await ev('startReturn('+JSON.stringify(scene)+','+JSON.stringify(pose)+')');
console.log(info);
'''+s[end:]
s=s.replace('[0,1,239,490,612,730,875,1000,1250,1594]','[0,12,30,60,90,120,144,250,342,343,516]')
s=s.replace("'orbitFrame('","'returnFrame('")
s=s.replace("if(i%120===0)console.log(i);", "if(i%120===0)console.log(i);if(process.argv.includes('--check'))console.log(await ev('frameDiagnostics'));")
(p/'render.cjs').write_text(s,'utf8')
