from pathlib import Path
d=Path('tmp/spacelike-default-rendezvous');prev=Path('tmp/time-machine-second-pass')
s=(prev/'shot.js').read_text('utf-8-sig')
s=s.replace('const scene=structuredClone(setup);','const native=getState();const scene=structuredClone(setup);',1)
s=s[:s.index(' const replayKeys=')]
(d/'head.js').write_text(s,'utf8')
r=(prev/'render.cjs').read_text('utf-8-sig').replace("html=require('../four-clocks/integer-dial.cjs')(fs.readFileSync('portal_realtime_v3_3.html','utf8'))","html=(process.argv.includes('--native')?s=>s:require('../four-clocks/integer-dial.cjs'))(fs.readFileSync('portal_realtime_v3_3.html','utf8'))")
i=r.index('const frames=');j=r.index(';',i)
r=r[:i]+"""const native=process.argv.includes('--native');const frames=(process.argv.includes('--check')?[0,32,65,98,125,155,183,214,232,244,268,292,318,345,380,415,476,540,600,670,740,820,927,1025,1100,1179]:Array.from({length:1180},(_,i)=>i)).filter(i=>native?i>=235:i<235)"""+r[j:]
(d/'render.cjs').write_text(r,'utf8')
