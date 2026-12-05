const maskDoc=PortalEmbeddingModel.validate(portalEmbedding.document());
const pair=document.createElement('canvas');pair.width=1920;pair.height=1080;
const ctx=pair.getContext('2d',{alpha:false});
window.maskAt=n=>{
 const f=PortalEmbeddingModel.sample(maskDoc,n/60);
 window.legacy=true;ctx.globalCompositeOperation='copy';ctx.drawImage(PortalPaperRender.frame(1920,1080,f),0,0);
 window.legacy=false;ctx.globalCompositeOperation='difference';ctx.drawImage(PortalPaperRender.frame(1920,1080,f),0,0);
 return pair.toDataURL('image/png').split(',')[1];
};
