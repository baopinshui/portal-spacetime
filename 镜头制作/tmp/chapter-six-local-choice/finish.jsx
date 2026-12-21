(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-six-local-choice/',base='D:/传送门/剪辑/视频/';
 var project=File('D:/传送门/剪辑/传送门.prproj'),backup=File(dir+'before-final.prproj');
 if(!s||s.name!=='传送门'||Number(s.timebase)!==T||p.path!==project.fsName)throw Error('工程或序列有变');
 var f=File(dir+'edits.json');f.encoding='UTF-8';
 if(!f.open('r'))throw Error('无法读取素材表');var rows=eval('('+f.read()+')');f.close();
 var start=99946;
 function fx(clip,name){for(var j=0;j<clip.components.numItems;j++){var f=clip.components[j];if(f.matchName===name)return f;}throw Error('Effect '+name);}
 function time(ticks){var t=new Time();t.ticks=String(ticks);return t;}
 function key(c,p,k,v){var t=time(Number(c.inPoint.ticks)+(start+k-c.start.ticks/T)*T);
   if(!p.isTimeVarying())p.setTimeVarying(true);p.addKey(t);p.setValueAtKey(t,v,false);}
 function blend(x){return x*x*x*(10+x*(-15+6*x));}
 function curve(c,p,keys){
   var j,k;
   for(j=0;j<keys.length;j++){var r=keys[j];key(c,p,r[0],r[1]);if(j===keys.length-1)break;
     var n=keys[j+1];if(String(n[1])===String(r[1]))continue;
     for(k=r[0]+5;k<n[0];k+=5){var u=blend((k-r[0])/(n[0]-r[0]));
        var v=r[1] instanceof Array?[r[1][0]+(n[1][0]-r[1][0])*u,r[1][1]+(n[1][1]-r[1][1])*u]:r[1]+(n[1]-r[1])*u;
        key(c,p,k,v);
     }
   }
 }
 function alpha(c,ks){curve(c,fx(c,'AE.ADBE Opacity').properties[0],ks);}
 function alpha(c,ks){curve(c,fx(c,'AE.ADBE Opacity').properties[0],ks);}
 function place(c,a,b,x){
    var m=fx(c,'AE.ADBE Motion').properties;
    curve(c,m[0],[[a,[.5,.5]],[b,[x/1920,525/1080]]]);
    curve(c,m[1],[[a,100],[b,60]]);
 }

 var work=[],pos=s.getPlayerPosition().ticks;
 for(var j=0;j<rows.length;j++){
    var row=rows[j],old=File(base+row[2]),fresh=File(base+row[3]),target=null,uses=0;
    if(!fresh.exists)throw Error('缺少 '+row[3]);
    for(var q=0;q<p.sequences.numSequences;q++){var seq=p.sequences[q];
      for(var v=0;v<seq.videoTracks.numTracks;v++){var tr=seq.videoTracks[v];
        for(var n=0;n<tr.clips.numItems;n++){var c=tr.clips[n];
          if(!c.projectItem||c.projectItem.getMediaPath()!==old.fsName)continue;
          uses++;if(seq.sequenceID===s.sequenceID&&v===(row[0]===99946?0:4)&&c.start.ticks/T===row[0]&&c.end.ticks/T===row[1]&&
                         c.inPoint.ticks/T===0&&c.outPoint.ticks/T===row[1]-row[0])target=c;
    }}}
    if(uses!==1||!target||!target.projectItem.canChangeMediaPath())throw Error('剪辑点或素材使用情况有变 '+row[2]);
    work.push([target,old,fresh,row,target.projectItem.name,target.name]);
 }
 if(backup.exists)throw Error('本次备份已存在');
 function save(){var result=p.save();if(result!==0&&result!==true)throw Error('工程保存失败');}
 save();if(!project.copy(backup.fsName))throw Error('备份失败');
 var done=[];
 try{
   for(var j=0;j<work.length;j++){var item=work[j],c=item[0],it=c.projectItem,row=item[3];done.push(item);
     it.changeMediaPath(item[2].fsName,true);
     if(it.getMediaPath()!==item[2].fsName||c.end.ticks/T!==row[1]||it.getOutPoint(1).ticks/T!==row[1]-row[0])throw Error('重连异常 '+row[3]);
     it.name=row[3];if(item[5]===row[2])c.name=row[3];
   }
   var placed=[];
   for(var i=1;i<=3;i++){var clips=s.videoTracks[i].clips,f=[0,99946,100554,100381][i];
       for(var j=0;j<clips.numItems;j++)if(clips[j].start.ticks/T===f&&clips[j].end.ticks/T===102684)placed[i]=clips[j];
       if(!placed[i])throw Error('回顾画面缺少轨道 '+i);
   }
   var fades=[[1072,100],[1103,33],[1715,33],[1748,0],[2084,0],[2136,100],[2696,100],[2737,0]];
   alpha(placed[1],[[0,0],[32,100]].concat(fades));
   alpha(placed[2],[[608,0],[627,100]].concat(fades));
   alpha(placed[3],[[435,100],[603,100],[619,0],[698,0],[733,100]].concat(fades));
   s.setPlayerPosition(pos);save();
 }catch(err){
   for(var j=done.length-1;j>=0;j--){var item=done[j],c=item[0],it=c.projectItem;it.changeMediaPath(item[1].fsName,true);it.name=item[4];c.name=item[5];}
   s.setPlayerPosition(pos);save();throw err;
 }
 return 'Relinked '+done.length+' media. Playhead '+s.getPlayerPosition().ticks/T;
})();
