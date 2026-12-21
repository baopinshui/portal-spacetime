from pathlib import Path
from shutil import copyfile
d=Path('tmp/desk-grid');source=Path('tmp/desk-depth')
s=(source/'scene.js').read_text(encoding='utf8')
anchor='window.drawProperties=function(n){'
s=s.replace(anchor,'''const orbitYaw=t=>(-4+2.15*716/60+.64*t+1.51*1.8*(1-Math.exp(-t/1.8)))*rad;
'''+anchor)
s=s.replace('const az=(n<0?-4+2.15*k/60:-4+2.15*716/60+.64*t+1.51*1.8*(1-Math.exp(-t/1.8)))*rad;', 'const az=n<0?(-4+2.15*k/60)*rad:orbitYaw(t);')
s=s.replace('const planes=[knots(dot(axes[i],axis)),knots(dot(normals[i],axis)),knots(0)];','''// Determine the number of lattice spacings to travel at the start of the move.
   const slideAngle=orbitYaw((6760-4339)/60)-.02-((i?-27:30)*rad+.42);
   const planes=[knots(Math.cos(slideAngle)),knots(Math.sin(slideAngle)),knots(0)];
   const eyeSide=Math.sign(dot(sub(eye,c[i]),normals[i]));
   const axisX=dot(axes[i],axis),axisY=dot(normals[i],axis);
   // Signed distance in the door frame, with the longitudinal boost applied analytically.
   const signed=([x,y])=>eyeSide*(y-.52*trackBoost*axisY*(x*axisX+y*axisY));''')
a=s.index('     if(f>=6740){'); b=s.index('\n    }',a)
s=s[:a]+'''     if(trackBoost>0){
       const last=coords.length-1,d0=signed(coords[0]),d1=signed(coords[last]);
       if(d0*d1<0){
         const h=mix(pts[0],pts[last],d0/(d0-d1));
         layers[Number(d0>0)].push([pts[0],h]);
         layers[Number(d1>0)].push([h,pts[last]]);
       }else layers[Number(d0+d1>0)].push(pts);
     }else layers[Number(midY*eyeSide>0)].push(pts);'''+s[b:]
(d/'scene.js').write_text(s,encoding='utf8')
copyfile(source/'desk.html',d/'desk.html')
r=(source/'render.cjs').read_text(encoding='utf8')
a=r.index('const frames=');b=r.index('const end=',a)
r=r[:a]+'const frames=Array.from({length:2901-2250},(_,n)=>2250+n);\n'+r[b:]
r=r.replace("intro?'intro.mp4':'properties.mp4'","'tail.mp4'")
(d/'render.cjs').write_text(r,encoding='utf8')
