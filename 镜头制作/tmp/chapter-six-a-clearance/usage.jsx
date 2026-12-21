(function(){
 var p=app.project;
 var files=['第六节_拉近至A门正面.mp4','第六节_A门正面近距绕拍_蓝移.mp4','第六节_A门正面近距绕拍_红移.mp4'];
 if(!p||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName)throw Error('Project changed');
 for(var i=0;i<files.length;i++)if(p.rootItem.findItemsMatchingMediaPath(File('D:/传送门/剪辑/视频/'+files[i]).fsName,1).length)return 'In use';
 return 'Unused';
})();
