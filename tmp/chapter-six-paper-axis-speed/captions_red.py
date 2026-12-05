from pathlib import Path
import base64,gzip,hashlib,re,struct,sys,uuid
from lxml import etree as ET

w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parents[1]/'剪辑/字幕切分'))
import prtextstyle_schema_reader as fb

def put(b,i,n):struct.pack_into('<I',b,i,n)
def styles(raw):
    root=12+fb.u32(raw,12)
    sty=fb.get_offset_target(raw,root,0,'table')
    runs=fb.decode_vector_elements(raw,sty,0)
    out=[]
    for r in runs:
        sp=fb.field_slots(raw,r)[0][0][0];s=sp+fb.u32(raw,sp)
        a=fb.get_offset_target(raw,r,1,'table')
        out.append((fb.read_string(raw,s),fb.decode_preview_attributes(raw,a)))
    return out

def emphasize(raw):
    [(text,attrs)]=styles(raw)
    pieces=[s for s in re.split('(貌似)',text) if s]
    assert fb.read_string(raw,404)==text and fb.u32(raw,268)==1 and fb.vtable_of(raw,344)==(296,48,24)
    assert set(fb.field_slots(raw,344)[0])=={1,4,5,6,21} and fb.vtable_of(raw,388)==(378,10,8)
    # Preserve the style header, original font, black stroke, and all run attributes.
    out=bytearray(raw[:268]+struct.pack('<I',len(pieces))+bytes(4*len(pieces)))
    for i,s in enumerate(pieces):
        base=len(out)
        frag=bytearray(raw[276:404])
        if s=='貌似':
            cut=368-276
            frag[cut:cut]=bytes(4)
            struct.pack_into('<H',frag,298-276,28)
            struct.pack_into('<H',frag,304-276,24)
            for pos in (348,360):put(frag,pos-276,fb.u32(raw,pos)+4)
            color=len(frag)
            frag+=raw[388:396]
            struct.pack_into('<i',frag,color,color-(378-276+4))
            frag[color+5:color+8]=bytes((255,0,0))
            put(frag,cut,color-cut)
        target=len(frag);val=s.encode('utf8')
        frag+=struct.pack('<I',len(val))+val+b'\0'
        frag+=bytes(-len(frag)%4)
        put(frag,288-276,target-(288-276))
        out+=frag
        slot=272+i*4;put(out,slot,base+8-slot)
    put(out,0,len(out)-12)
    segments=styles(out);assert len(segments)==len(pieces)
    for (s,a),piece in zip(segments,pieces):
        assert s==piece
        expected=dict(attrs)
        if s=='貌似':expected.update(fill_color={'r':255,'g':0,'b':0},fill_color_present=True)
        assert a==expected,(s,a,expected)
    return bytes(out)

def allblocks(tree):
    ids={n.get('ObjectID'):n for n in tree if n.get('ObjectID')}
    for tr in tree.findall('CaptionDataClipTrack'):
        for ref in tr.findall('.//ClipItems/TrackItems/TrackItem'):
            item=ids[ref.get('ObjectRef')]
            for part in item.findall('./BlockVector/BlockVectorItem'):
                yield item,ids[part.get('ObjectRef')].find('FormattedTextData')

if __name__=='__main__':
    r=ET.fromstring(gzip.decompress((w/'before-传送门.prproj').read_bytes()));changed=[]
    for item,e in allblocks(r):
        raw=base64.b64decode(e.text)
        if '貌似'.encode() not in raw:continue
        new=emphasize(raw);e.text=base64.b64encode(new).decode()
        e.set('BinaryHash',str(uuid.UUID(hashlib.md5(new).hexdigest()[:24]+f'{len(new)+12:08x}')))
        changed.append(int(item.findtext('.//Start'))//4233600000)
    assert len(changed)==6
    (w/'staged.prproj').write_bytes(gzip.compress(ET.tostring(r,encoding='UTF-8',xml_declaration=True),mtime=0))
    print('Styled six captions',changed)
