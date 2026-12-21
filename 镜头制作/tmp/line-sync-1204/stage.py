from examine import *
import shutil,uuid,os
for f in (source,full,project,srt):
 dst=D/('before-'+f.name)
 if not dst.exists():shutil.copy2(f,dst)
 assert dst.read_bytes()==f.read_bytes()
early=caps[197:199]
assert len(early)==2 and caps[196]==lines[196] and caps[199]==lines[197]
target=lines[:197]+early+lines[197:]
assert diffs(caps,target)==[('replace',256,258,256,262)]
assert max(map(width,target))<=30
(D/'target.json').write_text(json.dumps(target,ensure_ascii=False),'utf8')
before=old_doc;linesdoc=[p.text for p in Document(source).paragraphs]
after=list(before);afterlines=list(linesdoc)
assert linesdoc.count(caps[199])==1
i=afterlines.index(caps[199]);afterlines[i:i]=early
def change_once(pars,old,new):
 hits=[i for i,t in enumerate(pars) if old in t];assert len(hits)==1 and pars[hits[0]].count(old)==1,old
 pars[hits[0]]=pars[hits[0]].replace(old,new)
change_once(after,caps[199],''.join(early)+caps[199])
change_once(after,caps[256]+caps[257],''.join(target[256:262]))
change_once(after,'强行给定引力势路径无关的唯一','强行给定引力势路径无关且唯一')
assert strip_brackets(''.join(after))==''.join(target)
(D/'paragraphs.json').write_text(json.dumps([afterlines,after],ensure_ascii=False),'utf8')
# Edit live Word documents in place with narrow, anchored Word ranges, including a native paragraph per screen.
def vb(t):return '"'+t.replace('"','""').replace('\r','" & vbCr & "')+'"'
vbs=['Option Explicit','Dim w,fs,a,b,r,pos','Set fs=CreateObject("Scripting.FileSystemObject")','Set w=GetObject(,"Word.Application")']
for dname,f in [('a',source),('b',full)]:
 vbs += [f'Set {dname}=w.Documents.Item({vb(f.name)})',f'If LCase({dname}.FullName)<>LCase(fs.GetAbsolutePathName({vb(f.name)})) Or Not {dname}.Saved Or {dname}.ReadOnly Or {dname}.TrackRevisions Then Err.Raise 5,,"Word state"']
vbs += ['Function Locate(doc,needle)','Dim x','Set x=doc.Content.Duplicate','With x.Find','.ClearFormatting','.Text=needle','.Forward=True','.Wrap=0','.Format=False','.MatchCase=True','.MatchWildcards=False','If Not .Execute Then Err.Raise 5,,"Anchor missing: " & needle','End With','If x.Text<>needle Then Err.Raise 5,,"Anchor mismatch"','Locate=x.Start','End Function']
def edit(var,anchor,offset,old,text):
 return [f'pos=Locate({var},{vb(anchor)})+{offset}',f'Set r={var}.Range(pos,pos+{len(old)})',f'If r.Text<>{vb(old)} Then Err.Raise 5,,"Span changed"',f'r.Text={vb(text)}']
vbs+=edit('a',caps[199],0,'','\r'.join(early)+'\r')
vbs+=edit('b',caps[199],0,'',''.join(early))
start='无空间记忆的传送门时空”'
# Replace just the comma, preserving surrounding styles and existing formula text.
vbs+=edit('b',start+'，角加速度和平动加速度',len(start),'，','。'+''.join(target[257:261])+'而')
vbs+=edit('b','强行给定引力势路径无关的唯一',len('强行给定引力势路径无关'),'的','且')
vbs+=['a.Save','b.Save','WScript.Echo "saved both"']
(D/'word.vbs').write_text('\r\n'.join(vbs),'utf-16')
# Frontier is the outgoing caption end, closing the manually added 226-frame gap.
assert starts[257]-ends[256]==226 and len(rows)==486
dur=lambda t:Fraction(int(width(t)*2)*150,23)+30
base=ends[256];phase=[Fraction(i,46) for i in range(-23,23)];acc=Fraction(0)
for j in range(256,222,-1):
 acc+=dur(caps[j])
 candidates=[p for p in phase if floor(base+p-acc+Fraction(1,2))==starts[j]]
 if not candidates:break
 phase=candidates
frac=phase[len(phase)//2]; newends=[]
for text in target[257:262]:
 frac+=dur(text);newends.append(base+floor(frac+Fraction(1,2)))
shift=newends[-1]-ends[257]
bt=starts[:257]+[base]+newends[:-1]+[x+shift for x in starts[258:]]
et=ends[:257]+newends+[x+shift for x in ends[258:]]
assert len(bt)==len(et)==len(target) and all(et[i]==bt[i+1] for i in range(255,len(et)-1))
root=X.fromstring(gzip.decompress(project.read_bytes()))
ids={x.get('ObjectID'):x for x in root if x.get('ObjectID')}
items=root.find('CaptionDataClipTrack').find('.//TrackItems');refs=sorted(items,key=lambda x:int(ids[x.get('ObjectRef')].findtext('.//Start')))
def nodes(ref):
 item=ids[ref.get('ObjectRef')];chain=ids[item.find('.//Components').get('ObjectRef')];sub=ids[item.find('.//SubClip').get('ObjectRef')]
 return item,chain,sub,ids[sub.find('Clip').get('ObjectRef')],ids[item.find('BlockVector/BlockVectorItem').get('ObjectRef')]
def fresh(ref):
 group=copy.deepcopy(nodes(ref));nid=max(map(int,ids))+1
 mapping={e.get('ObjectID'):str(nid+i) for i,e in enumerate(group)}
 for e in group:
  e.set('ObjectID',mapping[e.get('ObjectID')]);ids[e.get('ObjectID')]=e
  for child in e.iter():
   if child.get('ObjectRef') in mapping:child.set('ObjectRef',mapping[child.get('ObjectRef')])
   if child.tag=='ClipID':child.text=str(uuid.uuid4())
  root.append(e)
 result=copy.deepcopy(ref);result.set('ObjectRef',group[0].get('ObjectID'))
 return result
order=refs[:257]+[fresh(refs[257]) for _ in range(4)]+refs[257:]
assert list(items)==refs
for i in range(4):items.insert(257+i,order[257+i])
for i in range(256,len(target)):
 ref=order[i];ref.set('Index',str(i));item,_,_,clip,block=nodes(ref)
 fd=block.find('FormattedTextData');raw=base64.b64decode(fd.text);old=dec(raw)
 if old!=target[i]:
  needle=old.encode();p=raw.index(needle)
  assert raw.count(needle)==1 and int.from_bytes(raw[p-4:p],'little')==len(needle) and not any(raw[p+len(needle):])
  sub=target[i].encode();blob=bytearray(raw[:p-4]+struct.pack('<I',len(sub))+sub+b'\x00')
  blob.extend(b'\x00'*(-len(blob)%4));struct.pack_into('<I',blob,0,len(blob)-12)
  fd.text=base64.b64encode(blob).decode();fd.set('BinaryHash',str(uuid.UUID(hashlib.md5(blob).hexdigest()[:24]+f'{len(blob)+12:08x}')))
 item.find('.//Start').text=str(bt[i]*T);item.find('.//End').text=str(et[i]*T)
 assert clip.findtext('.//InPoint')=='0'
 clip.find('.//OutPoint').text=str((et[i]-bt[i])*T)
seq=next(x for x in root.findall('Sequence') if x.findtext('Name')=='传送门')
for e in root.xpath('./AudioSequenceSource|./VideoSequenceSource'):
 if e.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
  n=e.find('OriginalDuration');n.text=str(max(int(n.text),et[-1]*T))
z=seq.find('./Node/Properties/Monitor.ProgramZoomOut')
if z is not None and z.text==str(ends[-1]*T):z.text=str(et[-1]*T)
out=D/project.name;out.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
newrows=get(out)
assert [(int(s)//T,int(e)//T,dec(base64.b64decode(v))) for s,e,v in newrows]==list(zip(bt,et,target))
assert newrows[:256]==rows[:256]
def stamp(f):
 ms=(f*1000+30)//60
 return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
(D/srt.name).write_bytes(('\r\n\r\n'.join(f'{i+1}\r\n{stamp(b)} --> {stamp(e)}\r\n{t}' for i,(b,e,t) in enumerate(zip(bt,et,target)))+'\r\n').encode('utf-8-sig'))
print('Ready: ',len(target),'screens. Insert start',base,'ends',newends,'downstream offset',shift)
