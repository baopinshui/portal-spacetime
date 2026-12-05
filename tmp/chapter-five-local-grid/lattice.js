  // Section one's bounded lattice has four cells across a side. Its size is
  // specified relative to the aperture so it fits the existing desk portals.
  const halfSize = (1.55 / 1.27) * radius / scale;
  const knots = [-1, -.5, 0, .5, 1];
  const localSegments = [];
  const bottom = [];
  for (const a of knots) {
    for (const b of knots) {
      localSegments.push([[-1,a,b], [1,a,b]], [[a,b,-1], [a,b,1]]);
      localSegments.push([[a,-1,b], [a,0,b]], [[a,0,b], [a,1,b]]);
    }
    bottom.push([[a,-1,-1], [a,1,-1]], [[-1,a,-1], [1,a,-1]]);
  }
  const vista = document.createElement('canvas');
  vista.width = Wout;
  vista.height = Hout;
  const vistaCtx = vista.getContext('2d', {alpha:false});

  function strokeGrid(context, segments, toPixel, color, width, opacity) {
    context.save();
    context.lineJoin = context.lineCap = 'round';
    context.lineWidth = width;
    context.strokeStyle = color;
    context.globalAlpha = opacity;
    context.beginPath();
    for (const [start,end] of segments) {
      context.moveTo(...toPixel(start));
      context.lineTo(...toPixel(end));
    }
    context.stroke();
    context.restore();
  }
  function gridAt(center, yaw, observer) {
    const normal = [-Math.sin(yaw),Math.cos(yaw),0];
    const eyeSide = Math.sign(dot(sub(observer,center),normal));
    const halves = [[],[]];
    for (const segment of localSegments) {
      const y = segment[0][1] + segment[1][1];
      // Door-plane lines go behind the solid gold rim.
      halves[Number(y * eyeSide > 0)].push(segment);
    }
    return {halves, point: p => add(center,rot(mul(p,halfSize),yaw))};
  }
  function gridLayer(context, lattice, near, projectLocal, alpha) {
    strokeGrid(context, lattice.halves[near], p => projectLocal(lattice.point(p)),
      near ? '#f6fffc' : '#d0e7dd', near ? 2.15 : 1.6, alpha*(near ? .94 : .69));
  }
  function floorGrid(lattice, alpha) {
    function shadow(p) {
      const q = world(lattice.point(p)), h = q[2]-deskTop;
      return project(add(q,[.27*h,-.38*h,-h]));
    }
    strokeGrid(ctx,bottom,shadow,'#123a36',4.3,.07*alpha);
    strokeGrid(ctx,bottom,shadow,'#123a36',2.1,.13*alpha);
  }
