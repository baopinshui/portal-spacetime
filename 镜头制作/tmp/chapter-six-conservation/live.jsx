(function(){
 var s=app.project.activeSequence,T=4233600000,r=[],rows=[],step=new Time();step.ticks=String(T);
 for(var j=0;j<s.videoTracks.numTracks;j++){var tr=s.videoTracks[j];for(var i=0;i<tr.clips.numItems;i++){
  var c=tr.clips[i],a=c.start.ticks/T,b=c.end.ticks/T;if((a<96269&&b>94254)||/非惯性门完整度规/.test(c.name)){
    var data=[j,a,b,c.name],t=new Time();t.ticks=String(Number(c.inPoint.ticks)+(Math.min(b-1,Math.max(a,94254))-a)*T);
    for(var n=0;n<c.components.numItems;n++){var fx=c.components[n];if(fx.matchName==='AE.ADBE Motion'){var m=fx.properties;data.push(m[0].getValueAtTime(t),m[1].getValueAtTime(t),m[4].getValueAtTime(t));}if(/完整度规/.test(c.name)&&fx.matchName==='AE.ADBE Opacity'){var p=fx.properties[0];data.push(p.isTimeVarying()?p.getKeys().length:p.getValue());}}
    rows.push(data.join('|'));
  }
 }}
 var t=new Time();t.ticks=String(94254*T);app.enableQE();qe.project.getActiveSequence().exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/chapter-six-conservation/join.png').fsName);
 return rows.join(' / ');
})();
