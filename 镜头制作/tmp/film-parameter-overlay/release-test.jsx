(function(){var s=app.project.activeSequence,tr=s.videoTracks[1];if(s.videoTracks.numTracks!==6||tr.clips.numItems!==1)throw Error('不符');
var c=tr.clips[0],item=c.projectItem;if(c.start.ticks/4233600000!==110695||item.getMediaPath().indexOf('v3.3场景参数')<0)throw Error('非测试素材');
var bin=app.project.rootItem.createBin('参数样帧临时导入');item.moveBin(bin);c.remove(false,false);if(tr.clips.numItems!==0)throw Error('试片未移除');bin.deleteBin();return tr.clips.numItems;})()
