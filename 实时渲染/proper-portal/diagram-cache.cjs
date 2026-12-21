// The marker moves with the local portal frame; the explanatory mesh does not.
// Cache its raster pixels as well as its projected vertices. Keep focus-style
// and translucent transitions on the ordinary path (their alpha is per face).
module.exports=h=>{
 const begin=h.indexOf('  // The dark backing belongs to the animated panel'),end=h.indexOf('  const q=P(point);',begin);
 if(begin<0||end<0)throw Error('Diagram background boundary');
 // Text can be unavailable on the first canvas paint while the font loads.
 // Keep two inexpensive labels on the live canvas; cache only mesh pixels.
 const paint=h.slice(begin,end).replace('  if(opts.warp)drawSheetLabels(ctx,P,opts,rect);\n','');
 h=h.slice(0,begin)+`  if(alpha===1&&opts.surfaceStyle!=='focus'){
    let background=panelCache.background;
    if(!background){
      const x=Math.floor(rect.x),y=Math.floor(rect.y),canvas=document.createElement('canvas');
      canvas.width=Math.ceil(rect.x+rect.w)-x;canvas.height=Math.ceil(rect.y+rect.h)-y;
      const layer=canvas.getContext('2d');layer.translate(-x,-y);
      paintPanelBackground(layer,items,P,opts,rect,point,1);
      background=panelCache.background={canvas,x,y};
    }
    ctx.drawImage(background.canvas,background.x,background.y);
  }else paintPanelBackground(ctx,items,P,opts,rect,point,alpha);
  if(opts.warp)drawSheetLabels(ctx,P,opts,rect);
 `+h.slice(end);
 return h.replace('function panel(ctx,polys,rect,opts,point,alpha=1){',`function paintPanelBackground(ctx,items,P,opts,rect,point,alpha){
${paint}}
function panel(ctx,polys,rect,opts,point,alpha=1){`);
};
