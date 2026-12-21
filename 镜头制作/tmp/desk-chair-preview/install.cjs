const fs=require('node:fs'),path=require('node:path');
const asset=path.resolve(__dirname,'../../剪辑/场景模板/绿板桌面');
const part=name=>fs.readFileSync(path.join(__dirname,name),'utf8').replace(/^\uFEFF/,'');
const shader=`    else if(material==11 || material==31){
      albedo*=1.+.028*sin(p.x*47.+2.6*sin(p.y*.33))+.12*noisePaper(p.xy*vec2(.72,.08));
      if(material==31 && n.z>.94){
        // The floor slab covers 100 x 98 units about (0,2). Contact under
        // the seat is broad, with narrower occlusion at the four rubber feet.
        vec2 xy=(uv-.5)*vec2(100.,98.)+vec2(0.,2.);
        vec2 q=vec2(abs(xy.x),xy.y);
        vec2 a=q-vec2(3.70,-5.15),b=q-vec2(3.29,-11.55);
        float d2=min(dot(a,a),dot(b,b));
        vec2 seat=(xy+vec2(0.,8.25))/vec2(4.65,3.85);
        albedo*=1.-.28*exp(-dot(seat,seat))-.36*exp(-6.*d2)-.15*exp(-.80*d2);
      }
    }`;
for(const [orig,dest] of [['original-desk.txt','desk.html'],['original-frag.txt','release-desk.frag']]){
 let src=part(orig);
 const replace=(a,b)=>{if(src.split(a).length!==2)throw Error('Mismatch: '+a);src=src.replace(a,()=>b.replace(/\r?\n/g,src.includes('\r\n')?'\r\n':'\n'))};
 if(dest==='desk.html'){
  const i=src.indexOf('  slab(0,-8.0,-3.4'),j=src.indexOf('  const casterStart',i);
  replace(src.slice(i,src.indexOf('  const ink=',j)), '  const casterStart=data.length/12;\n'+part('chair-part.txt').trimEnd()+'\n');
  replace('wall:10,wood:11','wall:10,wood:11,floor:31');
  replace('slab(0,2,-9,100,98,.16,0,walnut,M.wood,.03);','slab(0,2,-9,100,98,.16,0,walnut,M.floor,.03);');
 }
 replace('    else if(material==11)albedo*=1.+.028*sin(p.x*47.+2.6*sin(p.y*.33))+.12*noisePaper(p.xy*vec2(.72,.08));',shader);
 const out=path.join(asset,dest),current=fs.readFileSync(out,'utf8');
 if(current!==part(orig)&&!current.includes('vec2 seat=(xy+vec2(0.,8.25))'))throw Error('Changed since preview');
 fs.writeFileSync(out,src);
}
