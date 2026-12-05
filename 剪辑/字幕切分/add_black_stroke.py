from pathlib import Path
import gzip,xml.etree.ElementTree as E,base64,struct,uuid,hashlib,shutil,datetime,copy,json
import prtextstyle_schema_reader as f
P=Path(r'D:\传送门\剪辑\传送门.prproj');original=P.read_bytes();root=E.fromstring(gzip.decompress(original));ids={e.get('ObjectID'):e for e in root if e.get('ObjectID')};uids={e.get('ObjectUID'):e for e in root if e.get('ObjectUID')}
track=root.find('CaptionDataClipTrack');refs=track.findall('.//TrackItems/TrackItem');targets=[]
for ref in refs:
 item=ids[ref.get('ObjectRef')];targets.append(ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')].find('FormattedTextData'))
targets.append(track.find('CaptionDataTemplateStyle'))
style=uids[track.find('ParentStyle').get('ObjectURef')];comp=ids[style.find('Component').get('ObjectRef')];param=ids[comp.find('.//Param[@Index="0"]').get('ObjectRef')];targets.append(param.find('StartKeyframeValue'))
expected=base64.b64decode(targets[0].text)[:400]
def patch(raw):
 assert raw[4:400]==expected[4:400],'Unrecognized style layout'
 before,sem=f.decode_payload(raw)
 assert sem['strokes'][0]['color']=={'r':0,'g':0,'b':0}
 # Expand only the run-attribute table by four bytes for its enabled flag.
 cut=364;delta=4;move=lambda n:n+delta if n>=cut else n
 out=bytearray(raw[:cut]+b'\x01\0\0\0'+raw[cut:])
 for table in [16,96,168,192,220,228,284,344,368,384,396]:
  vt=table-struct.unpack_from('<i',raw,table)[0];assert f.vtable_of(raw,table)
  struct.pack_into('<i',out,move(table),move(table)-move(vt))
 for pointer in [288,348,356]:
  target=pointer+struct.unpack_from('<I',raw,pointer)[0];assert target>=cut
  struct.pack_into('<I',out,move(pointer),move(target)-move(pointer))
 struct.pack_into('<H',out,298,24) # attributes object size
 struct.pack_into('<H',out,310,20) # field 5: enabled boolean offset
 struct.pack_into('<f',out,352,3.0) # field 6: stroke width
 struct.pack_into('<I',out,0,len(out)-12)
 after,asem=f.decode_payload(bytes(out))
 # Decode the known text field directly, avoiding heuristic string/table ambiguity.
 after['preview_runs'][0]['preview_text']=f.read_string(out,288+f.u32(out,288))
 before['preview_runs'][0]['preview_text']=f.read_string(raw,288+f.u32(raw,288))
 check=copy.deepcopy(before);check['preview_runs'][0]['attributes']['stroke_enabled']=True;check['preview_runs'][0]['attributes']['stroke_width']=3.0
 assert after==check,(after,check)
 assert asem['strokes'][0]['enabled'] and asem['strokes'][0]['width_px']==3
 assert raw[400:]==out[404:] # text bytes unchanged
 return bytes(out)
changes={}
for e in targets:
 oldtext=e.text;attrs=dict(e.attrib);raw=patch(base64.b64decode(oldtext));e.text=base64.b64encode(raw).decode();e.set('BinaryHash',str(uuid.UUID(hashlib.md5(raw).hexdigest()[:24]+f'{len(raw)+12:08x}')));changes[id(e)]=(oldtext,attrs)
newdata=gzip.compress(E.tostring(root,encoding='utf-8',xml_declaration=True))
# Restore only the edited payloads in memory: the entire original XML tree must match.
for e in targets:
 oldtext,attrs=changes[id(e)];e.text=oldtext;e.attrib.clear();e.attrib.update(attrs)
assert E.tostring(root)==E.tostring(E.fromstring(gzip.decompress(original)))
check=E.fromstring(gzip.decompress(newdata));ci={e.get('ObjectID'):e for e in check if e.get('ObjectID')}
for ref in check.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem'):
 item=ci[ref.get('ObjectRef')];raw=base64.b64decode(ci[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')].findtext('FormattedTextData'));_,sem=f.decode_payload(raw);assert sem['strokes'][0]['enabled'] and sem['strokes'][0]['width_px']==3 and sem['strokes'][0]['color']=={'r':0,'g':0,'b':0}
backup=P.parent/'字幕切分'/('传送门_添加黑描边前_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'.prproj');shutil.copy2(P,backup)
assert P.read_bytes()==original
P.write_bytes(newdata)
assert P.read_bytes()==newdata
print(json.dumps(dict(captions=len(refs),style_payloads=len(targets),stroke_color='#000000',stroke_width=3,backup=str(backup),only_style_payloads_changed=True),ensure_ascii=False))
