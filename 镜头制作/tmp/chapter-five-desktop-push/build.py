from pathlib import Path
import json

work = Path(__file__).resolve().parent
root = work.parents[1]
prior = work.parent / 'chapter-five-v33-handoff'
template = (root / '剪辑/场景模板/绿板桌面/desk.html').read_text('utf8')
end = template.index('</script>', template.index('root.PortalPaperRender={frame:')) + len('</script>')
earlier = (work.parent/'chapter-five-embedding-alternative/scene.html').read_text('utf8')
rig_start = earlier.index('<script>window.drawDeskDoors=')
rig = earlier[rig_start:earlier.index('</script>',rig_start)+9]
audit = json.loads((prior/'audit.json').read_text('utf8'))
assert audit['clock'][-1][0] == 2124
constants = f"const lastGateTime={audit['clock'][-1][1]}, gateRate={audit['physicalSecondsPerFilmSecond']};\n"
(work / 'scene.html').write_text(template[:end] + rig + '<script>' + constants + (work / 'desk.js').read_text('utf8') + '</script></body></html>', 'utf8')

# Use the same renderer process and native scene entry point used for the preceding shot.
driver = (prior / 'render.cjs').read_text('utf8')
setup = driver[:driver.index("await send('Page.navigate'")]
tail = driver[driver.index('}finally{chrome.kill()'):]
desktop = setup + """await send('Page.navigate',{url:pathToFileURL(file).href});
for(let j=0;j<160;j++){if(await ev("typeof desktopFrame==='function'"))break;await delay(100);}
for (let i=0;i<236;i++) {
 const dest=path.join(out,'pair'+String(i).padStart(4,'0')+'.jpg');
 if(!fs.existsSync(dest))fs.writeFileSync(dest,Buffer.from(await ev('desktopFrame('+i+')'),'base64'));
}
ws.close();
""" + tail
(work / 'render-desk.cjs').write_text(desktop,'utf8')

native = driver[:driver.index("fs.writeFileSync(path.join(dir,'audit.json')")]
native = native.replace("file=path.join(dir,'scene.html')", "file=path.join(dir,'../chapter-five-v33-handoff/scene.html')")
native += """for(let i=0;i<52;i++){
 const dest=path.join(out,'gate'+String(i).padStart(4,'0')+'.jpg');
 if(fs.existsSync(dest))continue;
 // Rejoin the regular speed smoothly, starting at the exact phase of the outgoing gate.
 const n=i+1,ramp=24,u=Math.min(n/ramp,1);
 const gain=ramp*(u**6-3*u**5+2.5*u**4)+Math.max(0,n-ramp);
 const phase=2124+n+(1/.085-1)*gain;
 fs.writeFileSync(dest,Buffer.from(await ev('gateShot('+phase+')'),'base64'));
}
ws.close();
""" + tail
(work / 'render-gates.cjs').write_text(native,'utf8')
