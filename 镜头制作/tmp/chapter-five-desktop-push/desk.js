const desktopFrame = (() => {
  const options = {params:{R:2, a:1, h:.45}, local:0, shot:{duration:54}};
  const g = PortalPaperFilm.geometry(options.params);
  const size = Math.max(1, g.X / 3.6);
  // Carry over both worldlines from the standing camera in the v3.3 scene.
  // Its X, -Z and Y axes map to the tabletop's right, depth and height.
  const unit = (1.13/size)/2;
  const toDesk = ([x,y,z]) => [unit*(x-1.3), 1.1-unit*z, .026+unit*(y+3.5)];
  const omega = .30/1.72, railYaw = -.38;
  const railPeriod = (2*Math.PI/omega)*(1.78/2.22);
  const rad = Math.PI/180, distance = 15.45, elevation = 36*rad;
  const focus = [0,1.1,1.27];
  return frame => {
    const az = (8+.75*frame/60)*rad;
    const r = distance*Math.cos(elevation);
    const eye = [focus[0]+r*Math.sin(az), focus[1]-r*Math.cos(az), focus[2]+distance*Math.sin(elevation)];
    const n = frame+1, u = Math.min(n/24,1);
    const resumed = 24*(u**6-3*u**5+2.5*u**4)+Math.max(0,n-24);
    const sec = lastGateTime+gateRate*(.085*n+.915*resumed)/60;
    const phi = omega*sec, dz = -1.92*Math.cos(2*Math.PI*sec/railPeriod);
    const a = toDesk([-3.560881+1.72*Math.cos(phi),-.38,2.228166-1.72*Math.sin(phi)]);
    const b = toDesk([6.65+dz*Math.sin(railYaw),-.12,-2.75+dz*Math.cos(railYaw)]);
    const canvas = drawDeskDoors([a,b], [phi,railYaw], eye, focus, 0);
    return canvas.toDataURL('image/jpeg', .98).split(',')[1];
  };
})();
