from pathlib import Path
from shutil import copyfile
s=Path('tmp/desk-grid');d=Path('tmp/desk-side')
src=(s/'scene.js').read_text(encoding='utf8')
a=src.index('   const layer=(k)=>');b=src.index('   layer(0);',a)
src=src[:a]+'''   // The aperture needs a discrete draw order. When a moving door turns edge-on,
   // shade the lattice by distance along the view, independently of that order.
   const towardsEye=unit(sub(eye,c[i]));
   const grazing=independent*(1-smooth(.14,.38,Math.abs(dot(towardsEye,normals[i]))));
   const layer=(k)=>{if(cube>.005)for(const ps of layers[k]){
     if(grazing===0){
       poly(ps,k?'#f6fffc':'#d0e7dd',k?2.15:1.6,Math.min(1,cube)*(k?.94:.69)*(1-.18*inside));
       continue;
     }
     const midpoint=mix(ps[0],ps[ps.length-1],.5);
     const depth=dot(sub(midpoint,c[i]),towardsEye)/gsize;
     const w=lerp(k,smooth(-1.1,1.1,depth),grazing);
     const tint='rgb('+[lerp(208,246,w),lerp(231,255,w),lerp(221,252,w)].map(Math.round).join(',')+')';
     poly(ps,tint,lerp(1.6,2.15,w),Math.min(1,cube)*lerp(.69,.94,w)*(1-.18*inside));
   }};
'''+src[b:]
(d/'scene.js').write_text(src,encoding='utf8')
copyfile(s/'desk.html',d/'desk.html')
r=(s/'render.cjs').read_text(encoding='utf8').replace('length:2901-2250','length:2901-2750').replace('(_,n)=>2250+n','(_,n)=>2750+n')
(d/'render.cjs').write_text(r,encoding='utf8')
