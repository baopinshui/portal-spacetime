(function(){
 app.enableQE();
 var s=app.project.activeSequence,q=qe.project.getActiveSequence(),T=Number(s.timebase);
 var marks=[105000,109283,110420,112000,113306,114150,116980,118100,119420,120255];
 var dir='D:/传送门/tmp/chapter-seven-light-audit/', result=[];
 function time(n){var t=new Time();t.ticks=String(n*T);return t;}
 for(var j=0;j<marks.length;j++){
 var n=marks[j], stack=[];
 for(var v=0;v<s.videoTracks.numTracks;v++){
 var tr=s.videoTracks[v],cs=tr.clips;
 for(var i=0;i<cs.numItems;i++){var c=cs[i],a=Math.round(Number(c.start.ticks)/T),b=Math.round(Number(c.end.ticks)/T);
 if(a<=n&&n<b){var fx=[];
 for(var z=0;z<c.components.numItems;z++){var cp=c.components[z], props=[];
 if(cp.matchName==='AE.ADBE Opacity'||cp.displayName==='不透明度'||/Lumetri/i.test(cp.displayName)){
 for(var m=0;m<cp.properties.numItems;m++){var p=cp.properties[m];if(cp.displayName==='不透明度'||/exposure|曝光|active|饱和度|对比度/i.test(p.displayName))try{props.push([p.displayName,String(p.getValue()),p.isTimeVarying()]);}catch(e){}}
 }
 fx.push([cp.displayName,cp.matchName,props]);}
 stack.push([v,a,b,Math.round(Number(c.inPoint.ticks)/T),c.projectItem.getMediaPath(),fx,tr.isMuted()]);
 }}}
 result.push([n,stack]);q.exportFramePNG(time(n).getFormatted(time(1),108),File(dir+'pr-'+n+'.png').fsName);
 }
 var f=File(dir+'layers.json');f.encoding='UTF-8';f.open('w');f.write(JSON.stringify(result));f.close();return s.name;
})()
