const scout=process.argv.includes('--scout'),folder=scout?path.join(dir,'preview'):path.join(dir,'field');
fs.mkdirSync(folder,{recursive:true});
const ks=scout?[0,75,123,162,190,220,250,275,300,324,348,374,401,445,490,545,610,713]:Array.from({length:68},(_,k)=>k+508);
let t=Date.now();
for(const k of ks){
 const file=path.join(folder,k+'.jpg');
 if(!scout&&fs.existsSync(file)&&fs.existsSync(file+'.json'))continue;
 const frame=await ev('renderFrame('+k+','+(scout?960:1920)+')');
 const data=Buffer.from(frame.image,'base64');
 delete frame.image;
 fs.writeFileSync(file,data);fs.writeFileSync(file+'.json',JSON.stringify(frame));
 if(k%50===0||k===743)console.log(k,(Date.now()-t)/1000,data.length);
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});
