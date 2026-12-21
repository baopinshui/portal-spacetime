from pathlib import Path
d=Path('tmp/time-machine-flyby');pr=Path('tmp/question-clock-rewind')
s=(pr/'shot.js').read_text('utf-8-sig').split('  setScene(scene);')[0]
s=s.replace('  const clock = source.objects', '''  const waiting=[B[0]-.38,.94,A[2]+3.75];
  const dx=waiting[0]-A[0],dz=waiting[2]-A[2],miss=2.50;
  const yaw=Math.atan2(-dx,-dz)+Math.asin((.38-miss)/Math.hypot(dx,dz));
  const turn=([x,y,z])=>[Math.cos(yaw)*x+Math.sin(yaw)*z,y,-Math.sin(yaw)*x+Math.cos(yaw)*z];
  scene.mouths[0].basis=scene.mouths[0].basis.map(turn);
  const clock = source.objects''').replace('C.add(A,[.79,-.42,-1.12])','C.add(A,turn([.79,-.42,-1.12]))').replace("addClock('incoming-lab-clock',[B[0]-.38,.94,A[2]+3.75]", "addClock('incoming-lab-clock',waiting")
(d/'shot.js').write_text(s,'utf8')
r=(pr/'render.cjs').read_text('utf-8-sig')
p=r.index("const frames=process.argv.includes('--check')")
q=r.index('for(const i of frames)',p)
r=r[:p]+"const frames=process.argv.includes('--check')?[0,80,170,260,318,336,353,395,550,680,750,810,860,899]:Array.from({length:900},(_,i)=>i);\n"+r[q:]
(d/'render.cjs').write_text(r,'utf8')
