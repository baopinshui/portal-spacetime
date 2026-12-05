(function(){
 var p=app.project,s=p.activeSequence,T=4233600000,base='D:/传送门/剪辑/视频/',pr=File('D:/传送门/剪辑/传送门.prproj');
 var old=File(base+'第四节_水平散开汇聚与类空共速.mp4'),fresh=File(base+'第四节_侧视尺缩与0.95c共速悬停.mp4');
 if(!p||p.path!==pr.fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T||!fresh.exists)throw Error('当前工程或素材不符');
 var match=null,count=0;
 for(var h=0;h<p.sequences.numSequences;h++){var sequence=p.sequences[h];for(var k=0;k<sequence.videoTracks.numTracks;k++){var clips=sequence.videoTracks[k].clips;for(var i=0;i<clips.numItems;i++){var c=clips[i];if(c.projectItem.getMediaPath()===old.fsName){count++;if(sequence.sequenceID===s.sequenceID&&k===0)match=c;}}}}
 if(count!==1||!match||!match.projectItem.canChangeMediaPath())throw Error('素材引用不符 '+count);
 var stamp=function(c){return [c.start.ticks,c.end.ticks,c.inPoint.ticks,c.outPoint.ticks].join('/');};
 var times=stamp(match),wanted=[56131*T,57311*T,0,1180*T].join('/');if(times!==wanted)throw Error('剪辑点已变化 '+times);
 var it=match.projectItem,saved=p.save();if((saved!==true&&saved!==0)||!pr.copy('D:/传送门/tmp/spacelike-side-095/before.prproj'))throw Error('保存原工程失败');
 try{it.changeMediaPath(fresh.fsName,true);
 if(it.getMediaPath()!==fresh.fsName||stamp(match)!==times||Number(it.getOutPoint(1).ticks)!==1180*T)throw Error('重链接校验失败');
 s.setPlayerPosition(String((56131+444)*T));var result=p.save();if(result!==true&&result!==0)throw Error('保存失败');
 }catch(e){it.changeMediaPath(old.fsName,true);p.save();throw e;}
 return 'INSTALLED '+it.getMediaPath()+' '+stamp(match);
})();
