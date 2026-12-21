"""Make the small offline meridian inspector from a G4CARRY2 run."""
import argparse,base64,json
from pathlib import Path
import numpy as np
from spacetime import Spacetime
from io_nr import StreamShard


def produce(folder,target):
    meta=json.loads((folder/'run.json').read_text())
    info=meta['info']
    if meta['raw'] or meta['first_step']!=0:raise ValueError('expected a compressed sample starting at zero')
    records=[json.loads(line) for line in (folder/'steps.jsonl').read_text().splitlines()]
    # Only the z=0 plane. Read each time/space record once.
    count=len(records)
    _,nx,ny,nz=meta['shape']
    a=np.empty((count,nx,ny),np.float32)
    cursor=0
    for record in records:
        if not record.get('metric'):continue
        with StreamShard(folder/record['metric']) as sh:
            n=sh.shape[0]
            if cursor+n-1!=record['step']:raise ValueError('gap in archive')
            for pos in sh.index:
                x,y,z=pos
                if z:continue
                block=sh.read(pos)[:,4,:,:,0]
                a[cursor:cursor+n,x:x+block.shape[1],y:y+block.shape[2]]=block
            cursor+=n-1
    if cursor!=count-1:raise ValueError('incomplete run')
    with Spacetime(folder) as st:
        ray=st.backtrace(st.t_max,(1.77,.13,.01),(1.,0.,.01),substeps=4)
        line=ray.xyz[::-1][::4]
        assert len(line)==count
    data=dict(n=count,nx=nx,ny=ny,delta=info['spacing'],origin=info['origin'],h=info['h_m'],
              ray=line.tolist(),signal=[r['diagnostics']['peak_delta_g'] for r in records],
              field=base64.b64encode(a.astype('<f4',copy=False).tobytes()).decode('ascii'))
    with target.open('x',encoding='utf8') as f:
        f.write(PAGE.replace('/*FIELDS*/',json.dumps(data,separators=(',',':'))))


PAGE=r"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>门框扰动与过门光线</title>
<style>
*{box-sizing:border-box}body{font:15px/1.65 "Microsoft YaHei UI",sans-serif;background:#0c141e;color:#eaf1fa;margin:0}main{max-width:1060px;margin:30px auto;padding:0 20px}h1{font-size:27px;letter-spacing:.04em;margin:0}h2{font-size:16px;margin:0 0 10px}
p,small{color:#a4b6c9}p{margin:5px 0 16px}.layout{display:grid;grid-template-columns:1.55fr 1fr;gap:28px}canvas{width:100%;display:block}#map{max-height:65vh;object-fit:contain}#legend{width:100%;height:11px;margin:8px 0 3px;background:linear-gradient(to right,#0a1831,#175b83,#40c3b7,#f5df87,#f28a43,#d8252e)}
aside{padding-top:12px}.line,footer{display:flex;justify-content:space-between;gap:12px;align-items:center}
#slider{width:100%;flex:1;accent-color:#4ccbc2}button{font:inherit;border:0;background:#173745;color:#aaf8e7;border-radius:5px;cursor:pointer;padding:7px 15px}button:hover{background:#205464}
output,b{font-variant-numeric:tabular-nums}label{cursor:pointer;font-size:14px;color:#d0dbe6}hr{border:0;border-top:1px solid #30404e;margin:18px 0}#stamp{font-size:26px;font-weight:600}footer{margin-top:15px}#step{min-width:78px;text-align:right}#stamp,#pos{color:#aaf8e7}
@media(max-width:735px){.layout{display:block}main{margin:12px auto}h1{font-size:22px}aside{margin:8px 0}}
</style><main>
<h1>门框扰动与过门光线</h1>
<p>双弹性支撑 · 三维非线性试算　/　φ = 0 的坐标截面　/　R = 2 m，a = 0.09 m</p>
<div class="layout"><div><canvas id="map" width="860" height="860"></canvas>
<footer><button id="play">播放</button><input id="slider" type="range" aria-label="完整演化步" min="0" value="0"><output id="step"></output></footer></div>
<aside><div class="line"><div id="stamp"></div><span id="tau"></span></div>
<hr><h2>度规分量变化 |δg<sub>xx</sub>|</h2>
<div id="legend"></div><div class="line"><small>0</small><small id="mid"></small><small id="top"></small></div>
<label><input type="checkbox" id="local" checked> 每帧按截面峰值调整线性色标</label>
<p>虚线圈出材料初始区域。横轴为 x = s/h，纵轴为 y。图上距离使用坐标刻度。</p>
<h2>全网格最大度规分量变化</h2>
<canvas id="series" width="600" height="180"></canvas>
<small id="peak"></small>
<hr><label><input id="light" type="checkbox" checked> 显示零测地线的截面投影</label>
<p id="pos"></p>
<small>光子从左向右传播，轨迹由接收点反向积分得到。光线在环向也有运动。图中显示坐标分量，不能据此单独判断曲率奇性或失稳成因。</small></aside></div></main>
<script>
const data=/*FIELDS*/,el=id=>document.getElementById(id),{n,nx,ny,delta,origin,ray,signal}=data;
const field=new Float32Array(Uint8Array.from(atob(data.field),c=>c.charCodeAt(0)).buffer);
const slider=el('slider'),m=el('map').getContext('2d'),plot=el('series').getContext('2d'),max=Math.max(...signal);
const ramp=[[10,24,49],[23,91,131],[64,195,183],[245,223,135],[242,138,67],[216,37,46]];
const rgb=Array.from({length:256},(_,i)=>{const q=i/51,k=Math.min(4,Math.floor(q));return 'rgb('+ramp[k].map((v,j)=>Math.round(v+(ramp[k+1][j]-v)*(q-k))).join(',')+')'});
const l=62,w=770,px=x=>l+((x-origin[1])/delta[1]+.5)*w/nx,py=y=>w+18-((y-origin[2])/delta[2]+.5)*w/ny;
const exp=v=>v===0?'0':v.toExponential(3);
let globalTop=0;for(let v of field)globalTop=Math.max(globalTop,Math.abs(v));
function paint(){
 let f=+slider.value,t=f*delta[0],u=f*nx*ny,top=0;
 for(let k=0;k<nx*ny;k++)top=Math.max(top,Math.abs(field[u+k]));
 if(!el('local').checked||top===0)top=globalTop;
 m.clearRect(0,0,860,860);
 for(let i=0;i<nx;i++)for(let j=0;j<ny;j++){
   m.fillStyle=rgb[Math.round(255*Math.abs(field[u+i*ny+j])/top)];
   m.fillRect(l+i*w/nx,18+(ny-j-1)*w/ny,w/nx+.6,w/ny+.6)
 }
 let a=Math.PI/2;m.strokeStyle='#e7f3ff9c';m.lineWidth=2;m.setLineDash([8,7]);m.strokeRect(px(-a),py(a),px(a)-px(-a),py(-a)-py(a));m.setLineDash([]);
 m.fillStyle='#b1c6d9';m.font='21px Arial';m.textAlign='center';
 for(let i=-4;i<=4;i++){m.fillText(i,px(i),818);m.fillText(i,35,py(i)+7)}
 m.fillText('x',815,818);m.fillText('y',35,38);
 m.font='21px Microsoft YaHei UI';m.fillText('负端真空区',px(-3),py(3.9));m.fillText('正端真空区',px(3),py(3.9));
 if(el('light').checked){
   m.beginPath();for(let k=0;k<n;k++)m.lineTo(px(ray[k][0]),py(ray[k][1]));
   m.strokeStyle='#071326';m.lineWidth=6;m.stroke();m.strokeStyle='#fff';m.lineWidth=2;m.stroke();
   m.beginPath();m.arc(px(ray[f][0]),py(ray[f][1]),8,0,2*Math.PI);m.fillStyle='#fff';m.fill();m.strokeStyle='#071326';m.stroke();
 }
 el('pos').textContent='光子坐标　('+ray[f].map(v=>v.toFixed(3)).join(', ')+')';
 el('stamp').textContent=(t*data.h/299792458*1e12).toFixed(2)+' ps';el('tau').textContent='τ = '+t.toFixed(3);el('step').textContent=f+' / '+(n-1);el('peak').textContent='当前最大值　'+exp(signal[f]);el('mid').textContent=exp(top/2);el('top').textContent=exp(top);
 plot.clearRect(0,0,600,180);plot.lineWidth=2;plot.strokeStyle='#364555';plot.font='20px Arial';plot.fillStyle='#a7bcd1';
 for(let i=0;i<3;i++){const y=20+66*i;plot.beginPath();plot.moveTo(80,y);plot.lineTo(590,y);plot.stroke();plot.fillText((max*(1-i/2)).toFixed(3),4,y+7)}
 plot.beginPath();signal.forEach((v,k)=>plot.lineTo(80+k*510/(n-1),152-132*v/max));plot.lineWidth=4;plot.strokeStyle='#62d5c5';plot.stroke();
 let s=80+f*510/(n-1);plot.beginPath();plot.moveTo(s,15);plot.lineTo(s,163);plot.strokeStyle='#fff';plot.lineWidth=2;plot.stroke();
}
slider.max=n-1;slider.value=Math.round(.78*(n-1));slider.oninput=el('light').onchange=el('local').onchange=paint;
let timer;function stop(){clearInterval(timer);timer=null;el('play').textContent='播放'}
el('play').onclick=()=>{if(timer){stop();return}if(+slider.value===n-1)slider.value=0;el('play').textContent='暂停';
timer=setInterval(()=>{slider.value=+slider.value+1;paint();if(+slider.value===n-1)stop()},55)};
paint()
</script></html>"""


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path)
    ap.add_argument('target',type=Path)
    args=ap.parse_args()
    produce(args.source,args.target)
