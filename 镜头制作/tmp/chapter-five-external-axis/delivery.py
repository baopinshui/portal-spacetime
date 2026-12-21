from pathlib import Path
import sys,json

w=Path(__file__).resolve().parent
prior=w.parent/'chapter-five-matched-motion'
sys.path.insert(0,str(prior))
import finish as old

names=['门侧近景连续光路','半厚度与固有深度连续近景','双门转入共轴翻转与回撤','双门绕外轴同步翻转','同步翻转中的门面平直','共轴翻转与相机环绕','桌面承接翻转与双门靠拢']
rows=[[a,b,prev,'第五节_'+name+'.mp4'] for (a,b,prev),name in zip(old.edits,names)]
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
