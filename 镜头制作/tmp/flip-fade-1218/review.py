from pairs import *
import base64,csv,html
out=root/'视频输出'/'超光速翻转门_频移渐变打样'
out.mkdir(exist_ok=True,parents=True)
pairs=sorted(pairList())
def datauri(im):
 return 'data:image/png;base64,'+base64.b64encode(cv2.imencode('.png',im,[cv2.IMWRITE_PNG_COMPRESSION,4])[1]).decode()
direct=[323,*range(325,329),*range(332,337),*range(341,347),*range(348,360),361]
reuse=[324,*range(337,341),347,360,362,363]
assert len(direct)==29 and len(reuse)==9
note={
323:'仅出口外的双门。约 36:03:13 开始可见，保留环室部分。',
324:'冻结环室出口镜头的第 724 帧（从 0 起算）。公式和参数独立。',
325:'B 门门内背景和时钟像，包括开场背景叠化。',
326:'方块经过门的前后，B 门内及出射一侧。',
327:'小方块与 B 门近景。数字底色和格纹受影响明显。',
328:'只在转向 A 之前明显，约至 36:33:33。',
332:'约 36:53:13 起 B 门回到视野。',
333:'B 门的正反视角，环绕过程中有短暂离画。',
334:'B 门与前出小门同时入画。',
335:'B 门与前出小门，转向 A 后仍可见。',
336:'A 门内的一列小门。末帧供后面四段作背景。',
341:'黑区里的小门和标记随变焦放大。',
342:'开头复接变焦，之后是运动中的 B 门。',
343:'随 B 进入 A，出现不同层的小门。',
344:'口袋内环绕时可见的门像。',
345:'只计算主序列实际保留的 82 帧。',
346:'第 64 帧用于后面的原片小窗背景。',
347:'仅接缝处定格虚化背景。外部原片和小窗不受影响。',
348:'复接定格，随后归一随身钟。',
349:'双门静止待发，右侧门内有偏色。',
350:'前 127 帧沿用交会对时镜头，其后改用等大波镜头。',
351:'口袋展开中的门列。',
352:'多层门同时占据画面，纹理损失明显。',
353:'承接上一镜，近处的蓝移面积迅速减小。',
354:'远处仍有偏粉小门，面积较小。',
355:'影响集中在远处门列，面积较小。',
356:'最远几级小门，面积较小。',
357:'快退复用了先前的自穿和等大波画面，快进使用新初态。',
358:'最左侧小门间歇可见。',
359:'门列虚化背景与前景放大的双门，后者取自构造结论停留第 105 帧。',
360:'继续复用构造结论停留画面，公式高亮独立。',
361:'开头沿用上一镜，随后 B 门内的方块像和马赛克底图有偏色。',
362:'复用收缩镜头第 316 帧的马赛克结果，问号独立。',
363:'仅推入前约 30 帧复用问号与马赛克，桌面本身不受影响。',
373:'拉远沿用凝胶与钢，分镜墙底图为 12 月 9 日素材。',
374:'旧分镜墙和引力镜头独立于本次改动。'}
for j in range(337,341):note[j]='仅复用看向 A 的末帧作虚化背景。前景纸面图解独立，偏色主要在小窗进出时可见。'
for j in [329,330,331]:note[j]='外界红移一侧。抽取的同机位对照逐像素一致。'
for j in range(368,373):note[j]='A 门缩至足以触发该蓝移时已在镜外。B 门方向呈红移，材料应力单独着色。'
for j in range(422,428):note[j]='12 月 6 日旧版画面。新版样帧未写入主工程。'
coverage=[*range(323,364),*range(368,375),*range(422,428)]
def table(j):
 v,a,b,o,path,st,_=rows[j]; assert Path(path).is_file()
 cls=('原镜头' if j in direct else '沿用画面' if j in reuse else '未见此问题')
 refs='、'.join(f'{tc(k)} ({perc:.2f}%)' for k,m,_,_,_,perc in pairs if m==j)
 return [tc(a),tc(b),cls,Path(path).stem,note[j],refs,path]
headers=['入点','出点（不含）','判断','素材','受影响部位或排除依据','单帧对照时码及变化面积','素材路径']
with (out/'主工程_蓝移影响逐段清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
 wr=csv.writer(f);wr.writerow(headers);wr.writerows(table(j) for j in coverage)
def e(s):return html.escape(s)
records=[]
for k,j,(n,f),a,b,pct in pairs:
 records.append({'tc':tc(k),'label':Path(rows[j][4]).stem[4:],'n':j,'pct':round(pct,2),'a':datauri(a),'b':datauri(b)})
assert len(records)>30
first=next(i for i,v in enumerate(records) if v['tc']=='36:29:30')
trs=''
for j in coverage:
 a,b,cls,n,t,refs,path=table(j)
 samples=' '.join(f'<button onclick="pick({i},true)">{v["tc"]}</button>' for i,v in enumerate(records) if v['n']==j)
 trs+=f'<tr data-cat="{cls}"><td>{a}<br>{b}</td><td>{cls}</td><td>{e(n)}</td><td>{e(t)}</td><td>{samples}</td></tr>\n'
ext=json.loads((w/'extlist.json').read_text('utf8'))
more=''.join('<li>'+e(name)+f'　{n/3:.1f} 秒</li>' for name,n,c in ext if c)
head='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>《传送门》蓝移着色核查</title>
<style>
*{box-sizing:border-box}body{font:16px/1.65 "Microsoft YaHei",sans-serif;background:#111519;color:#e5e8eb;max-width:1400px;margin:auto;padding:2.4vw}h1{font-size:clamp(24px,3vw,38px);margin:.35em 0}h2{margin:1.6em 0 .45em} p{margin:.6em 0}small,.small{color:#aec1cf;font-size:14px} b,summary{color:#8de1c8}button,select{background:#202b33;color:#e8f4fc;font:inherit;border:1px solid #46535d;border-radius:5px;padding:.3em .62em;cursor:pointer;margin:.25em 0;max-width:100%}button:hover,button.sel{background:#29483e;border-color:#8de1c8}.duo{display:grid;grid-template-columns:1fr 1fr;gap:14px}img{width:100%;display:block;margin:.4em 0}#compare{scroll-margin:16px}.scroll{overflow:auto}table{width:100%;min-width:900px;border-collapse:collapse;font-size:14px}th{text-align:left;background:#202931}td,th{border-bottom:1px solid #313c44;padding:.6em;vertical-align:top}td:first-child{font-variant-numeric:tabular-nums}td:nth-child(1),td:nth-child(2){width:95px}td:nth-child(3),td:nth-child(4){width:31%}td button{font:14px monospace}summary{cursor:pointer}tr[data-cat="原镜头"] td:nth-child(2){color:#ffc088}tr[data-cat="沿用画面"] td:nth-child(2){color:#80d7ff}select{min-width:50%}nav{margin-bottom:.6em}@media(max-width:700px){.duo{grid-template-columns:1fr}body{padding:16px}select{width:100%;font-size:14px}}
</style><body><small>传送门　/　D 盘主序列　/　2026 年 12 月 18 日　/　60 fps</small><h1>蓝移着色影响核查</h1>
<p>第八节有 <b>29 段原镜头</b>和 <b>9 段沿用画面</b>涉及强制紫色。明显偏粉首次出现在 36:03:13，最后出现在 39:09:57。其间有多处离画、虚化或遮挡。</p>
<p>12 月 15 日加入黑白渐变时，着色器同时引入了固定色相。默认从约 1.625 倍蓝移开始混入紫色，2 倍时覆盖原有光谱色，再逐渐过渡到 64 倍的白色。关掉这一步可恢复棋盘和钟面纹理，门的几何、追光、频率和时钟没有改动。</p>
<h2 id="compare">原机位对照</h2><nav><select id="shots" aria-label="时码"></select> <button onclick="pick(idx-1)">上一帧</button> <button onclick="pick(idx+1)">下一帧</button></nav>
<div class="duo"><div>当前着色<img id="before" alt="当前着色"></div><div>保留光谱色和黑白渐变<img id="after" alt="去掉蓝移侧强制紫色"></div></div>
<p id="metric"></p><div class="small">同一组镜头参数离线渲染，640 × 360。仅切换蓝移一侧的强制紫色。面积按任一 RGB 通道相差超过 8 个灰阶的像素统计。此处是场景底图，不含后期字幕、公式和遮罩。</div>
<h2>主工程逐段记录</h2><p class="small">核对主序列 712 条视频轨条目，在 54 段候选底片上逐帧筛查 18,832 帧。结合渲染脚本、同机位对照、复用关系判断。色彩筛查采用 384 × 216 缩图，关键边界另查原分辨率。时码为分、秒、帧，表内出点不包含该帧。无对照按钮的条目按其源画面和成片核对。</p>
<nav id="filter"><button class="sel">全部</button> <button>原镜头</button> <button>沿用画面</button> <button>未见此问题</button></nav><div class="scroll"><table><thead><tr><th>入点 / 出点</th><th>判断</th><th>素材</th><th>核查说明</th><th>查看对照</th></tr></thead><tbody>'''
tail='''</tbody></table></div><h2>工程外的演示片</h2><details><summary>examples / weyl-flight　另有 11 个文件出现同类偏色</summary><p class="small">按每秒三帧抽查 13 个文件。所列时间为可复看的抽样点，含同一实验的不同导出。两支普通双门对照未见明显同类偏色。这些文件未计入主工程的 38 段。</p><ul>'''+more+'''</ul></details><p class="small">本次仅核查，未修改渲染器、素材及 Premiere 工程。</p><script>
const data='''+json.dumps(records,separators=(',',':'),ensure_ascii=False)+''';let idx=0;const by=id=>document.getElementById(id);
data.forEach((r,i)=>by('shots').add(new Option(r.tc+'　'+r.label,i)));
function pick(i,jump=false){idx=(i+data.length)%data.length;const r=data[idx];by('shots').value=idx;by('before').src=r.a;by('after').src=r.b;by('metric').textContent=r.tc+'　画面变化面积 '+r.pct.toFixed(2)+'%';if(jump)by('compare').scrollIntoView()}
by('shots').onchange=e=>pick(+e.target.value);
document.querySelectorAll('#filter button').forEach(el=>el.onclick=()=>{document.querySelectorAll('#filter button').forEach(b=>b.classList.toggle('sel',el===b));document.querySelectorAll('tbody tr').forEach(row=>row.hidden=el.textContent!=='全部'&&el.textContent!==row.dataset.cat)});
pick('''+str(first)+''');</script></body></html>'''
(out/'蓝移着色核查.html').write_text(head+trs+tail,'utf8')
print(len(records),sum(v['pct']>0 for v in records),len([1 for _,_,c in ext if c]),sum(rows[j][2]-rows[j][1] for j in coverage))
print([(v['tc'],v['pct']) for v in records if v['n'] in [345,350,357]])
