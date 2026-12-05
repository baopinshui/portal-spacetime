const out=document.createElement('canvas');out.width=1920;out.height=1080;
const ctx=out.getContext('2d',{alpha:false});
window.failReason='';
for(const fr of document.querySelectorAll('iframe'))fr.addEventListener('load',()=>{
  fr.contentWindow.addEventListener('error',e=>window.failReason=e.message);
});
window.addEventListener('load',()=>{
  const left=document.querySelector('#field').contentWindow,right=document.querySelector('#desk').contentWindow;
  window.readyToRender=typeof left.fieldFrame==='function' && typeof right.limitFrame==='function';
  if(!window.readyToRender)window.failReason='field='+typeof left.fieldFrame+',desk='+typeof right.limitFrame;
  window.shotFrame=k=>{
    const t=Math.max(0,Math.min(1,(k-621)/48)),blend=t*t*t*(10.+t*(-15.+6.*t)),edge=Math.round(960*blend);
    const paper=right.limitFrame(k);
    ctx.drawImage(paper,Math.round(edge/2),0);
    if(edge){
      const gates=left.fieldFrame(k);
      ctx.save();ctx.beginPath();ctx.rect(0,0,edge,1080);ctx.clip();ctx.drawImage(gates,edge-960,0);ctx.restore();
      ctx.fillStyle='rgba(255,255,255,'+blend+')';ctx.fillRect(edge-2,0,4,1080);
    }
    return out.toDataURL('image/jpeg',.974).split(',')[1];
  };
});
