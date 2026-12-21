import base64,gzip,hashlib,uuid,sys,os,shutil,re
from pathlib import Path
from lxml import etree as ET
w=Path(__file__).resolve().parent
os.chdir(w.parents[1])
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions,dec
proj=Path('剪辑/传送门.prproj')
srt=Path('剪辑/传送门_字幕.srt')
old='在门框厚20cm，光速取到国际单位制结果的情景下，'
new=old.replace('20cm','18cm')
def patch(write=False):
 before=proj.read_bytes()
 root=ET.fromstring(gzip.decompress(before))
 caps=captions(proj)
 assert caps[483]==(135994,136311,old)
 assert [a for a,b,t in caps[482:492]]==[135820,135994,136311,136562,136801,137027,137226,137504,137782,137929]
 items=[b for b in root.iter('FormattedTextData') if b.text and old.encode() in base64.b64decode(b.text)]
 print('matches',len(items))
 b,=items
 v=base64.b64decode(b.text)
 assert dec(v)==old and v.count(old.encode())==1
 data=v.replace(old.encode(),new.encode())
 assert dec(data)==new and len(data)==len(v)
 b.text=base64.b64encode(data).decode('ascii')
 b.set('BinaryHash',str(uuid.UUID(hashlib.md5(data).hexdigest()[:24]+f'{len(data)+12:08x}')))
 stage=w/'caption.prproj'
 stage.write_bytes(gzip.compress(ET.tostring(root,encoding='UTF-8',xml_declaration=True),compresslevel=4,mtime=0))
 caps[483]=(135994,136311,new)
 assert captions(stage)==caps
 raw=srt.read_bytes()
 assert raw.count(old.encode())==1
 revised=raw.replace(old.encode(),new.encode())
 assert len(raw)==len(revised)
 print(caps[483],len(caps))
 if write:
    assert (w/'close-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
    assert not (w/'before-subtitle.prproj').exists()
    (w/'before-subtitle.prproj').write_bytes(before)
    (w/'before-subtitle.srt').write_bytes(raw)
    assert proj.read_bytes()==before and srt.read_bytes()==raw
    dest=w/'put.prproj'
    dest.write_bytes(stage.read_bytes())
    sub=w/'put.srt'
    sub.write_bytes(revised)
    os.replace(sub,srt)
    try:os.replace(dest,proj)
    except:
        srt.write_bytes(raw)
        raise
    assert captions(proj)==caps
def setup():
 for op in ['open','close','check']:
    src=w.parent/'line-sync-1214-frame'
    s=(src/(op+'.jsx')).read_text('utf-8-sig').replace(src.as_posix(),w.as_posix())
    if op=='check':
        samples=[135819,135820,135851,135913,136060,136311,136523,136700,136950,137036,137155,137177,137382,137521,137553,137743,137913,137928]
        s=re.sub(r'var samples=\[.*?\]', 'var samples='+str(samples),s)
    (w/(op+'.jsx')).write_text(s,'utf-8-sig')
 src=w.parent/'chapter-eight-clean-cut'
 s=(src/'install.jsx').read_text('utf-8-sig').replace(src.as_posix(),w.as_posix())
 s=s.replace("0,133910,134287,'第八节_双向自由落体_固有时渐慢.mp4'","0,135477,135820,'第八节_门框潮汐力与分布.mp4'").replace('新增归位与零厚门切割','新增门框测厚与凝胶三方向')
 assert '135477' in s and 'chapter-eight-clean-cut' not in s
 (w/'install.jsx').write_text(s,'utf-8-sig')
 s=(src/'verify.py').read_text('utf-8-sig').replace('cap[477:479]','cap[482:485]')
 s=s.replace("assert cap==captions(before)","""from subtitle import old,new,srt
assert cap==captions(before)
original=captions(w/'before-subtitle.prproj')
assert original[483]==(135994,136311,old)
original[483]=(135994,136311,new)
assert cap==original and srt.read_bytes()==(w/'before-subtitle.srt').read_bytes().replace(old.encode(),new.encode())""")
 (w/'review.py').write_text(s,'utf8')
if __name__=='__main__':
 setup()
 patch('--put' in sys.argv)
