from pathlib import Path

w = Path(__file__).resolve().parent
old = w.parent / 'chapter-five-tangent-hold'

def replace(s, a, b):
    if s.count(a) != 1:
        raise ValueError(a[:80])
    return s.replace(a, b)

page = (old/'scene.html').read_text('utf8')
page, shot = page.rsplit('<script>window.limitFrame=(()=>{', 1)
page = replace(page, '  function remote(i,centers,yaw){', (w/'lattice.js').read_text('utf8')+
               '\n  function remote(i,centers,yaw,alpha){')
page = replace(page, '    return deskAt(view,look,[...keep,-dot(keep,centers[j])]);', '''
    const scene = deskAt(view,look,[...keep,-dot(keep,centers[j])]);
    if (!alpha) return scene;
    vistaCtx.drawImage(scene,0,0);
    const portalProjection = p => project(world(add(centers[i],rot(sub(p,centers[j]),-a))));
    gridLayer(vistaCtx,gridAt(centers[j],yaw[j],view),0,portalProjection,alpha);
    return vista;''')
page = replace(page,'  return (centers,yaw,e,g)=>{','  return (centers,yaw,e,g,alpha)=>{')
page = replace(page,'    gl.viewport(0,0,Wout,Hout);gl.clearColor', '''
    const grids = alpha ? centers.map((c,i)=>gridAt(c,yaw[i],eye)) : [];
    const projectLocal = p => project(world(p));
    for (const grid of grids) floorGrid(grid,alpha);
    for (const grid of grids) gridLayer(ctx,grid,0,projectLocal,alpha);
    gl.viewport(0,0,Wout,Hout);gl.clearColor''')
page = replace(page,'remote(i,centers,yaw));','remote(i,centers,yaw,alpha));')
start = page.index('    const c=world(centers[1]);',page.index('window.drawDeskDoors='))
page = page[:start]+'''    for (const grid of grids) gridLayer(ctx,grid,1,projectLocal,alpha);
    return out;
  };
})();
</script>'''

# Use the delivered camera and analytic trajectory, including both the position
# and the speed of the moving portal at the last frame of the previous caption.
setup = shot[:shot.index('  const canvas=')]
motion = shot[shot.index('  function motion('):shot.index('  function deskPlate(')]
page += '<script>window.limitFrame=(()=>{'+setup+motion+'''
  const seam = 888, duration = 228;
  const start = motion(seam), next = motion(seam+1);
  const initial = start.centers[1], arrival = [.68,-.50,height];
  const velocity = next.centers[1].map((v,i)=>v-initial[i]);
  return k => {
    const u = Math.min(1,Math.max(0,(k-seam)/duration));
    const positionBlend = smooth(u);
    const incoming = u*(1-u)**3*(1+3*u);
    const curve = 64*(u*(1-u))**3;
    const moving = initial.map((v,i)=>v+(arrival[i]-v)*positionBlend
      +velocity[i]*duration*incoming);
    moving[0] += .80*curve;
    const cam = camera(k);
    const grid = ease(k,seam+89,seam+200);
    const output = drawDeskDoors([fixed,moving],start.yaw,cam.eye,cam.target,grid);
    return output.toDataURL('image/jpeg',.975).split(',')[1];
  };
})();</script></body></html>'''
(w/'scene.html').write_text(page,'utf8')

def adapt(filename, pairs):
    s = (old/filename).read_text('utf8')
    for a,b in pairs:
        s=replace(s,a,b)
    (w/filename).write_text(s,'utf8')

title = '第五节_门回到桌面中央与定域网格'
last = '第五节_惯性门沿切线续行与公式淡出'
adapt('render.cjs',[('length:134','length:291'),('(755+i)','(889+i)')])
adapt('encode.py',[('range(134)','range(291)'),('0, 134, "'+last+'"','0, 291, "'+title+'"')])
adapt('install.jsx',[('start=62020,end=62154','start=62154,end=62445'),(old.name,w.name),
                     (last,title),('第五节_沿切线回到惯性门度规',last),('a===61716','a===62020')])
adapt('proof.jsx',[('[-1,0,91,112,133]','[-1,0,90,147,224,290]'),('62020+samples','62154+samples'),(old.name,w.name)])
