for(const action of ['editor','freq','unit','optics','scenes','compare']){
 const fn=fs.readFileSync(path.join(__dirname,action+'.js'),'utf8');console.log('CHECK',action);
 const orig=console.log,results=[];console.log=(...args)=>results.push(args);try{
 await eval('(async()=>{'+fn+'})()');}finally{console.log=orig;}
 fs.writeFileSync(path.join(__dirname,'checked-'+action+'.json'),JSON.stringify(results,null,2));
 if(action==='editor'||action==='freq')console.log(action,results[0][0].slice(-550));
 if(action==='freq')await ev(()=>document.getElementById('scaleDemo').click());
 if(action==='scenes')console.log(results.map(v=>v[1]?.max??v[1]));
 if(action==='unit'){let r=JSON.parse(results[0][0]);console.log(r.err,r.gl,r.r.state.ruler,r.ret.state,r.back2.state);await ev(()=>document.getElementById('scaleDemo').click())}
 if(action==='optics')console.log('max delay error',Math.max(...JSON.parse(results[0][0]).map(x=>Math.abs(x.delayErr))));
 if(action==='compare')console.log(results.map(([k,d])=>[k,Math.max(...JSON.parse(d).rows.map(t=>t.stepDiff[0])),Math.max(...JSON.parse(d).rows.map(t=>t.slabDiff[0]))]));
}
console.log('all errors',(await p.pageErrors()).map(e=>e.message));
