from pathlib import Path
import xml.etree.ElementTree as ET,gzip,sys,shutil,base64,uuid,hashlib,os,struct,re,json
here=Path(__file__).resolve().parent
root=here.parents[1];os.chdir(root)
sys.path.insert(0,str(root/'tmp/chapter-six-intuition'))
from captions import captions,dec
project=root/'剪辑/传送门.prproj'
old='对于光也是同理，在重力出现的xxx秒后，'
new=old.replace('xxx','约2.01')
backup=here/'before-subtitle.prproj'
def stage(install):
    orig=project.read_bytes()
    xml=gzip.decompress(orig)
    t=ET.fromstring(xml)
    ids={x.get('ObjectID'):x for x in t}
    i,=[x for x in t.findall("CaptionDataClipTrackItem") if int(x.findtext('.//Start')or 0)==132292*4233600000]
    block=ids[i.find('BlockVector/BlockVectorItem').get('ObjectRef')]
    item=block.find('FormattedTextData')
    assert sum(z.get('ObjectRef')==block.get('ObjectID') for z in t.iter('BlockVectorItem'))==1
    raw=item.text.encode();ident=item.get('BinaryHash').encode()
    assert xml.count(raw)==xml.count(ident)==1
    source=(root/'tmp/line-sync-1214-gravity/stage.py').read_text('utf8')
    exec(source[source.index('def reword'):source.index('timing=list(zip')],globals())
    assert dec(base64.b64decode(raw))==old
    reword(block,new)
    xml=xml.replace(raw,item.text.encode()+raw[len(raw.rstrip()):]).replace(ident,item.get('BinaryHash').encode())
    path=here/'subtitle-stage.prproj'
    path.write_bytes(gzip.compress(xml,compresslevel=3,mtime=0))
    c=captions(project)
    assert (132292,132537,old) in c
    check=[(a,b,new if a==132292 else s) for a,b,s in c]
    assert captions(path)==check
    subset=[(a-132292,b-132292,s) for a,b,s in check if 132292<=a<133717]
    print(len(check),subset)
    (here/'cues.json').write_text(json.dumps(subset,ensure_ascii=False),'utf8')
    if install:
        assert not backup.exists() and (here/'close-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
        assert orig==project.read_bytes()
        shutil.copy2(project,backup)
        assert orig==backup.read_bytes()
        os.replace(path,project)
        assert gzip.decompress(project.read_bytes())==xml
        print('subtitle updated')
def scripts():
    folder=here.parent/'line-sync-1214-gravity'
    s=(folder/'close.jsx').read_text('utf-8-sig').replace(folder.name,here.name)
    s=s[:s.index('||Number(s.end)')]+")throw Error('incorrect project');\n "+s[s.index('var savePos='):]
    (here/'close.jsx').write_text(s,'utf-8-sig')
    (here/'open.jsx').write_text((folder/'open.jsx').read_text('utf-8-sig').replace(folder.name,here.name),'utf-8-sig')
    s=(here.parent/'chapter-eight-aligned/check.jsx').read_text('utf-8-sig').replace('chapter-eight-aligned',here.name)
    s=re.sub(r'var samples=\[.*?\]', 'var samples=[132291,132293,132536,132537]',s)
    (here/'proof.jsx').write_text(s,'utf-8-sig')
if __name__=='__main__':
    scripts()
    stage('--replace' in sys.argv)
