window.renderPaper=function() {
  const options={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
  const geo=PortalPaperFilm.geometry(options.params);
  const scale=Math.max(1,geo.X/3.6),theta=Math.atan2(-1.13,.08),cs=Math.cos(theta),sn=Math.sin(theta);
  const world=([x,y,z])=>[scale*(x*cs-y*sn),geo.Y+Math.PI*geo.h/2+scale*(x*sn+y*cs),-geo.h-.032+z*scale];
  const sheet={x:.65,y:1,w:5.76,h:6.48,angle:0};
  window.diagramSheet=sheet;
  window.showPaper=false;window.blockScale=0;window.blockState=[];
  const height=10.84,top=.055,fov=40;
  window.filmCamera={eye:world([sheet.x,sheet.y,top+height]),target:world([sheet.x,sheet.y,top]),up:[-sn,cs,0],fov};
  const film=document.createElement('canvas');film.width=1920;film.height=1080;
  const pen=film.getContext('2d',{alpha:false});
  pen.drawImage(PortalPaperRender.frame(1920,1080,options),0,0);
  const zoom=540/(height*Math.tan(fov*Math.PI/360));
  const project=(x,y)=>[960+x*zoom,540-y*zoom];
  pen.lineCap='round';pen.lineWidth=8.5*sheet.w/900*zoom;
  const halfLength=1.02-pen.lineWidth/(4*zoom);
  for(const [y,col] of [[1.15,'#16779d'],[-1.15,'#ae6a0b']]){
    pen.beginPath();pen.moveTo(...project(-halfLength,y));pen.lineTo(...project(halfLength,y));
    pen.strokeStyle=col;pen.stroke();
  }
  return film.toDataURL('image/png').split(',')[1];
};
