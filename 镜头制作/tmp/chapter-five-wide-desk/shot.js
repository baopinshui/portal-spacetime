const makePaperFrame = (() => {
  const width = 1920, height = 1080;
  const frame = document.createElement('canvas');
  frame.width = width;
  frame.height = height;
  const ctx = frame.getContext('2d', {alpha:false});
  const ease = (k, start, end) => {
    const t = Math.min(1, Math.max(0, (k-start)/(end-start)));
    return t*t*t*(10+t*(-15+6*t));
  };
  const rad = Math.PI / 180;
  const target = [0,1.1,1.27];
  const radius = 15.45*Math.cos(36*rad);
  const elevation = 15.45*Math.sin(36*rad);
  const angleTravel = t => .64*t + (2.15-.64)*1.8*(-Math.expm1(-t/1.8));
  // The approved wide view in section one, aligned to the paper's reveal.
  const referenceAzimuth = -4 + 2.15*476/60;
  const startAzimuth = referenceAzimuth - angleTravel((151+145)/60);
  const opts = {params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
  return k => {
    const desk = document.getElementById('cleanDesk').contentWindow;
    const t = (151+k)/60;
    const az = (startAzimuth+angleTravel(t))*rad;
    const eye = [target[0]+radius*Math.sin(az),target[1]-radius*Math.cos(az),target[2]+elevation];
    const doors = 1-ease(k, 45, 89);
    const sheet = ease(k, 90, 145);
    ctx.globalAlpha = 1;
    if (doors > 0) ctx.drawImage(drawDeskDoors(291+k, eye, target),0,0);
    if (doors < 1) {
      desk.filmCamera = {eye:deskWorld(eye),target:deskWorld(target),fov:37};
      desk.paperState = {fold:0,cut:0,arc:0,sweep:0,guide:0,ink:0,softPaper:1,lift:.91};
      if (sheet < 1) {
        desk.showPaper = false;
        ctx.globalAlpha = 1-doors;
        ctx.drawImage(desk.PortalPaperRender.frame(width,height,opts),0,0);
      }
      if (sheet > 0) {
        desk.showPaper = true;
        ctx.globalAlpha = sheet;
        ctx.drawImage(desk.PortalPaperRender.frame(width,height,opts),0,0);
      }
    }
    ctx.globalAlpha = 1;
    return frame.toDataURL('image/jpeg',.975).split(',')[1];
  };
})();
