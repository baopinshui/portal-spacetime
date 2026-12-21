for(const name of ['passcheck','cut-optics','cut-ui']){
 const file=path.join(__dirname,name+'.js');
 await eval('(async()=>{'+fs.readFileSync(file,'utf8')+'})()');
}
const data=await ev(()=>{
 const d=portalDebug;d.setPaused(true);const table={};
 for(const id of ['showProbe','showPairs','showWeyl']){
  document.getElementById(id).click();
  const s=d.getState();
  const {mouths,settings,camera,params,objects}=s;
  table[id]={mouths,settings,camera,params,objects};
  d.setSettings({rayMix:1,debug:5});d.renderOnce();
  const g=d.gl,pix=new Uint8Array(4*g.drawingBufferWidth*g.drawingBufferHeight);
  g.readPixels(0,0,g.drawingBufferWidth,g.drawingBufferHeight,g.RGBA,g.UNSIGNED_BYTE,pix);
  const c=[0,0,0,0,0];for(let j=0;j<pix.length;j+=4)c[pix[j]]++;
  table[id].space=c;
  d.setSettings({rayMix:0,debug:0});
 }
 return {table,error:d.gl.getError(),log:d.getState().render.errors};
});console.log(JSON.stringify({space:Object.values(data.table).map(x=>x.space),error:data.error,log:data.log}));fs.writeFileSync(path.join(__dirname,'release-passages.json'),JSON.stringify(data));
