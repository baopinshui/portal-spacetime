from pathlib import Path
import base64,gzip,hashlib,re,struct,sys,uuid,os,shutil
from xml.etree import ElementTree as ET

w=Path(__file__).resolve().parent
root=w.parents[2];proj=root/'剪辑/传送门.prproj';T=4233600000
sys.path.insert(0,str(root/'tmp/chapter-six-intuition'))
from captions import captions
old='此处，颜色标识相对位移大小。';new='此处，颜色标识应变大小。'
def edit(install):
    packed=proj.read_bytes();raw=gzip.decompress(packed);x=ET.fromstring(raw);ids={n.get('ObjectID'):n for n in x}
    refs=x.find('CaptionDataClipTrack').findall('.//ClipItems/TrackItems/TrackItem')
    hits=[ids[n.get('ObjectRef')] for n in refs if ids[n.get('ObjectRef')].findtext('.//Start')==str(111251*T)]
    assert len(hits)==1 and hits[0].findtext('.//End')==str(111438*T)
    node=ids[hits[0].find('BlockVector/BlockVectorItem').get('ObjectRef')].find('FormattedTextData')
    body=base64.b64decode(node.text);needle=old.encode();value=new.encode();i=body.index(needle)
    assert body.count(needle)==1 and struct.unpack_from('<I',body,i-4)[0]==len(needle) and not any(body[i+len(needle):])
    b=bytearray(body[:i-4]+struct.pack('<I',len(value))+value+b'\0');b+=b'\0'*(-len(b)%4);struct.pack_into('<I',b,0,len(b)-12)
    oldhash=node.get('BinaryHash').encode()
    h=str(uuid.UUID(hashlib.md5(b).hexdigest()[:24]+f'{len(b)+12:08x}')).encode()
    pattern=rb'<FormattedTextData\b[^>]*>\s*'+re.escape(node.text.strip().encode())+rb'\s*</FormattedTextData>'
    matches=list(re.finditer(pattern,raw));assert len(matches)==1
    match=matches[0];blob=match.group();assert oldhash in blob
    replacement=blob.replace(oldhash,h).replace(node.text.strip().encode(),base64.b64encode(b))
    out=raw[:match.start()]+replacement+raw[match.end():]
    stage=w/'caption-staged.prproj';stage.write_bytes(gzip.compress(out,mtime=0))
    expected=captions(proj);j=expected.index((111251,111438,old));expected[j]=(111251,111438,new)
    assert captions(stage)==expected
    if install:
        assert not (w/'before-caption.prproj').exists() and proj.read_bytes()==packed
        shutil.copy2(proj,w/'before-caption.prproj');os.replace(stage,proj)
    print('Verified one caption;',len(expected),'cues;', 'installed' if install else 'staged')
if __name__=='__main__':edit('install' in sys.argv)
