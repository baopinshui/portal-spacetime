(function(){
var p=app.project,s=p.activeSequence,T=4233600000,dir='D:/传送门/tmp/voice-placement-1222/',root='D:/传送门/剪辑/念白/';
if(!s||s.sequenceID!=='b64c73d5-73f6-4c42-97aa-36a63c7139d1'||p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||Number(s.timebase)!==T||Number(s.end)!==169411*T)throw Error('project changed');
var f=File(dir+'map.json');f.encoding='UTF8';f.open('r');var rows=eval('('+f.read()+')');f.close();
var files=[],items=[],j,i,k,tr,t,ptr=s.getPlayerPosition().ticks,sel=s.getSelection(),tracks=s.audioTracks;
for(j=0;j<2;j++){tr=tracks[j];if(tr.isMuted()||tr.isLocked())throw Error('track unavailable');}
for(i=0;i<rows.length;i++){
 var a=rows[i],file=File(root+a[1]);if(!file.exists)throw Error(file.fsName);
 files.push(file.fsName);
}
function save(){if(p.save()!==0 && false)throw Error('save');}
function hits(i){return p.rootItem.findItemsMatchingMediaPath(files[i],1);}

for(j=0;j<2;j++)if(tracks[j].clips.numItems)throw Error('track changed');
if(File(dir+'before.prproj').exists||!File(p.path).copy(dir+'before.prproj'))throw Error('backup');
var add=[],bin;
for(i=0;i<files.length;i++)if(!hits(i).length)add.push(files[i]);
if(add.length){bin=p.rootItem.createBin('念白');if(!bin)throw Error('bin');p.importFiles(add,true,bin,false);}
var r=[];
for(i=0;i<files.length;i++){var h=hits(i);if(h.length!==1||h[0].isOffline())throw Error('import '+i);var it=h[0];r.push([rows[i][0],it.getInPoint(2).ticks/T,it.getOutPoint(2).ticks/T,rows[i][6]*60]);}
return r.join('\n')})()
