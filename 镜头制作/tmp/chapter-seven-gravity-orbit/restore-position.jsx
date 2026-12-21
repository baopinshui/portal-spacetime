(function(){
var p=app.project,s=p.activeSequence,T=4233600000;
if(p.path!==File('D:/传送门/剪辑/传送门.prproj').fsName || !s || s.name!=='传送门')throw Error('工程有变');
var current=Math.round(Number(s.getPlayerPosition().ticks)/T);
if(current===123818)s.setPlayerPosition(String(124502*T));
return String(Math.round(Number(s.getPlayerPosition().ticks)/T));
})();