(function(){
 var p=app.project,s=p.activeSequence,T=Number(s.timebase),v=s.videoTracks[0],a=27948,cut=50,extra=72,total=311;
 var next=File("D:/传送门/剪辑/视频/第三节_惯性门迎面驶近.mp4"),old=File("D:/传送门/剪辑/视频/第三节_门的惯性运动_标题慢读.mp4");
 if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000||!next.exists)throw Error("工程或视频有变");
 function at(n){for(var j=0;j<v.clips.numItems;j++){var c=v.clips[j];if(c.start.ticks/T===n)return c;}return null;}
 function pos(n){var t=new Time();t.ticks=String(n*T);return t;}
 function isClip(c,path,d,in0){return c&&c.projectItem.getMediaPath()===path&&Number(c.end.ticks)-Number(c.start.ticks)===d*T&&Number(c.inPoint.ticks)===in0*T&&Number(c.outPoint.ticks)===(in0+d)*T;}
 if(!isClip(at(a),old.fsName,total,0))throw Error("原章节位置或入出点变化");
 var found=p.rootItem.findItemsMatchingMediaPath(next.fsName,1);
 if(!found||!found.length){p.importFiles([next.fsName],true,p.rootItem,false);found=p.rootItem.findItemsMatchingMediaPath(next.fsName,1);}
 var item=found[0];item.setOutPoint(pos(extra).seconds,1);
 if(Number(item.getOutPoint(1).ticks)!==T*extra)throw Error("插入长度有误");
 s.insertClip(item,pos(a),0,0);
 if(!isClip(at(a),next.fsName,extra,0)||!isClip(at(a+extra),old.fsName,total,0))throw Error("插入结果需要核查");
 item.setOutPoint(pos(cut+extra).seconds,1);
 v.overwriteClip(item,String(T*a));
 if(!isClip(at(a),next.fsName,extra+cut,0)||!isClip(at(a+cut+extra),old.fsName,total-cut,cut))throw Error("拼接入出点需要核查");
 var ok=p.save();if(ok!==true&&ok!==0)throw Error("保存失败");return [a,a+extra+cut,a+extra+total].join(" / ");
})();
