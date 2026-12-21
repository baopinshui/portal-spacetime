from pathlib import Path
import sys,json

w=Path(__file__).resolve().parent
prior=w.parent/'chapter-five-matched-motion'
sys.path.insert(0,str(prior))
import finish as old

previous=json.loads((w.parent/'chapter-five-external-axis/edits.json').read_text('utf8'))
names=['门侧近景与右竖轴','半厚度与固有深度右竖轴近景','双门绕右竖轴与回撤','两门各绕右缘竖轴同步转动','右侧竖轴同步转动中的门面','竖轴转动与镜头环绕','桌面承接竖轴转动与双门靠拢']
rows=[[a,b,prev,'第五节_'+name+'.mp4'] for (a,b,_,prev),name in zip(previous,names)]
(w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
def raw(mode,k):
    home=w if mode=='field' or (mode=='desk' and k<1900) else prior
    return (home/mode/f'f{k:04d}.jpg').read_bytes()
def film(k):
    if k<1719:return raw('field',k)
    if k<1764:return old.push(k,1719,'field','desk',True)
    return raw('desk',k)
old.raw=raw
old.film=film
old.w=w
if __name__=='__main__':
    for a,b,prev,fresh in rows:
        if len(sys.argv)==1 or str(a) in sys.argv:
            old.encode(a,b,fresh)
