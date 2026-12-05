(function(){var p=app.project,s=p.activeSequence,T=Number(s.timebase),edits=[["第二节_锥形奇点与局部展开",26836,27088],["第二节_二维束缚测地线与门内临界像",27088,27578]],base='D:/传送门/剪辑/视频/',done=[];
if(p.path!==File("D:/传送门/剪辑/传送门.prproj").fsName||s.name!=="传送门"||T!==4233600000)throw Error("wrong project");
for(var i=0;i<edits.length;i++){var e=edits[i],old=File(base+e[0]+'_桌面俯视.mp4').fsName,newFile=File(base+e[0]+'_局部取下展开.mp4'),hit=null,count=0;
for(var k=0;k<s.videoTracks.numTracks;k++){var cs=s.videoTracks[k].clips;for(var j=0;j<cs.numItems;j++){var c=cs[j];if(c.projectItem.getMediaPath()===old){count++;if(k===0&&c.start.ticks/T===e[1]&&c.end.ticks/T===e[2])hit=c;}}}
if(count!==1||!hit||!newFile.exists||!hit.projectItem.canChangeMediaPath())throw Error("unexpected media: "+e[0]);e.push(hit.projectItem,old,newFile.fsName);}
try{for(var i=0;i<edits.length;i++){var e=edits[i];e[3].changeMediaPath(e[5],true);done.push(e);if(e[3].getMediaPath()!==e[5])throw Error("relink failed");}var result=p.save();if(result!==true&&result!==0)throw Error("save failed");return "verified both clips";}catch(err){for(var j=done.length-1;j>=0;j--)done[j][3].changeMediaPath(done[j][4],true);throw err;}
})();
