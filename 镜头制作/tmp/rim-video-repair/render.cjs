const fs=require('fs'), path=require('path'), Module=require('module');
const base=process.cwd(),work=__dirname,tmp=path.join(base,'tmp');
const [group,...flags]=process.argv.slice(2);
const entry=path.join(tmp,group,'render.cjs');
const local=process.env.SUBSCRIPT?path.join(tmp,group,process.env.SUBSCRIPT):entry;
const read=fs.readFileSync.bind(fs),write=fs.writeFileSync.bind(fs),exists=fs.existsSync.bind(fs),mkdir=fs.mkdirSync.bind(fs);
const helper=read('proper-portal/rim-entry.glsl','utf8').trim();
function fix(html){
 if(!html.includes('pLo+(t-lo)*d')){if(!html.includes('float rimEntryOffset('))throw Error('No rounded-disk solver');return html;}
 let count=0;
 html=html.replace(/float (?:mouthHitLocal\(vec3 p,vec3 v,float cutoff\)|mouthHit\(vec3 worldP,vec3 worldV,float rayTime,float rayDT,int m,float cutoff\))\{[\s\S]*?\n\}/g,source=>{
   if(!source.includes('pLo+(t-lo)*d'))return source;
   let patched=source.replace(',origin=lo+shift','').replace('best=FAR,span=', 'span=').replace(/  for\(int j=0;j<6;j\+\+\)\{\s+float x=j<4\?roots[\s\S]*?if\(best<\.5\*FAR\)return best\/speed;/,old=>{
    const scale=old.match(/tolerance=max\((\d+\.)\*ep/)[1];return '  float offset=rimEntryOffset(roots,seed,S,shift,seedOrigin,pLo,d,hi-lo,ep,'+scale+');\n  if(offset<.5*FAR)return max(lo+offset,0.)/speed;';
   });
   if(patched.includes('pLo+(t-lo)*d'))throw Error('Incomplete patch');count++;return helper+'\n'+patched;
 });
 if(!count||html.includes('pLo+(t-lo)*d'))throw Error('Missed shader variants '+count);
 return html;
}
function staged(p){return path.join(work,'frames',path.relative(tmp,path.resolve(p)));}
const ur=require('url'),oldURL=ur.pathToFileURL;
ur.pathToFileURL=(p,...args)=>{
 if(typeof p==='string' && p.endsWith('.html') && path.resolve(p).startsWith(tmp+path.sep)){
  const dest=staged(p);if(!exists(dest)){mkdir(path.dirname(dest),{recursive:true});write(dest,fix(read(p,'utf8').replace(/\r\n/g,'\n')));}
  return oldURL(dest,...args);
 }
 return oldURL(p,...args);
};
fs.readFileSync=(p,...args)=>path.resolve(String(p))===path.resolve('portal_realtime_v3_3.html')?read('tmp/rim-local-production-check/before.html',...args):read(p,...args);
fs.writeFileSync=(p,value,...args)=>{
 const original=path.resolve(p);if(!original.startsWith(tmp+path.sep)||original.startsWith(work+path.sep))throw Error('Unexpected destination '+original);
 const dest=staged(original);mkdir(path.dirname(dest),{recursive:true});
 if(original.endsWith('.html')){
   // Reuse the delivered shader, including per-shot material and dial overrides.
   const html=(!process.env.GENERATE&&exists(original))?read(original,'utf8'):String(value);
   value=fix(html.replace(/\r\n/g,'\n'));
 }
 return write(dest,value,...args);
};
const newProfile=fs.mkdtempSync.bind(fs);fs.mkdtempSync=()=>newProfile(path.join(work,'profile-'+(process.env.SLOT||'0')+'-'));
const rename=fs.renameSync.bind(fs);fs.renameSync=(a,b)=>rename(staged(a),staged(b));
const range=process.env.FRAMES;
const opts=range?range.split(',').flatMap(z=>{const [i,k]=z.split('-').map(Number);return Array.from({length:(k??i)-i+1},(_,j)=>i+j);}):null;
global.rerenderIndices=(list)=>opts||list;
global.keepFrame=(folder,i)=>{const stem=path.join(folder,'f'+String(i).padStart(4,'0'));return !['.jpg','.png'].some(ext=>exists(staged(stem+ext)));};
let script=read(local,'utf8').replace(/for\(const i of (frames|samples)\)/g,'for(const i of global.rerenderIndices($1).filter(j=>global.keepFrame(out,j)))');
process.argv=[process.argv[0],local,...flags];
const m=new Module(local,module);m.filename=local;m.paths=Module._nodeModulePaths(path.dirname(local));m._compile(script,local);
