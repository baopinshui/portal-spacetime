const job=JSON.parse(fs.readFileSync(process.argv[3],'utf8').replace(/^\uFEFF/,''));
for(const [i,s] of job.shots.entries()){
  const file=path.join(out,String(i));
  const r=await ev('reflectSample('+JSON.stringify(s)+','+job.width+')');
  if(!r.inside){
    fs.writeFileSync(file+'.jpg',Buffer.from(r.pic,'base64'));
    fs.writeFileSync(file+'.png',Buffer.from(r.mask,'base64'));delete r.pic;delete r.mask;
  }
  fs.writeFileSync(file+'.json',JSON.stringify({...r,s}));if(i%20===0)console.log(i);
}
