from pathlib import Path
d=Path('tmp/time-machine-pass');p=d/'shot.js';s=p.read_text('utf-8-sig')
s=s.replace("   load('live');\n   const boost=", """   if(k<=666){
    const h=ramp(k,619,666),speed=Math.tanh(h*Math.atanh(beta)),inv=Math.sqrt(1-speed*speed);
    const moving=structuredClone(scene),clock=moving.objects.find(o=>o.id==='B-rim-clock');
    moving.mouths[1].velocity=[0,0,-speed];clock.velocity=[0,0,-speed];clock.position=add(B,[.85,.27,-1.22*inv]);clock.proper=-speed*1.22;
    setScene(moving);mode='starting';
   }else load('live');
   const boost=""")
s=s.replace('q[2]/h+beta*Math.hypot(...q)*(1-launch)','q[2]/h').replace('ramp(k,619,667)','ramp(k,619,666)').replace('-beta*t]),[q[0]','speed[2]*t]),[q[0]')
p.write_text(s,'utf8')
r=(d/'render.cjs').read_text('utf-8-sig');start=r.index('const frames=');end=r.index(';',start)
r=r[:start]+'const frames=Array.from({length:55},(_,i)=>i+615)'+r[end:]
r=r.replace("process.argv.includes('--scout')?'scout':'delivery'","'launch'")
(d/'launch.cjs').write_text(r,'utf8')
