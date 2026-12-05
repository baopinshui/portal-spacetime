function renderFilm(frame){
  const geom=PortalStudioCore,{unit,add,sub,mul,dot}=geom;
  const view={eye:[.45,-10.8,6.7],target:[0,.3,1.02],fov:34};
  const cube=[-2.03,.30,.72],half=.50,R=1.21,z=1.275;
  const velocity=.018,offset=(frame-169)*velocity;
  function mouth(c,n){return {c,n,u:[-n[1],n[0],0]};}
  const n=unit([.74,-.67,0]);
  const A=mouth(add([cube[0],cube[1],z],mul(n,offset)),n);
  const B=mouth([2.16,1.12,z],unit([.73,-.68,0]));
  const gates=[A,B];
  function map(p,i){
    const a=gates[i],b=gates[1-i],q=sub(p,a.c);
    return add(b.c,add([0,0,q[2]],add(mul(b.u,-dot(q,a.u)),mul(b.n,-dot(q,a.n)))));
  }
  const layout={gates,cube,half,radius:R,open:1,group:[0,0,1],map};
  const story={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
  window.table=layout;window.tableFrame=frame;window.showPaper=false;
  PORTAL_VIEWS
  return PortalPaperRender.frame(1920,1080,story).toDataURL('image/jpeg',.982).split(',')[1];
}
