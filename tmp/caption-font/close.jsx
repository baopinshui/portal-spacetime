(function(){
 var p=app.project;if(p.path!=File("D:/传送门/剪辑/传送门.prproj").fsName)throw Error("wrong project");
 var saved=p.save();if(saved!==true&&saved!==0)throw Error("save failed");
 p.closeDocument(0,0);return "closed";
})();
