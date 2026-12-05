from pathlib import Path

w = Path(__file__).resolve().parent
prev = w.parent/'chapter-five-local-grid'
start, join, end = 62154, 62445, 63856
original = '第五节_门回到桌面中央与定域网格'
first = original+'_线框明暗修正'
hold = '第五节_静止双门与定域网格缓绕'

def rep(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)

scene=(prev/'scene.html').read_text('utf8')
a=scene.index('    return {halves, point: p =>')
b=scene.index('  function floorGrid',a)
scene=scene[:a]+'''    const point = p => add(center,rot(mul(p,halfSize),yaw));
    const view = rot(unit(sub(observer,center)),-yaw);
    return {halves,point,view};
  }
  function gridLayer(context, lattice, near, projectLocal, alpha) {
    // The aperture plane decides occlusion. Use distance toward the observer
    // separately for brightness, including for the virtual camera in a portal.
    const shade = p => {
      const u = Math.max(0,Math.min(1,(dot(p,lattice.view)+1.2)/2.4));
      return u*u*(3-2*u);
    };
    function ink(t) {
      const channel = (lo,hi) => Math.round(lo+(hi-lo)*t);
      return 'rgba('+channel(211,246)+','+channel(236,255)+','+
        channel(225,252)+','+(.72+.18*t)+')';
    }
    context.save();
    context.lineCap='butt';
    context.globalAlpha=alpha;
    for (const [p,q] of lattice.halves[near]) {
      const a=projectLocal(lattice.point(p)),b=projectLocal(lattice.point(q));
      const ta=shade(p),tb=shade(q);
      const gradient=context.createLinearGradient(...a,...b);
      gradient.addColorStop(0,ink(ta));gradient.addColorStop(1,ink(tb));
      context.strokeStyle=gradient;context.lineWidth=1.55+.35*(ta+tb)/2;
      context.beginPath();context.moveTo(...a);context.lineTo(...b);context.stroke();
    }
    context.restore();
  }
'''+scene[b:]
(w/'scene.html').write_text(scene,'utf8')
def adapt(name,pairs):
    s=(prev/name).read_text('utf8')
    for a,b in pairs:s=rep(s,a,b)
    (w/name).write_text(s,'utf8')
adapt('render.cjs',[('length:291',f'length:{end-start}')])
adapt('encode.py',[('range(291)',f'range({end-start})'),('[(0, 291, "'+original+'")]',repr([(0,join-start,first),(join-start,end-join,hold)]))])
adapt('proof.jsx',[('[-1,0,90,147,224,290]','[-1,0,145,290,291,690,1230,1700,1701]'),(prev.name,w.name)])
