from assemble import *
from replay import ff
names=['低光速开启重力','双门对时与方块释放','多圈自由落体与双钟','下门入射与上门时间回跳','下落间隔收敛','有限地面时间与光速极限']
rows=[[l,r,'第八节_'+label+'.mp4','',0] for l,r,label in zip(cuts,cuts[1:],names)]
preview=w/'第八节_方块自由落体与地面系时空图.mp4'
out=w/'export'
out.mkdir(exist_ok=True)
samples=[-1,0,119,167,231,232,265,329,355,370,432,433,442,450,460,474,487,495,496,631,740,747,748,816,910,970,1055,1090,1091,1200,1313,1342,1343,1450,1510,1594]
def render():
    startTime=time.time()
    for l,r,name,_,_ in rows:
        dest=out/name
        if dest.exists():
            proof(dest,r-l,(1920,1080))
            continue
        with encoder(dest,r-l,crf=13) as f:
            for k in range(l-base,r-base):
                target=w/'camera'/f'{k}.rgb'
                deadline=time.monotonic()+240
                while not target.exists() or target.stat().st_size!=width(k)*1080*3:
                    if time.monotonic()>deadline:raise RuntimeError(k)
                    time.sleep(.5)
                pic=frame(k)
                f.write(pic.tobytes())
                if k in samples:pic.resize((480,270),Image.Resampling.LANCZOS).save(w/f'ref{k}.png')
                if k%60==0:print(k,round(time.time()-startTime,2),flush=True)
    (out/'join.txt').write_text(''.join("file '"+name+"'\n" for l,r,name,_,_ in rows),'utf8')
    sp.run([ff,'-v','error','-y','-f','concat','-safe','0','-i',out/'join.txt','-c','copy','-movflags','+faststart',preview],check=True)
    proof(preview,count,(1920,1080))
if __name__=='__main__':render()
