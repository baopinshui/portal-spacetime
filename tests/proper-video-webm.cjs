// Validate the production WebM muxer with real VP8 packets and an independent
// decoder. This exercises file/timestamp correctness, not browser GPU rendering.
const fs=require('fs'),path=require('path'),assert=require('assert'),crypto=require('crypto'),{spawnSync}=require('child_process');
const ffmpeg=process.argv[2],ffprobe=path.join(path.dirname(ffmpeg||''),'ffprobe.exe');
if(!ffmpeg||!fs.existsSync(ffmpeg))throw Error('Pass an installed ffmpeg.exe path');
const dir=path.join(__dirname,'artifacts');fs.mkdirSync(dir,{recursive:true});
const ivf=path.join(dir,'proper-video-source.ivf'),webm=path.join(dir,'proper-video-sample.webm');
function run(exe,args){const r=spawnSync(exe,args,{maxBuffer:16*1024*1024,windowsHide:true});assert.equal(r.status,0,r.stderr?.toString());return r.stdout;}
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
(async()=>{
 run(ffmpeg,['-v','error','-y','-f','lavfi','-i','testsrc2=size=320x180:rate=60','-frames:v','30','-c:v','libvpx','-deadline','good','-cpu-used','4','-g','120','-b:v','1M','-f','ivf',ivf]);
 const data=fs.readFileSync(ivf);assert.equal(data.subarray(0,4).toString(),'DKIF');const chunks=[];
 for(let at=32;at<data.length;){const length=data.readUInt32LE(at),tick=Number(data.readBigUInt64LE(at+4));at+=12;const frame=data.subarray(at,at+length);chunks.push({timestamp:Math.round(tick*1e6/60),key:!(frame[0]&1),data:frame});at+=length;}
 assert.equal(chunks.length,30);
 assert(chunks.some(c=>!c.key),'include predictive frames, as in a real export');
 const {mux}=require('../studio/webm.js');const blob=mux(chunks,320,180,60);fs.writeFileSync(webm,Buffer.from(await blob.arrayBuffer()));
 const probe=JSON.parse(run(ffprobe,['-v','error','-count_frames','-show_entries','stream=width,height,codec_name,r_frame_rate,nb_read_frames:format=duration','-of','json',webm]).toString());
 assert.equal(probe.streams[0].codec_name,'vp8');assert.equal(probe.streams[0].nb_read_frames,'30');assert.equal(probe.streams[0].r_frame_rate,'60/1');assert.equal(Number(probe.format.duration),.5);
 const decoded=file=>run(ffmpeg,['-v','error','-i',file,'-pix_fmt','yuv420p','-f','rawvideo','-']);
 const sourceSHA=sha(decoded(ivf)),webmSHA=sha(decoded(webm));assert.equal(sourceSHA,webmSHA);
 fs.writeFileSync(path.join(dir,'proper-video-webm-verification.json'),JSON.stringify({test:'VP8 packet mux and independent decode',browserTest:false,sceneRenderTest:false,width:320,height:180,frames:30,fps:60,duration:.5,decodedPixelsSHA256:webmSHA,sourceAndWebMDecodedPixelsIdentical:true},null,2));
 console.log('PASS real VP8 -> production WebM mux -> FFmpeg decode: 320x180, 30 frames, 60 fps, 0.5 s, identical decoded pixels');
})().catch(e=>{console.error(e);process.exitCode=1;});
