(function(){var p=app.project,s=p.activeSequence,root=p.rootItem,tr=s.videoTracks[1],bin,allowed={},rm=[];
for(var i=0;i<tr.clips.numItems;i++)allowed[tr.clips[i].projectItem.nodeId]=true;
for(i=0;i<root.children.numItems;i++)if(root.children[i].name==='v3.3 场景参数')bin=root.children[i];
if(!bin)throw Error('找不到素材箱');
for(i=0;i<bin.children.numItems;i++){var it=bin.children[i];if(!allowed[it.nodeId]){if(it.getMediaPath().indexOf('v3.3场景参数')<0)throw Error('外部素材');rm.push(it);}}
if(rm.length){var trash=root.createBin('参数排版试片');for(i=0;i<rm.length;i++)rm[i].moveBin(trash);trash.deleteBin();}
if(bin.children.numItems!==tr.clips.numItems)throw Error('引用数不符');p.save();return bin.children.numItems;})()
