import json,re
from pathlib import Path
from list import p
root=p.parents[1];files=list((Path.home()/'Downloads').glob('portal_scene*.json'))+list((Path.home()/'Downloads').glob('portal_diagnostics*.json'))
docs=[]
for f in files:
 d=json.loads(f.read_text('utf-8-sig'));d=d.get('scene',d)
 if d.get('params') and d.get('mouths') and d.get('camera'):docs.append(dict(name=f.name,data=d))
(p/'candidates.json').write_text(json.dumps([d['name'] for d in docs]),'utf8')
src=(root/'portal_realtime_v3_3.html').read_text('utf8');mark='syncParameters();syncCameraUI();initialize();'
hook="""window.oldCapture=async function(idx){
 cancelAnimationFrame(raf);paused=true;
 const d=archived[idx].data;studioExportSize=[384,216];resize();camera.reset({chart:0,pair:0,q:[0,6,15]},[0,0,-1],[0,1,0]);setScene(d);
 await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
 draw({rect:[0,0,384,216],origin:[0,0],size:[384,216]},true);
 return canvas.toDataURL('image/png').split(',')[1];
};"""
(p/'candidate.html').write_text(src.replace(mark,'const archived='+json.dumps(docs)+';'+hook+'\n'+mark),'utf8')
base=(p.parent/'chapter-six-question-orbit/render.cjs').read_text('utf8')
base=base[:base.index('const audit=')]+"""for(let i=0;i<COUNT;i++)try{fs.writeFileSync(path.join(out,i+'.png'),Buffer.from(await ev('oldCapture('+i+')'),'base64'));}catch(e){console.error('candidate',i,e.message.slice(0,96));}
}finally{chrome.kill();}})().catch(e=>{console.error(e);process.exitCode=1});"""
(p/'captures.cjs').write_text(base.replace("path.join(dir,'scene.html')","path.join(dir,'candidate.html')").replace('COUNT',str(len(docs))),'utf8')


