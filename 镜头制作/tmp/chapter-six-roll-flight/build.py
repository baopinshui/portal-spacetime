from pathlib import Path
import re

w=Path(__file__).resolve().parent
root=w.parents[1]
old=w.parent/'chapter-six-normal-roll'
start,seam,end=96269,96985,97354
cuts=[(start,seam,'第六节_滚转时起飞与法向穿过A门.mp4'),(seam,end,'第六节_沿法向远离并回望B门.mp4')]
checks=[-1,0,90,105,150,235,390,490,520,550,576,630,700,709,715,716,717,764,824,880,965,1084]
if __name__=='__main__':
    base=(old/'scene.html').read_text('utf8')
    native=(old/'shot.js').read_text('utf8')
    a=base.index('window.beginRoll=async function');b=base.index('};\n})();',a)+2
    shot=base[a:b]
    shot=shot.replace('(saved.eye[1]-A[1])*(1-ease(i,0,103))','(saved.eye[1]-A[1])*(1-ease(i,0,98))+.67*ease(i,0,98)')
    shot=shot.replace('key(490,0,.18),key(495,0,0)','key(545,0,.18),key(550,0,0)')
    shot=shot[:shot.index('  window.rollFrame=k=>{')]+(w/'flight.js').read_text('utf8')+'\n};'
    (w/'scene.html').write_text(base[:a]+shot+base[b:],'utf8')
    driver=(old/'render.cjs').read_text('utf8').replace('range(0,716)',f'range(0,{end-start})')
    (w/'render.cjs').write_text(driver,'utf8')
    (w/'program').mkdir(exist_ok=True)
    proof=(old/'proof.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    (w/'proof.jsx').write_text(re.sub(r'var frames=\[.*?\]','var frames='+str([start+k for k in checks]),proof),'utf-8-sig')
