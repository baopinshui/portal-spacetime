await wait(450);await save('start');await ev(()=>{weyl.seek(0);weyl.view(0)});await save('zero',true);
await ev(()=>weyl.seek(16));await save('after',true);
await ev(()=>weyl.view(2));await save('back',true);
await ev(()=>weyl.view(4));await save('inside',true);
console.log(await ev(()=>({w:weyl.state(),error:portalDebug.gl.getError()})));
