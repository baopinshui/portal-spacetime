(function(){var s=app.project.activeSequence,T=4233600000,step=new Time();step.ticks=String(T);
var tr=s.videoTracks[1],mute=tr.isMuted(),pos=s.getPlayerPosition().ticks;if(mute)throw Error('参数轨处于静音');
var list=[2560,2610,2670,49578,49728,50034,54281,91037,91045,91077,91081,93017,104470,111186];
app.enableQE();var q=qe.project.getActiveSequence();
try{for(var j=0;j<2;j++){tr.setMute(j===0?1:0);for(var i=0;i<list.length;i++){var t=new Time();t.ticks=String(list[i]*T);s.setPlayerPosition(t.ticks);$.sleep(130);q.exportFramePNG(t.getFormatted(step,108),File('D:/传送门/tmp/film-parameter-overlay/'+(j===0?'before-':'after-')+list[i]+'.png').fsName);}}}
finally{tr.setMute(0);s.setPlayerPosition(pos);}return list.length;})()
