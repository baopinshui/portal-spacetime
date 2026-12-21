    const b=n-252,W=960,H=1080,zoom=ease((b-221)/255),left=Math.round(960*ease((b-165)/65));
    const yaw=mix(3.065,2.94,zoom),pitch=mix(-.16,-.32,zoom),fov=Math.exp(mix(Math.log(78),Math.log(13),zoom));
    const state={chart:1,pair:0,q:[1.38,0,.72*hFinal]};
    const offset=Math.floor((W-left)/2),budgets=[512,2048,8192,32768],hist=[],stats=[],pics=new Map();
    let initial,last,status0,colors0;
    function shot(budget,debug){
      settings.budget=budget;settings.debug=debug;window.ballSize=0;
      renderView(state,yaw,pitch,fov,350+b/60,W,H);
      const raw=new Uint8Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,raw);
      return raw;
    }
    for(const budget of budgets){
      const status=shot(budget,5),color=shot(budget,0),counts=[0,0,0,0,0],matrix=Array.from({length:5},()=>[0,0,0,0,0]);
      const diffs=[0,0,0,0];let changed=0,maxRGB=0,cleanChanged=0;
      for(let y=0;y<H;y++)for(let x=offset;x<offset+left;x++){
        const i=4*(y*W+x),code=status[i];counts[code]++;matrix[(status0||status)[i]][code]++;
        if(colors0){
          let m=0;
          for(let k=0;k<3;k++)m=Math.max(m,Math.abs(color[i+k]-colors0[i+k]));
          if(m)changed++;if(m>8)diffs[0]++;if(m>24)diffs[1]++;
          if(status0[i]===0&&code===0&&m>8)cleanChanged++;
          maxRGB=Math.max(maxRGB,m);
        }
      }
      if(!status0){status0=status;colors0=color;}
      hist.push(counts);stats.push({matrix,changed,over8:diffs[0],over24:diffs[1],cleanChanged,maxRGB});
      pics.set(budget,color);
    }
    window.auditPic=budget=>{
      const pic=document.createElement('canvas');pic.width=left;pic.height=H;
      const ct=pic.getContext('2d'),img=ct.createImageData(left,H);
      for(let y=0;y<H;y++)img.data.set(pics.get(budget).subarray(4*((H-1-y)*W+offset),4*((H-1-y)*W+offset+left)),4*y*left);
      ct.putImageData(img,0,0);return pic.toDataURL().split(',')[1];
    };
    return {frame,n,left,yaw,pitch,fov,budgets,hist,stats};
  };
