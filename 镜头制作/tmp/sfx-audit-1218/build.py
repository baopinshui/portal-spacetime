from scan import *
from html import escape as esc
import csv,base64
out=root/'视频输出'/'全片音效勘察'
out.mkdir(exist_ok=True,parents=True)
names={'A':'优先','B':'建议','C':'可选','D':'待画面'}
notes=(w/'notes.txt').read_text('utf8').replace('11:10:48','11:10:48')
for key,line in [
('12:10:46','11:32:51|11:53:33|C|度规问号|如果前一句的时钟疑问已给了音，这里可以静默。否则在度规问号第一次出现时给一个短悬音。|110'),
('18:39:54','18:16:45|18:20:44|C|待定函数的问号|与第四节度规问号共用音型，旁白密时省略。|155'),
('34:21:43','34:06:44|34:13:19|B|厚门内收缩再回弹|受力时轻轻压紧，脱离时给短促弹性复原声，别用 MC 游戏音。|307'),
('37:22:45','37:18:56|37:22:45|C|纸面光路反向追溯|从相机处反吸一次，入纸面后减掉，不把画上的正向箭头配成反向飞行。|337'),
('39:53:30','39:37:37|39:48:47|B|软材料通过时变门|39:42:41 前后随着视角转到出口，给一次闷软的拉伸声，内部有残余应力，避免配成撕裂。|369\n39:48:47|39:50:26|C|凝胶与钢双屏推入|随两边一起推入，给一次向上掠过的轻声，右侧金属碰撞留到第九节。|370')]:
 notes=notes.replace('\n'+key+'|','\n'+line+'\n'+key+'|')
notes=notes.replace('40:23:05|40:32:41','40:23:05|40:27:57').replace('45:18:28|45:30:20','45:18:28|45:24:37').replace('。|426','。|699').replace('这里没有无字幕空档','两句字幕紧接').replace('口播照常','口播照常').replace('33:08 附近落到绿色块','33:08 附近经过绿色块').replace('片头 38 帧','这段开头 38 帧')
samples=json.loads((w/'samples.json').read_text('utf8'))
special={'00:45:56','10:44:57','12:21:37','12:23:19','32:31:23','32:38:59','32:41:01','32:41:14','32:45:01','33:05:27','40:01:39','40:16:47','40:17:18','40:18:25'}
refs={'12:23:19':r'D:\类空观者\视频，音频，剪辑\meme.mp4  ·  原声前约 14 帧近静音。整条音频提前小窗 8 帧放置，或裁去 14 帧后对齐闪白。峰值很高，先降增益。','10:44:57':'JOJO 时停、时间恢复，分别找起音和解除两段。','40:01:39':'来自逐行稿括注，尚未安排独立插片时长。','32:31:23':'MC 黏液块放置、红砂岩放置。两声错开十帧是建议。','32:38:59':'MC 黏液块交互。用位移记录找回弹节拍。','32:41:14':'MC 石质方块破坏。按当前裂缝及粒子动画定位。'}
groups={};items=[]
for line in notes.splitlines():
 if not line.strip():continue
 if '|' not in line:
    sec=line;groups[sec]=[];continue
 a,b,pr,title,n,idx=line.split('|')
 af,bf=frame(a),frame(b)
 assert af<bf and tc(af)==a and tc(bf)==b
 if items:assert items[-1][4]<=af
 quote=next((t for x,y,t in cues if x<bf and y>af),'').strip()
 src=tr=''
 if idx!='-':
    v,x,y,_,_,p,*_=rows[int(idx)]
    assert af<y and bf>x
    tr=f'V{v}';src=Path(p).name
 key='梗与游戏' if a in special else ''
 item=[sec,pr+' '+names[pr],'00:'+a,'00:'+b,af,bf,title,n,key,quote,tr,src,refs.get(a,'')]
 items.append(item);groups[sec].append(item)
freq=collections.Counter(r[1][0]for r in items)
assert set(samples)<=set(r[2][3:]for r in items)
assert max(r[2]for r in rows)==frame('45:53:12') and cues[-1][1]==frame('47:03:31')
with (out/'音效施工清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
 t=csv.writer(f)
 t.writerow(['章节','优先级','定位入点 60fps','观察终点 60fps','入点帧号','终点帧号','画面事件','落点与声音建议','专题','定位字幕','参考轨道','参考素材','原声与备注'])
 t.writerows(items)
def button(k,t):return f'<button data-k="{k}" aria-pressed="{str(k=="*").lower()}">{t}</button>'
btns=button('*','全部 '+str(len(items)))+button('special',f'梗与游戏 {len(special)}')+''.join(button(k,k+' '+v+' '+str(freq[k]))for k,v in names.items())
menu=''.join(f'<option>{s}</option>'for s in groups)
body=[]
for s,g in groups.items():
 body.append(f'<section><h2>{s} <small>{len(g)} 处</small></h2>')
 for row in g:
    _,level,start,end,af,bf,title,n,tag,q,v,src,ref=row
    pr=level[0];a=start[3:];b=end[3:]
    shot=''
    if a in samples:
        for track,ts,img in samples[a]:
            data=base64.b64encode((w/img).read_bytes()).decode()
            shot+=f'<figure><img loading="lazy" width="256" height="144" src="data:image/jpeg;base64,{data}" alt="{ts} {esc(title)}"><figcaption>V{track}　{ts}</figcaption></figure>'
        shot='<div class="shots">'+shot+'</div>'
    extra=(f'<p class="ref">{esc(ref)}</p>' if ref else '')
    if q or src:
        extra+='<details><summary>定位字幕与素材</summary>'+('<p>'+esc(q)+'</p>'if q else '')+(f'<p>{v}　{esc(src)}</p>'if src else '')+'</details>'
    body.append(f'<article data-p="{pr}" data-special="{int(bool(tag))}"><div class="stamp"><b>{a}</b><span>至 {b}</span></div><div class="entry"><h3><em class="{pr}">{level}</em>{esc(title)}</h3><p>{esc(n)}</p>{extra}{shot}</div></article>')
 body.append('</section>')
page=(w/'page.txt').read_text('utf8').replace('@BUTTONS@',btns).replace('@MENU@',menu).replace('@BODY@','\n'.join(body)).replace('@TOTAL@',str(len(items)))
(out/'音效施工清单.html').write_text(page,'utf8')
print(freq,len(items),len(samples),sum(map(len,samples.values())),len(page),out)
