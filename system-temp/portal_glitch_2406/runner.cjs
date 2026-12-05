const alive=setInterval(()=>{},100);const fs=require('fs'),p=require('./extension/dist/core/ESTK3DebuggingProtocol');
(async()=>{try{const core=require('./extension/dist/core/ESDCore');const handler={handleDebugProtocolMessage:()=>false};core.RegisterConnectionHandler(handler); await p.Connect('premierepro-22.0',8); let result=await p.Eval("premierepro-22.0","NewWorld",{source:fs.readFileSync(process.argv[2],"utf8").replace(/^\uFEFF/,""),file:"",debug:0},15000);console.log(JSON.stringify(result));core.UnregisterConnectionHandler(handler);}catch(e){console.error(e);process.exitCode=1;}finally{clearInterval(alive);}})()



