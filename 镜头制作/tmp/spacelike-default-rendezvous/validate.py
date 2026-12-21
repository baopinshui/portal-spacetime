from pathlib import Path
d=Path('tmp/spacelike-default-rendezvous')
p=d/'shot.js';s=p.read_text('utf-8-sig').replace('t=animation(tkeys,k);','t=animation(tkeys,k)-.15*ramp(k,1040,1179);')
j=s.index(' return {frames:N,period:')
s=s[:j]+''' window.checkFormation=()=>{
  stage(1179,false);
  const four=PortalMotion.boost(U0,loop.velocity),g=four[0],samples=[];
  for(const k of [1012,1100,1179]){
    const t=animation(tkeys,k)-.15*ramp(k,1040,1179);
    const zbox=vc*(t-P),eyeZ=zbox-gap,hitT=t+vc*gap/(1-vc*vc);
    const r=geometry.advance4({chart:0,pair:0,q:loop.position},0,four,hitT/g,[]);
    const front=r.state.q[2]+g*loop.size[2];
    if(!r.ok||r.state.chart!==0||Math.abs(r.state.q[2]-vc*(hitT-P))>1e-7||
       Math.abs(r.k[3]/r.k[0]-vc)>1e-8||Math.abs(front)>3.3)throw Error('loop actor verification '+JSON.stringify(r));
    samples.push([k,eyeZ,r.state.q[2],front,g*gap]);
  }
  return samples;
 };
'''+s[j:];p.write_text(s,'utf8')
r=(d/'render.cjs').read_text('utf8')
r=r.replace('console.log(info);',"console.log(info);if(process.argv.includes('--audit'))console.log('wavefront',await ev('window.checkFormation()'));")
r=r.replace("process.argv.includes('--scout')?'scout':'delivery'", "process.argv.includes('--audit')?'endcheck':(process.argv.includes('--scout')?'scout':'delivery')")
r=r.replace('native?i>=235:i<235','native?(i>=235&&(!process.argv.includes(\'--audit\')||i>1040)):i<235')
(d/'end.cjs').write_text(r,'utf8')
