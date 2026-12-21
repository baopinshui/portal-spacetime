(function(){var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/film-parameter-overlay/';
if(s.name!=='传送门'||s.videoTracks.numTracks!==6||s.videoTracks[0].clips.numItems!==266||!File(dir+'before.prproj').exists)throw Error('时间线状态变化');
var path=File(dir+'manifest.json');path.encoding='UTF-8';path.open('r');var plan=JSON.parse(path.read());path.close();
var test=TEST_MODE,tr=s.videoTracks[1],count=0,bin,root=p.rootItem,binName='v3.3 场景参数';
for(var j=0;j<root.children.numItems;j++)if(root.children[j].name===binName)bin=root.children[j];
if(!bin)bin=root.createBin(binName);
var jobs=[],files=[],items={},existing={};
for(j=0;j<tr.clips.numItems;j++)existing[tr.clips[j].start.ticks/T]=tr.clips[j];
for(j=0;j<plan.length;j++){var a=plan[j];if(test&&a.i!==262)continue;
 var v=s.videoTracks[0].clips[a.i];if(!v||v.start.ticks/T>a.a||v.end.ticks/T<a.b)throw Error('主轨剪辑点变化 '+a.a);
 var f=File(a.path);if(!f.exists)throw Error('缺少文件 '+a.path);
 if(!root.findItemsMatchingMediaPath(f.fsName,1).length)files.push(f.fsName);
 jobs.push(a);}
if(files.length&&!p.importFiles(files,true,bin,false))throw Error('导入失败');
for(j=0;j<jobs.length;j++){a=jobs[j];var found=root.findItemsMatchingMediaPath(File(a.path).fsName,1);if(found.length!==1)throw Error('素材匹配失败 '+a.a);var item=found[0];
 if(a.b-a.a===1 && item.getOutPoint(1).ticks/T>1){var one=new Time();one.ticks=String(Number(item.getInPoint(1).ticks)+T);item.setOutPoint(one.seconds,1);} if(Math.abs((item.getOutPoint(1).ticks-item.getInPoint(1).ticks)/T-(a.b-a.a))>0.01)throw Error('源帧数不正确 '+a.a+' '+item.getOutPoint(1).ticks/T);
 items[a.a]=item;}
for(j=0;j<jobs.length;j++){a=jobs[j];item=items[a.a];var c=existing[a.a];
 if(c){if(c.projectItem.nodeId!==item.nodeId||c.end.ticks/T!==a.b)throw Error('目标轨已有不同素材 '+a.a);}
 else{tr.overwriteClip(item,String(a.a*T));c=null;for(var k=0;k<tr.clips.numItems;k++){var z=tr.clips[k];if(z.start.ticks/T===a.a){c=z;break;}}
 if(!c||c.end.ticks/T!==a.b)throw Error('落点失败 '+a.a);}
 var b=a.box,ps=c.components[1].properties,xx=(b[0]+b[2]/2)/1920,yy=(b[1]+b[3]/2)/1080;
 if(c.components[1].matchName!=='AE.ADBE Motion')throw Error('缺少运动组件');
 ps[0].setValue([xx,yy],false);ps[1].setValue(100,false);count++;}
if(!test&&tr.clips.numItems!==jobs.length)throw Error('目标轨条数不合');
var r=p.save();if(r!==true&&r!==0)throw Error('保存失败');return count+' graphics placed';})()

