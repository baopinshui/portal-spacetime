const out=document.createElement('canvas');out.width=1920;out.height=1080;
const ctx=out.getContext('2d',{alpha:false});
const smoother=x=>{let u=Math.min(1,Math.max(0,x));return u*u*u*(10+u*(-15+6*u));};
window.addEventListener('load',()=>{
  const desk=document.querySelector('#desk').contentWindow, doors=document.querySelector('#field').contentWindow;
  window.readyToRender=typeof desk.limitFrame==='function' && typeof doors.fieldFrame==='function';
  if(!window.readyToRender){window.failReason='Missing shot renderer';return;}
  let still,stillKey='';
  desk.shotSubject='belt';desk.shotSpin=desk.DiracBelt.angle(698);
  window.shotFrame=k=>{
    const enter=smoother(k/47),expand=smoother((k-167)/58);
    const width=960+Math.round(960*expand),edge=Math.round(960*enter)+width-960;
    if(edge<1920)ctx.drawImage(desk.limitFrame(2513+k),Math.round(edge/2),0);
    if(edge>0){
      const key=k<226?String(width):'live'+k;
      if(stillKey!==key){still=doors.fieldFrame(k,width,expand);stillKey=key;}
      ctx.drawImage(still,edge-width,0);
      if(edge<1920){
        const alpha=enter*(1-smoother((edge-1880)/40));
        ctx.fillStyle='rgba(255,255,255,'+alpha+')';ctx.fillRect(edge-2,0,4,1080);
      }
    }
    return out.toDataURL('image/jpeg',.974).split(',')[1];
  };
});
