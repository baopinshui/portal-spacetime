from pathlib import Path
d=Path('tmp/time-machine-pass')
for n in ['launch.cjs','render.cjs']:
 p=d/n;s=p.read_text('utf-8-sig');s=s.replace("const hook=fs.readFileSync", """const separation = `function touchesMouth(f,m,g){
  // A boost along world z leaves transverse distances unchanged. A support plane
  // separating the whole box from the swept rim rules out contact at every time.
  if(f.U[1]===0&&f.U[2]===0&&f.U[3]===0&&m.velocity[0]===0&&m.velocity[1]===0&&Math.abs(m.basis[2][2])===1){
    const x=f.O[1]-m.center[0],y=f.O[2]-m.center[1],r=Math.hypot(x,y);
    const support=f.E.reduce((s,e,i)=>s+Math.abs(x*e[1]+y*e[2])*f.half[i],0);
    if(r*r-support>r*(g.R+g.a)+1e-9)return false;
  }`;
const hook=fs.readFileSync""").replace('const floorLighting = html.replaceAll','const floorLighting = html.replace("function touchesMouth(f,m,g){",separation).replaceAll')
 p.write_text(s,'utf8')
