await ev(()=>{weyl.seek(0);portalDebug.setLightSpeed(299792458)});
for(let [name,time,view,mix] of [['sia',-16,0,0],['sib',0,0,0],['sic',16,0,0],['sid',16,2,0],['siin',0,4,0],['space',16,0,1],['face',15,1,0],['side',15,3,0]]){
 await ev(([time,view,mix,name])=>{if(name==='space')portalDebug.setLightSpeed(1);portalDebug.setSettings({rayMode:mix});weyl.seek(time);weyl.view(view)},[time,view,mix,name]);
 await save(name,true);
}
console.log(await ev(()=>({w:weyl.state(),error:portalDebug.gl.getError()})));
