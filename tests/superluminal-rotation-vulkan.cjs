const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(path.join(path.dirname(process.execPath), '../node_modules/playwright'));

(async () => {
  const browser = await chromium.launch({channel:'msedge', headless:false,
    args:['--use-angle=vulkan', '--disable-software-rasterizer', '--enable-gpu']});
  try {
    const page = await browser.newPage({viewport:{width:65,height:37}});
    await page.goto(pathToFileURL(path.resolve(__dirname,'../portal_realtime_v3_3.html')).href);
    await page.waitForFunction(() => window.portalDebug?.getState().render.ready ||
      window.portalDebug?.getState().render.stopped, null, {timeout:240000});
    const results = await page.evaluate(async () => {
      const d=portalDebug, gl=d.gl, render=d.getState().render;
      if(!render.ready || !render.renderer.includes('Vulkan'))throw Error(JSON.stringify(render));
      d.setPaused(true);
      const I=[[1,0,0],[0,1,0],[0,0,1]], width=65, height=37;
      const frame=gl.createFramebuffer(), texture=gl.createTexture();
      gl.getExtension('EXT_color_buffer_float');
      gl.activeTexture(gl.TEXTURE5);gl.bindTexture(gl.TEXTURE_2D,texture);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,width,height,0,gl.RGBA,gl.FLOAT,null);
      gl.bindFramebuffer(gl.FRAMEBUFFER,frame);
      gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,texture,0);
      if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Float framebuffer');
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);
      const cases=[];
      for(const [axis,rate,a,vary,wide] of [[0,.4,.3,false,false],[2,.99,.3,false,false],[2,1,.3,false,false],
        [2,4,.3,false,false],[2,12,.3,false,true],[2,12,.3,true,true],[2,12,0,false,true],[0,2,.3,false,true],[0,12,.3,false,true],[0,30,.3,false,true]]){
        const fastFlip=axis===0&&rate>=2, fov=fastFlip?65:45;
        const w=I[axis].map(x=>rate*x), keys=vary ?
          [{tau:-1,omega:w.map(x=>x*.8)},{tau:.4,omega:w},{tau:1,omega:w.map(x=>x*.8)}] :
          [{tau:0,omega:w},{tau:rate===12?40:1,omega:w}];
        const mouths=[{basis:I,center:[0,0,0],motion:{mode:'loop',keys}},{basis:I,center:[15,0,0]}];
        const camera={state:{chart:0,q:wide?[0,0,-5]:[0,1,-a-.12]},forward:[0,0,1],up:[0,1,0],mode:'static',coordinateTime:0};
        d.setScene({params:{R:2,a,h:2*a/Math.PI},mouths,objects:[],camera,
          settings:{fov,budget:2048,step:.025,timeScale:0,rayMode:0,rayMix:0,dynamicScale:1,transferEnabled:false}});
        d.setPaused(true);await d.prepareRenderer();
        const pixels=debug=>{
          d.setSettings({debug});gl.bindFramebuffer(gl.FRAMEBUFFER,frame);d.renderOnce();
          const out=new Float32Array(width*height*4);gl.readPixels(0,0,width,height,gl.RGBA,gl.FLOAT,out);
          gl.bindFramebuffer(gl.FRAMEBUFFER,null);return out;
        };
        const momentum=pixels(7), status=pixels(5);
        const histogram=[0,0,0,0,0];for(let i=0;i<status.length;i+=4)histogram[Math.round(status[i]*255)]++;
        let worst=0, crossings=0;
        if(fastFlip){
          const color=pixels(0),counts={black:0,white:0,regular:0};
          for(let i=0;i<status.length;i+=4){
            if(status[i]!==0)continue;
            const frequency=-momentum[i],endpoint=frequency>=64?0:frequency>0&&frequency<=1/64?1:-1;
            if(endpoint<0){counts.regular++;continue;}
            if(!color.slice(i,i+3).every(x=>x===endpoint))throw Error('Wrong saturation color at pixel '+i/4);
            counts[endpoint?'white':'black']++;
          }
          // The two fixed-coordinate null generators have opposite frequency
          // exponents. Their past rays should reach opposite display limits.
          const horizons=[];
          if(rate===2)for(const sign of [1,-1]){
            const state={chart:3,pair:0,q:[.0844498434774688,1.566052356613784,sign*Math.PI/2]};
            const metric=ProperPortal.metric(d.camera.geometry,state,0);
            const rest=metric.toFrame([-1,0,0,0]), kappa=metric.gamma([1,0,0,0])[0];
            d.setCamera({state,forward:rest.slice(1),up:[0,0,1],mode:'static',coordinateTime:0});
            const i=4*(32+width*18), read=debug=>Array.from(pixels(debug).slice(i,i+4));
            const time=read(6)[0],frequency=-read(7)[0],rgb=read(0).slice(0,3),code=Math.round(255*read(5)[0]);
            horizons.push({time,frequency,expected:Math.exp(-kappa*time),rgb,code});
          }
          // Compare photons which actually emerge from the rotating throat
          // with independent double-precision CPU transport.
          const candidates=[];
          for(let i=0;i<status.length;i+=4){
            const f=-momentum[i];
            if(status[i]===0&&f>.2&&f<5&&Math.abs(f-1)>.15)candidates.push(i/4);
          }
          const comparisons=[];
          for(const percentile of [.3,.7]){
            const pixel=candidates[Math.floor((candidates.length-1)*percentile)];
            if(pixel===undefined)continue;
            d.setCamera(camera);
            const x=pixel%width,y=Math.floor(pixel/width),tan=Math.tan(fov*Math.PI/360);
            const k=d.camera.ray([(2*x+1-width)*tan/width,(2*y+1-height)*tan/width,1]).k;
            const ray=d.trace4(camera.state,0,k,35);
            if(!ray.ok||ray.state.chart!==0||ray.transitions<2)throw Error('CPU ray did not exit at '+pixel);
            comparisons.push(Math.max(...ray.k.map((v,j)=>Math.abs(v-momentum[pixel*4+j])/Math.max(1,Math.abs(v)))));
          }
          if(rate===2){
            // These 1080p directions used to select the zero-distance entry
            // root upon returning to the circle from inside the face.
            for(const [x,y] of [[529,44],[515,57]]){
              d.setCamera(camera);
              const tan=Math.tan(fov*Math.PI/360);
              const k=d.camera.ray([(2*x+1-1920)*tan/1920,(2*y+1-1080)*tan/1920,1]).k;
              d.setCamera({...camera,forward:k.slice(1)});
              if(pixels(5)[4*(32+width*18)]!==0)throw Error('Unfinished circular seam crossing');
            }
            d.setCamera(camera);d.setSettings({debug:0,transferEnabled:true});await d.prepareRenderer();
            gl.bindFramebuffer(gl.FRAMEBUFFER,null);d.renderOnce();
            const black=momentum.findIndex((v,i)=>i%4===0&&v<=-64)/4,cached=new Uint8Array(4);
            gl.readPixels(black%width,Math.floor(black/width),1,1,gl.RGBA,gl.UNSIGNED_BYTE,cached);
            if(black<0||!cached.slice(0,3).every(x=>x===0)||cached[3]!==255)throw Error('Transfer saturation mismatch');
            const error=gl.getError();if(error!==gl.NO_ERROR)throw Error('Transfer WebGL error '+error);
            d.setSettings({transferEnabled:false});
          }
          cases.push({axis,rate,a,histogram,counts,horizons,comparisons});continue;
        }
        for(const [x,y] of [[20,11],[32,18],[45,26]]){
          const tan=Math.tan(fov*Math.PI/360), K=d.camera.ray([(2*x+1-width)*tan/width,(2*y+1-height)*tan/width,1]).k;
          const ray=d.trace4(d.camera.state,d.camera.coordinateTime,K,8);
          if(!ray.ok)throw Error(JSON.stringify({axis,rate,a,x,y,reason:ray.reason}));
          crossings+=ray.transitions;
          const start=4*(x+width*y);
          worst=Math.max(worst,...ray.k.map((v,j)=>Math.abs(v-momentum[start+j])/Math.max(1,Math.abs(v))));
        }
        cases.push({axis,rate,a,vary,histogram,worst,crossings});
      }
      if(gl.getError()!==gl.NO_ERROR||gl.isContextLost())throw Error('WebGL context failure');
      return {renderer:render.renderer,cases};
    });
    console.log(JSON.stringify(results,null,2));
    for(const row of results.cases){
      assert.equal(row.histogram[0],65*37);
      if(row.counts){
        assert(row.counts.black>0&&row.counts.regular>0);
        assert.equal(row.comparisons.length,2);assert(Math.max(...row.comparisons)<.025);
        for(const [j,h] of row.horizons.entries()){
          assert.equal(h.code,0);assert(j?h.frequency>=64:h.frequency<=1/64);
          assert(h.rgb.every(value=>value===(j?0:1)));assert(Math.abs(h.frequency/h.expected-1)<.02);
        }
      }
      else {assert(row.crossings>=6);assert(row.worst<.003);}
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
