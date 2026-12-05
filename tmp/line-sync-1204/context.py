from examine import *
hist=B/'tmp/line-sync-1202c'
srts=srt.read_text('utf-8-sig').strip().split('\n\n')
st=['\n'.join(s.splitlines()[2:]) for s in srts]
print('srt',len(st))
for i in range(182,205):print(i,starts[i],ends[i],caps[i])
for fname in [hist/'传送门.prproj', B/'tmp/chapter-five-v33-handoff/retime/before.prproj',B/'tmp/chapter-five-v33-handoff/axis-right/before.prproj']:
 prev=sorted(get(fname),key=lambda x:int(x[0]));q=[dec(base64.b64decode(x[2])) for x in prev]
 print(fname,'len',len(prev),'delta',[(o,i,j,k,l) for o,i,j,k,l in diffs(q,caps)],'local',[(int(r[0])//T,int(r[1])//T,t) for r,t in zip(prev,q) if '因为我们跟随' in t or t==caps[196] or t==caps[199]])
print('srt vs target',diffs(st,lines))
print('full length / group lengths',[(i,len(x),len(y),x[:12],y[:12]) for i,(x,y) in enumerate(zip([p for p in old_doc if p.strip()],groups))])
