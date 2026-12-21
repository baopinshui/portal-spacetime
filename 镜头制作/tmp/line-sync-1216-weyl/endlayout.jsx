(function(){
 var test=File('D:/传送门/tmp/line-sync-1216-weyl/layout-test.prproj'),main=File('D:/传送门/剪辑/传送门.prproj');
 if(app.project.path!==test.fsName)throw Error('not test '+app.project.path);
 app.project.closeDocument(0,0);
 return 'CLOSED TEST, active='+app.project.path;
})()