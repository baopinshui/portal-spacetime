(function(){var p=app.project,s=p.activeSequence,T=4233600000;if(!s||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||s.name!=='传送门'||Number(s.timebase)!==T)throw Error('工程或序列不符');var r=p.save();if(r!==true&&r!==0)throw Error('不能保存');var a=[s.getPlayerPosition().ticks/T],out=[];for(var j=0;j<s.videoTracks.numTracks;j++){var tr=s.videoTracks[j];for(var i=0;i<tr.clips.numItems;i++){var c=tr.clips[i];if(c.start.ticks/T<85000&&c.end.ticks/T>83000)out.push([j,c.name,c.start.ticks/T,c.end.ticks/T,c.inPoint.ticks/T,c.outPoint.ticks/T]);}}var f=File('D:/传送门/tmp/chapter-six-uniform-return/live.txt');f.encoding='UTF-8';f.open('w');f.write(a[0]+'\n');for(var k=0;k<out.length;k++)f.writeln(out[k].join('|'));f.close();return 'Playhead '+a[0];})();



