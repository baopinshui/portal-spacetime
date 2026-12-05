from pathlib import Path
d=Path('tmp/spacelike-default-rendezvous');src=Path('tmp/time-machine-original-framing')
p=(src/'shot.js').read_text('utf-8-sig').replace('if(window.auditCamera)return {k,axes,fov,speed,eye,elapsed,lab};','if(window.auditCamera)return {k,axes,fov,speed,eye,elapsed,lab,t:p.coordinateTime};')
(d/'prior-pose.js').write_text(p,'utf8')
r=(src/'render.cjs').read_text('utf-8-sig').replace("path.join(dir,'shot.js')","path.join(dir,'prior-pose.js')").replace("process.argv.includes('--scout')?'scout':'delivery'","'prior-camera'");i=r.index('const grid=');j=r.index('ws.close();',i);r=r[:i]+"""const end=await ev('(()=>{window.auditCamera=true;return [685,686,687,688].map(k=>returnFrame(k))})()');fs.writeFileSync(path.join(dir,'incoming.json'),JSON.stringify(end));console.log(end[2]);
"""+r[j:];(d/'prior.cjs').write_text(r,'utf8')
