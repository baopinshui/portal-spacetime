(function(){var path=File('D:/传送门/剪辑/传送门.prproj').fsName;
if(app.projects.numProjects===0){app.openDocument(path,true,true,true,true);}
return app.projects.numProjects+' '+(app.projects.numProjects?app.project.path:'');})()
