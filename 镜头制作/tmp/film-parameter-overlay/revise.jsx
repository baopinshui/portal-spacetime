(function(){var p=app.project,s=p.activeSequence,tr=s.videoTracks[1],T=4233600000;
var f=File('D:/传送门/tmp/film-parameter-overlay/replaced.json');f.encoding='UTF-8';f.open('r');var rows=JSON.parse(f.read());f.close();var del=[];
for(var j=0;j<rows.length;j++){var a=rows[j],ok=false;for(var i=0;i<tr.clips.numItems;i++){var c=tr.clips[i];if(c.start.ticks/T===a.a && c.end.ticks/T===a.b && c.projectItem.getMediaPath()===File(a.path).fsName){del.push(c);ok=true;break;}}if(!ok)throw Error('修改目标已经改变 '+a.a);}
for(j=del.length-1;j>=0;j--)del[j].remove(false,false);return del.length;})()
