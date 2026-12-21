"""Interactive readout of the 1-D finite-layer compression test only."""
import json
import math
from pathlib import Path
import numpy as np
if __package__:
    from . import impact_wave as w
else:
    import impact_wave as w


def sample(n):
    dt=1./(n*96)
    q,v=np.full(n,1./w._validate(.8,3.,3.,1.,1)),np.full(n,.8)
    p0,H0,_=w._state(q,v,3.,3.)
    F=[]
    rows=[]
    for i in range(n*12+1):
        if i:
            q,v,load,_=w._step(q,v,3.,3.,1./96,18)
            F.append(load)
        if i%(n//8):continue
        p,H,_=w._state(q,v,3.,3.)
        dE=float(abs(np.mean(H-H0)))
        dP=float(abs(np.mean(p-p0)+dt*math.fsum(F)))
        if max(dE,dP)>1.e-12:raise ArithmeticError('failed compression audit')
        rows.append(dict(t=i*dt,x=(-np.cumsum(q[::-1])[::-1]/n).tolist(),v=v.tolist(),
                         q=q.tolist(),E=float(np.mean(H)),dE=dE,dP=dP))
    return rows


PAGE="""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>纯弹性碰撞 · 分层短算</title>
<style>
*{box-sizing:border-box} body{background:#f3f5f4;color:#113237;margin:0;font:16px/1.65 'Microsoft YaHei',sans-serif}
main{max-width:980px;margin:24px auto;padding:24px 4%;background:#fff;border-top:4px solid #0b776c}
h1{font-size:clamp(21px,3vw,32px);margin:0}p{margin:8px 0;color:#52666b}small{color:#52666b}
section{display:flex;flex-wrap:wrap;align-items:center;gap:14px;margin:14px 0}
input{accent-color:#08766a;flex:1;min-width:145px}select{font:inherit;padding:4px 10px;border:1px solid #849c9a;border-radius:3px}
output,b{font:600 17px/1.5 Consolas,monospace;color:#0b665c}output{min-width:80px}
svg{width:100%;display:block;background:#fbfcfb}text{font-size:16px;fill:#29494c}
footer{border-top:1px solid #c8d5d6;padding:12px 0;display:flex;gap:24px;flex-wrap:wrap}
footer div{display:flex;flex-direction:column}footer small{font-size:14px}
</style><main>
<h1>碰撞之后，材料层仍在来回运动</h1>
<p>两根相同的弹性杆以 ±0.8c 正碰。中线是接触面。竖线标出材料层的边界，间距越小，压缩越强。</p>
<section><label>每根杆 <select id="layers"><option>16</option><option selected>32</option><option>64</option></select> 层</label>
<label for="frame">首触后 ct / L</label><input id="frame" type="range" min="0" max="96" value="96" step="1">
<output id="clock"></output></section>
<svg id="plot" viewBox="0 0 900 390" aria-label="两杆示意图和按实际位置绘制的边界速度"></svg>
<section><span>速度向左 ←</span><div style="background:linear-gradient(90deg,#b33426,#d5dbde,#b33426);width:164px;height:12px"></div><span>→ 速度向右</span>
<small>上下位置表示方向，颜色越红表示速率越接近 0.8c。</small></section>
<footer><div><small>左杆总能量，初值 20</small><b id="energy"></b></div>
<div><small>能量变化绝对值</small><b id="error"></b></div>
<div><small>动量变化与冲量之差的绝对值</small><b id="impulse"></b></div></footer>
<p>这里的 L 是单杆参考长度，速度取自每一层的边界。每格使用相同的参考材料量。右杆由严格镜像对称得到。只模拟接触压力为正的早期压缩，未加热、黏性或人为反弹系数。</p>
<small>图中是一维局部对照，能量和动量采用单位权重、L = c = 1 的归一化值。它仅检验材料自由度和守恒，无法预测完整三维双门的碰撞结果。</small></main>
<script>
const series=__DATA__,get=id=>document.getElementById(id);
function draw(){
 const r=series[get('layers').value][+get('frame').value],X=x=>470+620*x,Y=v=>228-130*v;
 const f=v=>v===0?'0':v.toExponential(2);
 get('clock').value=r.t.toFixed(5);get('energy').textContent=r.E.toFixed(10);
 get('error').textContent=f(r.dE);get('impulse').textContent=f(r.dP);
 const line=(x,y,a,b,c,d=1)=>'<line x1="'+x+'" x2="'+a+'" y1="'+y+'" y2="'+b+'" stroke="'+c+'" stroke-width="'+d+'"/>';
 const text=(x,y,s)=>'<text x="'+x+'" y="'+y+'" text-anchor="middle">'+s+'</text>';
 let g=text(470,23,'接触面')+text(62,105,'速度 / c');
 for(const k of [-.8,-.4,0,.4,.8])g+=line(83,Y(k),860,Y(k),k===0?'#869c9a':'#deeaeb')+text(52,Y(k)+5,k.toFixed(1));
 for(let k=-3;k<=3;k++)g+=text(X(.2*k),360,(.2*k).toFixed(1));
 g+=text(470,383,'位置 / L')+line(X(0),28,X(0),340,'#556468',1.5);
 for(const sign of [1,-1]){
  for(let j=0;j<r.x.length;j++){
   const x=X(sign*r.x[j]),z=X(sign*(r.x[j+1]||0)),v=sign*r.v[j],y=Y(v);
   const a=Math.abs(v)/.8,fill='rgb('+[213-34*a,219-167*a,222-184*a].map(Math.round)+')';
   g+='<rect y="36" x="'+Math.min(x,z)+'" width="'+Math.abs(x-z)+'" height="38" fill="'+fill+'" stroke="#fff"/>';
   g+=line(x,Y(0),x,y,'#6b8387',1.4)+'<circle cx="'+x+'" cy="'+y+'" r="4.3" fill="'+fill+'" stroke="#385355"><title>v/c = '+v.toFixed(5)+'</title></circle>';
  }
 }
 get('plot').innerHTML=g;
}
get('frame').oninput=get('layers').onchange=draw;draw();
</script></html>"""


if __name__=='__main__':
    data={n:sample(n) for n in (16,32,64)}
    target=Path(__file__).parent/'logs'/'common'/'v12'/'弹性分层.html'
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(PAGE.replace('__DATA__',json.dumps(data,allow_nan=False)),encoding='utf8')
