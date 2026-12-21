module.exports=async(page,shot)=>{
 const init=await page.evaluate(()=>{
 const W=WeylRoom,views={}; W.begin(0,{c:299792458});
 const snap=(n,t)=>views[n]=W.step(t);
 snap('initial',0);W.action('equip');snap('draw',.2);snap('ready',.27);W.action('grab');snap('extract',.36);snap('held',.6);
 W.action('left');snap('going',.21);snap('flying',.32);snap('ground',.58);snap('slow',9);snap('rested',6);
 console.log('x');return {views,chairShape};
 });console.log(init.chairShape);
 for(const [name,v] of Object.entries(init.views)){console.log(name,v.chair.phase,v.chair.scale.toFixed(4),v.chair.pos.map(x=>x.toFixed(2)),v.chair.v.map(x=>x.toFixed(2)));await shot(name,name==='held'?1280:864,v);}
 await shot("curveCarry",832,{...init.views.held,spacelike:true}); 
}