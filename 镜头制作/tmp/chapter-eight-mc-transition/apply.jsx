(function(){
var p=app.project,s=p.activeSequence,T=4233600000,d='D:/传送门/tmp/chapter-eight-mc-transition/',folder='D:/传送门/剪辑/视频/';
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName||!s||s.name!=='传送门'||Number(s.timebase)!==T||Number(s.end)/T!==168176)throw Error('wrong project or sequence');
var pos=s.getPlayerPosition().ticks;
function tm(n){var t=new Time();t.ticks=String(n*T);return t;}
function findShot(v,l,h,name,offset){
 var tr=s.videoTracks[v],clips=tr.clips;
 for(var i=0;i<clips.numItems;i++){
  var c=clips[i];
  if(c.start.ticks/T!==l)continue;
  if(c.end.ticks/T!==h||c.inPoint.ticks/T!==offset||c.outPoint.ticks/T!==offset+h-l||c.projectItem.getMediaPath()!==File(folder+name).fsName||c.disabled||c.projectItem.isOffline())throw Error('changed '+name);
  return c;
 }
 throw Error('missing '+name);
}
function alpha(c){for(var j=0;j<c.components.numItems;j++)if(c.components[j].matchName==='AE.ADBE Opacity')return c.components[j].properties[0];throw Error('no opacity');}
var a='第八节_口袋维度引片淡出.mov',b='第八节_MC缩放门_Level3_推荐栏模糊.mov',back='第八节_口袋维度_延续答案桌面.mp4';
var l=alpha(findShot(1,122930,123756,a,0)),r=alpha(findShot(1,123756,124272,b,0)),end=alpha(findShot(1,124272,124615,a,826));
findShot(0,122743,123756,back,0);findShot(0,123756,124272,back,0);
function ease(t){return t*t*t*(10+t*(6*t-15));}
function test(op,f,v){var x=Number(op.getValueAtTime(tm(f)));if(!isFinite(x)||Math.abs(x-v)>.05)throw Error('opacity frame '+f+' value '+x+' expected '+v);}
function proof(){
 test(l,0,100);test(l,790,100);test(r,0,0);test(r,515,100);
 for(var i=0;i<=34;i++)test(l,791+i,100*(1-i/34));
 for(var i=0;i<=32;i++)test(r,6+i,Math.round(255*ease(i/32))*100/255);
 if(Number(s.end)/T!==168176)throw Error('sequence duration');
 return 'PR '+Number(pos)/T+' old '+l.getKeys().length+' new '+r.getKeys().length;
}
function clean(op){var keys=op.getKeys();return !(keys&&keys.length)&&!op.isTimeVarying()&&Math.abs(op.getValue()-100)<.001;}
if(!clean(l)||!clean(r)||!clean(end))throw Error('existing opacity animation');
function save(){var q=p.save();if(q!==true&&q!==0)throw Error('save '+q);}
var backup=File(d+'before.prproj');if(backup.exists)throw Error('backup already exists');
save();if(!File(p.path).copy(backup.fsName))throw Error('backup failed');
function key(op,frame,value,refresh){var t=tm(frame);op.addKey(t);op.setValueAtKey(t,value,refresh);}
function reset(op){if(op.isTimeVarying()){var ks=op.getKeys();if(ks)for(var j=ks.length-1;j>=0;j--)op.removeKey(ks[j]);op.setTimeVarying(false);op.setValue(100,true);}}
try{
 l.setTimeVarying(true);
 key(l,791,100,false);key(l,825,0,true);
 r.setTimeVarying(true);
 for(var i=0;i<=32;i++)key(r,i+6,Math.round(255*ease(i/32))*100/255,i===32);
 var report=proof();
 if(!clean(end))throw Error('exit');
 s.setPlayerPosition(pos);save();
 return 'SAVED '+report;
}catch(err){reset(l);reset(r);s.setPlayerPosition(pos);throw err;}
})()