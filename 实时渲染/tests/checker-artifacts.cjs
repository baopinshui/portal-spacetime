const fs=require('fs'),path=require('path'),assert=require('assert');
const {PNG}=require(path.join(path.dirname(process.execPath),'../node_modules/pngjs'));
const report=[];
for(const seconds of [0,6])for(const mode of ['raster','full']){
 const rows=[];
 for(const version of ['before','after']){
  const p=PNG.sync.read(fs.readFileSync(`tests/artifacts/checker-${version}-${seconds}-${mode}.png`));let isolated=0,samples=0;
  // Interior of the same flat material face; omit silhouette and top face.
  for(let y=218;y<299;y++)for(let x=274;x<363;x++){
   const at=(x,y)=>p.data[4*(y*p.width+x)],v=at(x,y);let neighbours=0;
   for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++)if(dx||dy)neighbours+=Math.abs(at(x+dx,y+dy)-v)>20;
   if(neighbours>=6)isolated++;samples++;
  }rows.push({version,isolated,samples,fraction:isolated/samples});
 }
 assert(rows[0].fraction>.01,JSON.stringify(rows));assert(rows[1].fraction<.003,JSON.stringify(rows));report.push({seconds,mode,rows});
}
fs.writeFileSync('tests/artifacts/checker-noise-regression.json',JSON.stringify(report,null,2));console.log('PASS isolated checker noise removed in both full and cached surface paths',JSON.stringify(report));
