(()=>{
const d=portalDebug,gl=d.gl;
gl.getExtension('EXT_color_buffer_float');
const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,1920,1080);
const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,0);gl.bindFramebuffer(gl.FRAMEBUFFER,null);
function shot(c,t,original,objects=true){
 const a=flight(c);if(original){delete a.mouths[1].pulse;a.mouths[1].weylScale=.5;}
 if(!objects)a.objects=[];
 a.camera=cameraAt(t,c);
 d.setScene(a);d.setPaused(true);
 return [d.camera.E,d.camera.coordinateTime,d.getState().settings.budget];
}
function probe(debug,x,y,w=1,h=1,settings={},off=[0,0],size=[1920,1080]){
 const rect=[x,1079-y-h+1,w,h];
 d.setSettings({...settings,debug});
 gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
 d.renderOnce({size,rect,origin:off});
 const pix=new Float32Array(w*h*4);gl.readPixels(...rect,gl.RGBA,gl.FLOAT,pix);
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);
 const e=gl.getError();if(e)throw Error('GL '+e);
 return function(px=x,py=y){const z=(px-x+(y+h-1-py)*w)*4;return [...pix.subarray(z,z+4)]}
}
function row(y,x0,x1){
 const len=x1-x0+1,g=[0,1,5,6,7].map(i=>probe(i,x0,y,len));
 const rows=[];
 for(let x=x0;x<=x1;x++){
  const [rgb,events,status,X,K]=g.map(f=>f(x));
  rows.push({x,y,rgb:rgb.slice(0,3).map(v=>Math.round(v*255)),n:Math.round(events[1]*12),rim:Math.round(events[0]*2048),err:Math.round(status[0]*255),iters:Math.round(status[1]*255),X,K});
 }
 return rows;
}
function changeBands(rows){
 const out=[];let prev;for(const r of rows){
 const key=[r.rgb.every(v=>!v)?'B':r.rgb.every(v=>v===255)?'W':r.rgb[2]===0?'R':'C',r.n,!!r.rim,r.err].join(':');
 if(prev!==key){out.push([r.x,key,+(-r.K[0]).toFixed(4),r.rgb[0]]);prev=key}
 }
 return out;
}
Object.assign(window,{shot,probe,row,changeBands});
})();
