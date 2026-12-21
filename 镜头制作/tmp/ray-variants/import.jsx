(function(){
 var p=app.project,s=p.activeSequence,dir='D:/传送门/剪辑/视频/水平直径剖面备选/',names=['A层半透明','整张纸半透明','抬纸仰视B层'];
 if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门')throw Error('未打开目标工程');
 var binName='水平直径剖面备选',bin=null,root=p.rootItem;
 for(var j=0;j<root.children.numItems;j++){var child=root.children[j];if(child.name===binName&&child.type===ProjectItemType.BIN)bin=child;}
 for(var k=0;k<names.length;k++){if(!File(dir+names[k]+'.mp4').exists)throw Error('缺少样片');}
 if(!bin)bin=root.createBin(binName);
 function contains(path){for(var j=0;j<bin.children.numItems;j++){var item=bin.children[j];if(item.getMediaPath()===path)return true;}return false;}
 for(var i=0;i<names.length;i++){var path=File(dir+names[i]+'.mp4').fsName;
 if(!contains(path)&&!p.importFiles([path],true,bin,false))throw Error('无法导入 '+names[i]);
 if(!contains(path))throw Error('核对素材箱失败 '+names[i]);}
 var status=p.save();if(status!==true&&status!==0)throw Error('保存失败');return bin.name+' | '+names.join(' | ');
})();
