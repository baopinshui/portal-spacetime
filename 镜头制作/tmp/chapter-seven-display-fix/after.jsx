(function(){
    var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/chapter-seven-display-fix/';
    var projectFile=File('D:/传送门/剪辑/传送门.prproj');
    if(!s||s.name!=='传送门'||p.path!==projectFile.fsName||Number(s.timebase)!==T)throw Error('不在指定序列');
    function read(file){file.encoding='UTF-8';if(!file.open('r'))throw Error('读取失败');var x=JSON.parse(file.read());file.close();return x;}
    function time(k){var t=new Time();t.ticks=String(k*T);return t;}
    var rows=read(File(dir+'manifest.json')),tag='AFTER',post=tag==='AFTER',notes=[],marks=[109283,111780,113147,113175,113306,113583,113910,114260,114310,114600,115205,116076,116114,116992,117250,117535,117680,117855,118028,118211,118528,118927,119250,119590,120330,120487,120540];
    app.enableQE();var q=qe.project.getActiveSequence();
    for(var j=0;j<rows.length;j++){
        var r=rows[j],cs=s.videoTracks[r[0]].clips,expected=File(r[post?5:4]).fsName,found=0;
        for(var i=0;i<cs.numItems;i++){
            var c=cs[i];if(Math.round(Number(c.start.ticks)/T)!==r[1])continue;
            if(c.projectItem.getMediaPath()!==expected || Math.round(Number(c.end.ticks)/T)!==r[2]||Math.round(Number(c.inPoint.ticks)/T)!==r[3]||Math.round(Number(c.outPoint.ticks)/T)!==r[3]+r[2]-r[1])throw Error('剪点或素材改变 '+r[1]);
            notes.push([r[1],c.projectItem.nodeId,c.projectItem.getMediaPath()]);found++;
        }
        if(found!==1)throw Error('缺少剪辑 '+r[1]);
    }
    var dest=Folder(dir+tag);if(!dest.exists)dest.create();
    for(var k=0;k<marks.length;k++)q.exportFramePNG(time(marks[k]).getFormatted(time(1),108),File(dest.fsName+'/f'+marks[k]+'.png').fsName);
    var out=File(dir+tag+'/sources.json');out.encoding='UTF-8';out.open('w');out.write(JSON.stringify(notes));out.close();
    return '核对 '+notes.length+' 段，导出 '+marks.length+' 帧';
})()

