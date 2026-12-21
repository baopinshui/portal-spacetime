const v=await ev(org=>{
 shot(30,269/60,org);
 const points=[[248,503],[248,576],[546,249],[609,326],[888,176],[373,115],[546,830],[609,753],[888,903],[373,964]];
 const red=points.map(([x,y])=>row(y,x,x)[0]);
 const white=row(539,222,306);
 // Red islands against a genuinely black neighbourhood
 const view=probe(0,0,0,1150,1080),island=[];
 const z=(x,y)=>view(x,y).slice(0,3).every(i=>i<.5/255);
 for(let y=1;y<1079;y++)for(let x=1;x<1149;x++){
   const [r,g,b]=view(x,y);
   if(g>0||b>0||r<.04)continue;
   if(z(x-1,y)&&z(x+1,y)&&z(x,y-1)&&z(x,y+1)&&z(x-1,y-1)&&z(x-1,y+1)&&z(x+1,y-1)&&z(x+1,y+1))island.push([x,y,Math.round(r*255)]);
 }
 return {red:red.map(r=>[r.x,r.y,r.rgb,+(-r.K[0]).toFixed(5),r.err]),white:changeBands(white),islands:island.length,points:island.slice(0,15)}
},original);console.log(JSON.stringify(v))
