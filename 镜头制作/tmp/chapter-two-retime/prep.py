from pathlib import Path
d=Path('tmp/chapter-two-retime'); p=Path('tmp/hyper-gate')
s=(p/'hyper.js').read_text('utf-8')
s=s.replace('center,X,Y,axisZ,W,','center,mouth,X,Y,axisZ,W,').replace('spread,axisLength,aspect;','spread,axisLength,aspect,returning;')
s=s.replace('   return center+mix(projected,1.13*(disk.x*rimAxis+disk.y*Z),morph);','''   vec3 gate=center+1.13*(disk.x*rimAxis+disk.y*Z);
   vec2 n=rho>0.?vec2(v,-u)/rho:vec2(0.,1.);
   float width=abs(n.x)<=1.55*abs(n.y)?1./abs(n.y):1.55*abs(n.x)+sqrt(1.-pow(1.55*n.y,2.));
   return mix(gate,mouth+vec3(.5*a*width*n,0.),returning);''')
s=s.replace('center X Y axisZ','center mouth returning X Y axisZ')
s=s.replace('function subject(cam,k,m,fade,showAxes)','function subject(cam,k,m,fade,showAxes,settle,inside)')
s=s.replace('center:source,X','center:source,mouth:model([0,0,h+.045],lift),X')
s=s.replace('   gl.uniform1f(loc.aspect','   gl.uniform1f(loc.returning,settle);gl.uniform1f(loc.aspect')
s=s.replace('   draw(plane,0,0,fade);draw(lip,1,0,fade);','   if(inside>.001)draw(plane,0,0,inside);draw(lip,1,0,fade);')
s=s[:s.index(' window.drawNext=k=>')]+'''
 window.drawNext=k=>{
   const settle=ease(0,99,k), cameraMotion=ease(0,115,k);
   const target=mix(add(source,[0,0,-.06]),add(wideAim,[0,0,.18]),cameraMotion);
   const cam=shot(polar(target,az0+(5.6+3.0*cameraMotion)*rad,(26.9+12.6*cameraMotion)*rad,7.46-.54*cameraMotion),target,39);
   window.filmCamera=cam;window.paperState={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,trails:[-1,-1,-1,0]};
   window.showPaper=true;if(!window.chapterFrame)portalEmbedding.renderFrame(0,1920,1080);
   const paper=ease(20,92,k),rimAlpha=1-ease(77,109,k),inside=1-ease(30,82,k);
   if(paper>=1){ctx.drawImage(render(cam,'normal'),0,0);}
   else {
     window.showPaper=false;ctx.drawImage(render(cam,'bare'),0,0);
     if(paper>0){window.showPaper=true;ctx.save();ctx.globalAlpha=paper;ctx.drawImage(render(cam,'normal'),0,0);ctx.restore();}
   }
   if(rimAlpha>0){
     const P=projector(cam),mouth=model([0,0,h+.045],lift);
     const shadow=circle.map((v,i)=>{
       const a=2*pi*i/(circle.length-1),dx=Math.sin(a),dy=-Math.cos(a);
       const width=Math.abs(dx)<=R*Math.abs(dy)?1/Math.abs(dy):R*Math.abs(dx)+Math.sqrt(1-(R*dy)**2);
       const q=mix(v,add(mouth,[.5*width*dx,.5*width*dy,0]),settle),dz=q[2]-deskZ-.026;
       return P(add(q,[.27*dz,-.38*dz,-dz]));
     });
     ctx.save();ctx.globalAlpha=(1-paper)*rimAlpha;ctx.filter='blur(8px)';path(ctx,shadow);ctx.lineWidth=7;ctx.strokeStyle='rgba(15,31,31,.35)';ctx.stroke();ctx.restore();
     window.showPaper=false;subject(cam,509,1,rimAlpha,0,settle,inside);
   }
   return composite;
 };
}})();
'''
(d/'return.js').write_text(s,'utf-8')
r=(p/'render.cjs').read_text('utf-8')
r=r.replace("file=path.join(dir,'desk.html')","lead=process.argv.includes('--lead'), sourceDir=path.resolve(dir,lead?'../chapter-two':'../hyper-gate'),file=path.join(sourceDir,'desk.html')")
a=r.index("await ev(fs.readFileSync");b=r.index("const end=",a)
r=r[:a]+"""const source=n=>fs.readFileSync(path.join(sourceDir,n),'utf8');
await ev(source('base.js')+(lead?source('shot.js'):source('common.js')+fs.readFileSync(path.join(dir,'return.js'),'utf8')));
if(lead)await ev('window.markReady');
const check=process.argv.includes('--check');
const count=lead?269:120;
const frames=check?(lead?[0,268]:[0,28,60,88,119]):Array.from({length:count},(_,i)=>i);
""" +r[b:]
r=r.replace("path.join(dir,'master.mp4')","path.join(dir,lead?'lead.mp4':'return.mp4')")
r=r.replace("const value=await ev('drawNext('+n+", """const u=n/268,sourceFrame=lead?16512+n+120*u*u*(3-2*u):n;const value=await ev('drawNext('+sourceFrame+""")
(d/'render.cjs').write_text(r,'utf-8')
