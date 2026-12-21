const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),os=require('node:os');
const root=path.join(os.homedir(),'.codex','sessions','2026','11');
for(const day of ['18','22','23','24','25','26'])for(const f of fs.readdirSync(path.join(root,day))){if(!f.includes('.jsonl'))continue;let raw=fs.readFileSync(path.join(root,day,f));if(f.endsWith('.zst'))raw=z.zstdDecompressSync(raw);
 for(const l of raw.toString().split('\n')){if(!/穿过门框|惯性门高速扫过|循环方块|半距慢速|第一段右下视角/.test(l))continue;let j;try{j=JSON.parse(l)}catch{continue};if(j.type!=='response_item')continue;
 const pl=j.payload;let t=pl.arguments||pl.output||pl.content?.map?.(c=>c.text).join(' ')||'';if(typeof t!=='string')continue;
 for(const hit of t.matchAll(/穿过门框|惯性门高速扫过|循环方块|半距慢速|第一段右下视角/g)){console.log(day,pl.type||'',t.slice(Math.max(0,hit.index-115),hit.index+145).replace(/[\r\n]/g,' '));break}
 }}

