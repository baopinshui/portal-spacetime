from affine import *
from panels import front,baseview,loupe,raw,endpush
from 分割线 import draw_divider
labels=['光线循环与重力重置','门心光线的发散','光线时空图推入','沿仿射参数追光','光线收敛与柯西视界','延拓疑问']
versions={'A':'小窗自动降曝光','B':'小窗原曝光'}
def info(v):
    return [[edge+l,edge+r,'第八节_'+label+('_'+versions[v] if l else '')+'.mp4','',0] for l,r,label in zip(cuts2,cuts2[1:],labels)]
def mainfilm(v):return wd/(v+'_'+versions[v]+'.mp4')
def idx(k):
    if k<=begin-1:return 488
    if 1023<=k<=1281:return 1023
    return min(k,1303)
def makecharts():
    start=time.time()
    for k in sorted(set(idx(k) for k in range(418,1425))):
        file=raw/f'chart-{k}.rgb'
        if not file.exists():file.write_bytes(draw(k).tobytes())
        if k%100==0:print(k,time.time()-start,flush=True)
@lru_cache(2)
def getchart(k):
    return Image.frombytes('RGB',(960,1080),(raw/f'chart-{k}.rgb').read_bytes())
@lru_cache(2)
def frozen(v):
    return front(freeze,v=='A')
def frame_at(k,v):
    if k<freeze:return front(k,v=='A')
    pic=frozen(v).copy()
    if k<=418:return pic
    y=round(1080*(1-smooth(k,418,endpush)))
    if y:pic.paste(pic.crop((960,1080-y,1920,1080)),(960,0))
    pic.paste(getchart(idx(k)),(960,y))
    draw_divider(pic,960,60)
    pic.paste(frozen(v).crop((956,0,960,1080)),(956,0))
    return pic
samples=[0,16,54,80,110,144,165,207,244,245,289,345,412,417,418,447,474,488,510,604,605,665,679,680,750,789,849,904,921,922,997,1072,1134,1135,1279,1305,1424]
def make(v):
    from contextlib import ExitStack
    out=wd/v;out.mkdir(exist_ok=True)
    rows=info(v)
    for a,b,file,_,_ in rows:
        dst=out/file
        if a==edge and v=='B' and not dst.exists() and (wd/'A'/file).exists():os.link(wd/'A'/file,dst)
        if dst.exists():
            proof(dst,b-a,(1920,1080))
            continue
        with encoder(dst,b-a,crf=13) as enc:
            for k in range(a-edge,b-edge):
                im=frame_at(k,v)
                if k in samples:im.resize((480,270),Image.Resampling.LANCZOS).save(out/f'ref{k}.png')
                enc.write(im.tobytes())
                if k%120==0:print(v,k,flush=True)
    join=out/'join.txt'
    join.write_text(''.join("file '"+row[2]+"'\n" for row in rows),'utf8')
    sp.run([ff,'-v','error','-y','-f','concat','-safe','0','-i',join,'-c','copy','-movflags','+faststart',mainfilm(v)],check=True)
    proof(mainfilm(v),1425,(1920,1080))
if __name__=='__main__':
    if sys.argv[1]=='paper':makecharts()
    else:make(sys.argv[1])
