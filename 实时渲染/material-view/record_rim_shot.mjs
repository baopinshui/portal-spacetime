const unit=v=>v.map(x=>x/Math.hypot(...v));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
export async function recordShot({movie,W,H,cam,host,ds,gl,draw,sleep,setFrame}){
 const top=movie.view===0,side=movie.view%2===1?-1:1;
 const inward=movie.mode==='门外径向',normal=movie.mode==='法向入射';
 const dir=normal?[0,0,-1]:[inward?-1:1,0,0];
 const right=cross(dir,[0,1,0]);
 const mouth=!inward&&!normal&&side<0?-6:0;
 const center=normal?[2,0,.73]:inward?[2.73,0,0]:[mouth+Math.sqrt(1.8**2-.44**2)-.44,0,0];
 const offset=dir.map((x,i)=>.98*x+.69*side*right[i]+(i===1?.78:0));
 const origin=top?[2,5,0]:center.map((x,i)=>x+offset[i]+(movie.view>=3&&i===0?(mouth===0?-6:6):0));
 const forward=top?[0,-1,0]:unit(offset.map(x=>-x)),r=top?[1,0,0]:unit(cross(forward,[0,1,0])),up=cross(r,forward);
 const basis=[r,up,forward],beta=dir.map(x=>top?0:x*3/299792458),gamma=1/Math.sqrt(1-dot(beta,beta));
 const axes=basis.map(e=>[gamma*dot(beta,e),...e.map((x,i)=>x+gamma*gamma/(gamma+1)*dot(beta,e)*beta[i])]);
 cam._restDirections=()=>basis;cam.U=[gamma,...beta.map(x=>gamma*x)];
 const proc=new Deno.Command(movie.ffmpeg,{args:['-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size',W+'x'+H,'-framerate','60','-i','pipe:0','-vf','vflip','-an','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',movie.out],stdin:'piped',stdout:'null',stderr:'inherit'}).spawn();
 const writer=proc.stdin.getWriter(),pixels=new Uint8Array(W*H*4);
 try{
  for(let n=0;n<(top?300:600);n++){
   const t=n/300*gamma;
   cam.coordinateTime=t*299792458;cam.state.q=origin.map((x,i)=>x+(top?0:dir[i]*3*t));
   while(!host.rimReady()){if(ds.error)throw Error(ds.error);await sleep(4);}
   setFrame(axes,cam.U);draw();gl.glReadPixels(0,0,W,H,6408,5121,pixels);
   await writer.write(pixels);
  }
 }finally{await writer.close();}
 const result=await proc.status;if(!result.success)throw Error('Frame encoder exited '+result.code);
}
