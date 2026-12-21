  const frame = k - 660;
  const progress = (begin, end) => fade(660 + begin, 660 + end);
  const oldOpacity = 1 - progress(0, 48);
  const newOpacity = progress(43, 88);
  const crossing = 257;
  const contactAngle = alpha - omega * (660 + crossing - impact) + Math.PI;
  const retreat = unit(contactAngle - Math.PI / 2);
  const facing = [-retreat[0], -retreat[1]];
  const strike = at(A, unit(contactAngle), 135);
  const observer = at(strike, retreat, .14 * (frame - crossing));

  function blueGate() {
    // Chapter three's 86-frame ramp, with its midpoint at the sweep.
    const u = Math.max(0, Math.min(1, (frame - crossing + 43) / 86));
    const block = 1 + Math.round(73 * u**3 * (10 + u * (-15 + 6*u)));
    if (block === 1) {
      gate(B, tb, blue);
      axle(B, blue);
      return;
    }
    // Sample only the gate ink, on the same full-frame grid as chapter three.
    const layer = drawEncounter.blueLayer ??= document.createElement('canvas');
    const {width, height} = ctx.canvas;
    if (layer.width !== width) layer.width = width;
    if (layer.height !== height) layer.height = height;
    const ink = layer.getContext('2d');
    ink.resetTransform();
    ink.clearRect(0, 0, width, height);
    ink.setTransform(ctx.getTransform());
    gate(B, tb, blue, ink);
    axle(B, blue, ink);
    const pixels = drawEncounter.mosaicPixels ??= document.createElement('canvas');
    pixels.width = Math.max(1, Math.round(width/block));
    pixels.height = Math.max(1, Math.round(height/block));
    const small = pixels.getContext('2d');
    small.imageSmoothingEnabled = true;
    small.imageSmoothingQuality = 'high';
    small.drawImage(layer, 0, 0, pixels.width, pixels.height);
    ctx.save();
    ctx.resetTransform();
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(pixels, 0, 0, width, height);
    ctx.restore();
  }

  connector(B, eyeB, '#196383', oldOpacity);
  blueGate();
  gate(A, ta, gold);
  curved(angle);
  curved(angle + Math.PI);
  axle(A, gold);
  if (oldOpacity > 0) {
    ctx.save();
    ctx.globalAlpha = oldOpacity;
    camera(eyeB, dirB);
    ctx.restore();
    const side = [-dirB[1], dirB[0]];
    arrow(at(eyeB, side, 30), dirB, '#125c7a', oldOpacity, 1);
  }
  if (newOpacity > 0 && frame < crossing + 48) {
    ctx.save();
    ctx.globalAlpha = newOpacity;
    half(A, ta, na, 1);
    camera(observer, facing);
    ctx.restore();
    const velocityOpacity = newOpacity * (1 - progress(crossing - 42, crossing));
    arrow(at(observer, retreat, 12), retreat, '#854d06', velocityOpacity, -1);
  }
  const question = progress(265, 316);
  if (question > 0) {
    ctx.save();
    ctx.globalAlpha = question;
    ctx.translate(...B);
    // Keep the mark upright to the viewer while the raster sits on the blue gate.
    ctx.rotate(sheet.angle);
    // The chapter-three mosaic marker uses this 305px glyph and 12px stroke together.
    const scale = 139 / 305 * (.91 + .09 * question);
    ctx.scale(scale, scale);
    ctx.font = 'bold 305px Arial';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    const bounds = ctx.measureText('?');
    const baseline = (bounds.actualBoundingBoxAscent - bounds.actualBoundingBoxDescent) / 2;
    ctx.strokeStyle = '#182029';
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    ctx.lineWidth = 12;
    ctx.strokeText('?', 0, baseline);
    ctx.fillStyle = 'white';
    ctx.fillText('?', 0, baseline);
    ctx.restore();
  }
  ctx.restore();
}
