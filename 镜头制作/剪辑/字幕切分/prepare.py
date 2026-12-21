from pathlib import Path
import json,re,unicodedata
O=Path(r'D:\传送门\剪辑\字幕切分'); data=json.loads((O/'源文分析.json').read_text(encoding='utf8'))
count=lambda s:sum(unicodedata.category(c)[0] not in 'PZC' for c in s)
text=''.join(p['text'] for p in data['paragraphs'])
# Candidate cuts occur only after punctuation; keep paired ellipsis/dash intact.
bounds={0:0,len(text):0}
for m in re.finditer(r'[，。！？；：、,!?;:]|——|……',text):
 end=m.end()
 if end<len(text) and text[end] in '”’':end+=1
 bounds[end]=0
# Existing opening quote permits splitting before the quoted video title.
pos=text.index('“当你把小传送门放进大传送门时');bounds[pos]=12
positions=sorted(bounds); blocked=[]
for a,b in zip(positions,positions[1:]):
 if count(text[a:b])>30:blocked.append(dict(start=a,end=b,chars=count(text[a:b]),text=text[a:b]))
print(json.dumps(blocked,ensure_ascii=False,indent=2))
(O/'切分准备.json').write_text(json.dumps(dict(text=text,bounds=bounds,blocked=blocked),ensure_ascii=False,indent=2),encoding='utf8')
