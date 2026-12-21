from stage import *
import html
from urllib.parse import quote
report=root/'视频输出'/'v3.3_光谱渐变更新'
report.mkdir(exist_ok=True)
pics=report/'frames';pics.mkdir(exist_ok=True)
def url(p):return quote(os.path.relpath(p,report).replace('\\','/'),safe='/._')
def compare(j):
 a,b,off,n=pair(j)
 if j<20:
    back=w/'before/examples/weyl-flight'/a.name
    if back.is_file():a=back
    if a.samefile(b):raise RuntimeError('source matches output')
 frame=selected(j)
 if j in [425,426,422]:frame={425:520,426:750,422:218}[j]
 if j in [337,338,339,340]:frame=size(j)//2
 if j==363:frame=5
 for tag,video,k in [('before',a,frame+off),('after',b,frame)]:
    path=pics/(str(j)+tag+'.jpg')
    if j>=20 and path.is_file() and path.stat().st_mtime>video.stat().st_mtime:continue
    sp.run([ff,'-v','error','-nostdin','-threads','2','-ss',str(k/60),'-i',video,'-frames:v','1','-filter_threads','1','-vf','scale=960:540:in_color_matrix=bt709:out_color_matrix=bt601:out_range=pc:flags=lanczos+accurate_rnd,format=yuvj444p','-q:v','2','-threads','1','-y',path],check=True)
 return frame
def run():
 css="""*{box-sizing:border-box}body{background:#101215;color:#e9e9e9;font:16px/1.6 'Microsoft Yahei',sans-serif;margin:0 auto;padding:24px;max-width:1540px}h1{font-size:27px;margin:16px 0 8px}p{margin:8px 0 16px;color:#c0c8d3}a{color:#9ed9f6;text-decoration:none}nav{position:sticky;top:0;background:#181c20;padding:10px 0;display:flex;gap:26px;z-index:3}nav span{margin-left:auto;color:#b5bcc8}article,h2{scroll-margin-top:60px}article{margin:0 0 32px}header{display:flex;gap:15px;margin:0 0 7px;align-items:baseline}header span{color:#b5bcc8;font:14px Consolas,monospace}header a{margin-left:auto;font-size:14px}section{display:grid;grid-template-columns:1fr 1fr;gap:4px}img{width:100%;height:auto;display:block}h2{font-size:21px;border-top:1px solid #48505a;margin-top:24px;padding-top:20px}small{font-size:13px;color:#9da9b9}"""
 s=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>传送门 · 频移着色对照</title><style>'+css+'</style><body>',
 '<h1>《传送门》频移着色对照</h1><p>左边为原版，右边为更新版。两侧取同一时刻的底片，不含 Premiere 上层的字幕、标注和效果。点击图片可放大查看。</p>',
 '<p>v3.3 沿用三波段光谱映射。频率比 D 在 ½ 与 2 之间时保留光谱色，超过边界后按对数频率渐变，在 1/64 达到纯黑，在 64 达到纯白。</p>',
 '<nav><a href="#eight">第八节 · 38 段</a><a href="#flip">翻转门 · 6 段</a><a href="#demos">演示 · 11 条</a><span>左为原版　右为新版</span></nav>']
 with (report/'逐段清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
    out=csv.writer(f);out.writerow(['类别','起点','终点（不含）','帧数','对照帧','原素材名','更新素材'])
    for title,link,arr in [('第八节','eight',clips[:38]),('超光速翻转门','flip',clips[38:]),('片外演示','demos',ids)]:
        s.append(f'<h2 id="{link}">{title}</h2>')
        for j in arr:
            res=json.loads((stage/f'proof{j}.json').read_text())
            k=compare(j);n=res['n']
            a,b,off,_=pair(j)
            start=0 if j<20 else rows[j][1]
            name=a.stem.removeprefix('第八节_').removeprefix('第六节_')
            dest=newfile(j) if j>=20 else a
            if j<20:a=w/'before/examples/weyl-flight'/a.name
            out.writerow([title,tc(start),tc(start+n),n,tc(start+k),a.name,str(dest)])
            s.append(f'<article id="shot{j}"><header><span>{tc(start+k)}</span><strong>{html.escape(name)}</strong><small>{n} 帧</small><a href="{url(dest)}">打开新版视频</a></header><section>')
            for tag,alt in [('before','原版'),('after','新版')]:
                path=f'frames/{j}{tag}.jpg'
                s.append(f'<a href="{path}"><img src="{path}" alt="{alt}" width="960" height="540" loading="lazy"></a>')
            s.append('</section></article>')
 s.append('</body></html>')
 (report/'新旧画面对照.html').write_text('\n'.join(s),'utf8')
 print('Created',report,flush=True)
if __name__=='__main__':
 if 'run' in sys.argv:run()
 else:
    for j in [*clips,*ids]:
        if (stage/f'proof{j}.json').exists():compare(j)
