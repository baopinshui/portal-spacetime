from pathlib import Path
p=Path('tmp/desk-color/scene.js')
s=p.read_text(encoding='utf8').replace('28*rad,settle','36*rad,settle').replace('24.5,15.1','24.5,15.45').replace('1-.64*symmetry','1-.37*symmetry')
s=s.replace('function plate(e,target,w,h){window.introCam={eye:e,target};', 'function plate(e,target,w,h,cut=null){window.exitCut=cut;window.introCam={eye:e,target};')
s=s.replace('const remote=plate(ve,vt,inside>.001?1280:640,inside>.001?720:360);', '''const remoteNormal=mul(normals[exit],-Math.sign(dot(sub(ve,c[exit]),normals[exit])));
     const remote=plate(ve,vt,inside>.001?1280:640,inside>.001?720:360,[...remoteNormal,-dot(remoteNormal,c[exit])]);''')
a=s.index(' for(const i of [1,0].sort')
s=s[:a]+''' // Cast the lower lattice onto the mat along the studio fill direction.
 // Both the footprint and the source use the same world-space boost and camera.
 if(grid>.001 && disk<.999){
   const size=1.55*scale,soft=grid*(1-disk);
   const roof=p=>[p[0]+.31*(p[2]-.028),p[1]-.27*(p[2]-.028),.028];
   for(let i=0;i<2;i++){
     const footprint=(x,y)=>roof(boostGrid(point(i,x*size,y*size,-size),i));
     for(const a of [-1,-.5,0,.5,1]){
       for(const ends of [[footprint(a,-1),footprint(a,1)],[footprint(-1,a),footprint(1,a)]]){
         poly(ends,'#123a36',4.3,.07*soft);poly(ends,'#123a36',2.1,.13*soft);
       }
     }
   }
 }
'''+s[a:]
s=s.replace("const layer=(k)=>{if(cube>.005)for(const ps of layers[k])poly(ps,color.line,1.75,cube*(k?.84:.65)*(1-.32*inside))};","""const layer=(k)=>{if(cube>.005)for(const ps of layers[k]){
     poly(ps,k?'#f6fffc':'#d0e7dd',k?2.15:1.6,Math.min(1,cube)*(k?.94:.69)*(1-.18*inside));
   }};""")
s=s.replace('1.27*scale,0]]','1.27*scale,disk]]')
p.write_text(s,encoding='utf8')
p=Path('tmp/desk-color/desk.html')
s=p.read_text(encoding='utf8').replace('markerA,markerB,castState;', 'markerA,markerB,castState,exitClip;').replace("markerA markerB castState'.split","markerA markerB castState exitClip'.split")
s=s.replace('int material=int(surface.w+.5);','if(dot(exitClip,vec4(world,1.))<0.)discard;\n    int material=int(surface.w+.5);',1)
s=s.replace('const scn=window.castState', '''const cut=window.exitCut,co=.08/Math.hypot(.08,1.13),si=-1.13/Math.hypot(.08,1.13);
    if(cut){const nx=co*cut[0]-si*cut[1],ny=si*cut[0]+co*cut[1],cy=g.Y+Math.PI*g.h/2;
      gl.uniform4f(U.exitClip,nx,ny,cut[2],desk.scale*cut[3]-ny*cy-cut[2]*deskZ);}
    else gl.uniform4f(U.exitClip,0,0,0,1);
    const scn=window.castState''')
s=s.replace('float penumbra=1.-smoothstep(.76,1.19,r);','if(j==1)r=mix(r,length(delta)/(castState.z*1.15),castState.w);\n        float penumbra=1.-smoothstep(.64,1.28,r);')
p.write_text(s,encoding='utf8')
