/* Minimal WebM muxer for timestamped WebCodecs VP8 video. */
(function(root){
'use strict';
const bytes=x=>new Uint8Array(x),join=parts=>{const a=new Uint8Array(parts.reduce((s,p)=>s+p.length,0));let i=0;for(const p of parts){a.set(p,i);i+=p.length;}return a;};
function id(n){const a=[];do{a.unshift(n&255);n=Math.floor(n/256);}while(n);return bytes(a);}
function size(n){let count=1;while(n>=Math.pow(2,7*count)-1)count++;const a=Array(count);for(let j=count-1;j>=0;j--){a[j]=n%256;n=Math.floor(n/256);}a[0]|=1<<(8-count);return bytes(a);}
const element=(key,p)=>join([id(key),size(p.length),p]);
const integer=(key,n)=>element(key,id(n));
const text=(key,s)=>element(key,new TextEncoder().encode(s));
function float(key,n){const p=new Uint8Array(8);new DataView(p.buffer).setFloat64(0,n);return element(key,p);}
function mux(chunks,width,height,fps){
  const header=element(0x1a45dfa3,join([integer(0x4286,1),integer(0x42f7,1),integer(0x42f2,4),integer(0x42f3,8),text(0x4282,'webm'),integer(0x4287,4),integer(0x4285,2)]));
  const duration=chunks.length*1000/fps,info=element(0x1549a966,join([integer(0x2ad7b1,1000000),float(0x4489,duration),text(0x4d80,'Portal Studio'),text(0x5741,'Portal Studio')]));
  const video=element(0xe0,join([integer(0xb0,width),integer(0xba,height)]));
  const tracks=element(0x1654ae6b,element(0xae,join([integer(0xd7,1),integer(0x73c5,1),integer(0x83,1),integer(0x23e383,Math.round(1e9/fps)),text(0x86,'V_VP8'),video])));
  const clusters=[];let blocks=[],base=0;
  const flush=()=>{if(blocks.length)clusters.push(element(0x1f43b675,join([integer(0xe7,base),...blocks])));blocks=[];};
  for(const c of chunks){const timestamp=Math.round(c.timestamp/1000);if(timestamp-base>30000||(c.key&&blocks.length)){flush();base=timestamp;}const delta=timestamp-base;
    blocks.push(element(0xa3,join([bytes([0x81,(delta>>8)&255,delta&255,c.key?0x80:0]),c.data])));
  }flush();return new Blob([header,id(0x18538067),bytes([0x01,255,255,255,255,255,255,255]),info,tracks,...clusters],{type:'video/webm'});
}
root.PortalWebM={mux};if(typeof module!=='undefined')module.exports=root.PortalWebM;
})(typeof globalThis!=='undefined'?globalThis:window);
