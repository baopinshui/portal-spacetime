const tests=await ev(()=>{
 const d=portalDebug,gl=d.gl,sz=[gl.drawingBufferWidth,gl.drawingBufferHeight],view={size:sz,rect:[960,540,1,1],origin:[0,0]},$=id=>document.getElementById(id);
 d.setPaused(true);d.setSettings({colorShift:true,doppler:false,shiftDisplayLimit:2,shiftTraceLimit:8,shiftCutoff:true});
 const a=new Uint8Array(4),read=(x=960,y=540)=>{d.renderOnce({...view,rect:[x,y,1,1]});gl.readPixels(x,y,1,1,gl.RGBA,gl.UNSIGNED_BYTE,a);return [...a].slice(0,3)};
 d.setCamera({mode:'static',state:{q:[0,1,10],chart:0,ruler:1},forward:[0,.1,1],up:[0,1,0],coordinateTime:0});
 const gradient=[];
 for(let D of [1/16,1/8,1/4,1/2,1/1.25,1,1.25,2,4,8,16]){
   d.camera.state.ruler=D;gradient.push([D,read()]);
 }
 const result={gradient};
 d.setSettings({shiftCutoff:false});result.no=[read()];d.camera.state.ruler=1/16;result.no.push(read());
 $('shiftCutoff').click();$('shiftTraceLimit').value=32;$('shiftTraceLimit').onchange();$('shiftDisplayLimit').value='1.8';$('shiftDisplayLimit').onchange();
 $('brightnessMin').value=.2;$('brightnessMin').onchange();const doc=d.getState();d.setScene(doc);result.roundTrip=[d.getState().settings.shiftDisplayLimit,d.getState().settings.shiftTraceLimit,d.getState().settings.shiftCutoff,d.camera.state.ruler];
 $('shiftTraceLimit').value='1.2';$('shiftTraceLimit').onchange();result.bad=[$('shiftTraceLimit').value,d.getState().settings.shiftTraceLimit];
 $('benchFixed').click();d.setPaused(true);d.camera.coordinateTime=d.proper.tracks[1].cycleDelta[0]*2/3;
 const check=(x,y)=>{let samples=[];for(const opt of [false,true]){
   d.setSettings({debug:0,colorShift:true,doppler:false,shiftDisplayLimit:2,shiftTraceLimit:8,shiftCutoff:opt});
   const rgb=read(x,y);d.setSettings({debug:5});const status=read(x,y);samples.push({opt,rgb,status});
 }return samples;};
 result.early=check(1120,540);d.setSettings({rayMix:1});result.space=check(1120,540);d.setSettings({rayMix:0,debug:0});
 $('shiftRange').scrollIntoView({block:'center'});return {...result,error:gl.getError()};
});console.log(JSON.stringify(tests));
await save(f+'freq');
