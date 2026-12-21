(function(){
 var root='D:/传送门/',base=root+'剪辑/视频/',p=app.project,s=p.activeSequence,T=4233600000,a=89195,b=90098;
 var project=File(root+'剪辑/传送门.prproj'),bk=File(root+'tmp/chapter-six-memory-question/before.prproj');
 var oldName='第六节_门面和乐与参考时钟提示.png',newName='第六节_记忆性与和乐的短提示.png',gradName='第六节_参考时钟提示上方渐变暗底.png';
 var old=File(base+oldName),fresh=File(base+newName);
 function save(){var r=p.save();if(r!==0&&r!==true)throw Error('保存失败');}
 if(!s||s.name!=='传送门'||p.path!==project.fsName||Number(s.timebase)!==T||bk.exists||!fresh.exists)throw Error('工程或素材有变');
 function find(v,path){
   var clips=s.videoTracks[v].clips;
   for(var i=0;i<clips.numItems;i++){var c=clips[i];if(c.start.ticks/T===a&&c.end.ticks/T===b&&c.projectItem.getMediaPath()===path)return c;}
   throw Error('未找到原提示或渐变');
 }
 var tip=find(2,old.fsName),grad=find(1,File(base+gradName).fsName),item=tip.projectItem,uses=0,cti=s.getPlayerPosition().ticks;
 for(var q=0;q<p.sequences.numSequences;q++){var sq=p.sequences[q];for(var v=0;v<sq.videoTracks.numTracks;v++){
   var clips=sq.videoTracks[v].clips;for(var j=0;j<clips.numItems;j++)if(clips[j].projectItem&&clips[j].projectItem.nodeId===item.nodeId)uses++;
 }}
 if(uses!==1||!item.canChangeMediaPath())throw Error('素材引用状态有变');
 save();if(!project.copy(bk.fsName))throw Error('备份失败');
 var oldItem=item.name,oldClip=tip.name,out=tip.outPoint.ticks,removed=false;
 var gradient=grad.projectItem,fade=grad.components[0].properties[0],ks=fade.getKeys(),keys=[];
 for(j=0;j<ks.length;j++)keys.push([ks[j],fade.getValueAtTime(ks[j])]);
 try{
   item.changeMediaPath(fresh.fsName,true);
   if(item.getMediaPath()!==fresh.fsName||tip.end.ticks/T!==b||tip.outPoint.ticks!==out)throw Error('短提示剪辑点异常');
   item.name=newName;tip.name=newName;
   grad.remove(false,false);removed=true;
   s.setPlayerPosition(cti);save();
 }catch(err){
   if(removed){
      s.videoTracks[1].overwriteClip(gradient,String(a*T));var cs=s.videoTracks[1].clips;
      for(j=0;j<cs.numItems;j++)if(cs[j].start.ticks/T===a&&cs[j].projectItem.nodeId===gradient.nodeId){
          var t=new Time();t.ticks=String(b*T);cs[j].end=t;
          var restored=cs[j].components[0].properties[0];restored.setTimeVarying(true);
          for(var k=0;k<keys.length;k++){restored.addKey(keys[k][0]);restored.setValueAtKey(keys[k][0],keys[k][1],false);}break;
      }
   }
   item.changeMediaPath(old.fsName,true);item.name=oldItem;tip.name=oldClip;s.setPlayerPosition(cti);save();throw err;
 }
 return 'Installed short tip and removed gradient '+a+' '+b;
})();
