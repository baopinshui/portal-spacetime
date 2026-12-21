"""Raw and quantized exterior frames, transfer errors and lifecycle checks."""
from types import SimpleNamespace

import numpy as np
import pytest

from adaptive_io import AdaptiveArchive,ArchiveFull
from test_adaptive_io import info,sample
import exterior_io as ext


def _part(root,raw=False,limit=10**8):
    return SimpleNamespace(root=root,bytes=13,raw=raw,tol=1.e-8,_limit=lambda:limit)


@pytest.mark.parametrize('raw',[True,False])
@pytest.mark.parametrize('n',[0,1,327,8192,8193,23001])
def test_exterior_storage(tmp_path,raw,n):
    part=_part(tmp_path,raw)
    values=np.random.default_rng(n).uniform(-.8,.8,(20,n))
    if n:values[3,0]=-0.
    if n>=8192:values[:,:8192:7]=0.
    before=values.copy()
    row=ext.write(part,15,values)
    assert row['exterior_bytes']==part.bytes-13<=ext.bound(n)
    assert not list(tmp_path.glob('*.part'))
    np.testing.assert_array_equal(values.view('u8'),before.view('u8'))
    stored=ext.read(tmp_path,15)
    assert stored.flags.c_contiguous
    if raw:
        np.testing.assert_array_equal(values.view('u8'),stored.view('u8'))
    else:
        assert np.all(abs(values[:10]-stored[:10])<=part.tol)
        assert np.all(abs(values[10:]-stored[10:])<=100*part.tol)
    with pytest.raises(FileExistsError):ext.write(part,15,values)


def test_frame_fallback(tmp_path):
    values=np.zeros((20,2*ext._CELLS+1))
    values[2,ext._CELLS]=np.finfo(np.float64).max
    values[0,-1]=.123456789
    part=_part(tmp_path)
    row=ext.write(part,101,values)
    assert row['exterior_lossless_fallbacks']>=1
    check=ext.read(tmp_path,101)
    np.testing.assert_array_equal(values[:,:-1],check[:,:-1])
    assert abs(values[0,-1]-check[0,-1])<part.tol


@pytest.mark.parametrize('mode',['budget','nonfinite','crc','header','truncated','step','duplicate'])
def test_frame_validation(tmp_path,mode):
    values=np.full((20,2027),-.0123)
    if mode in ('budget','nonfinite','duplicate'):
        part=_part(tmp_path,limit=60 if mode=='budget' else 10**7)
        if mode=='nonfinite':values[0,0]=np.nan
        tmp=tmp_path/'exterior_000000000090.g4e.part'
        if mode=='duplicate':tmp.write_bytes(b'owner')
        with pytest.raises({'budget':ArchiveFull,'nonfinite':ValueError,'duplicate':FileExistsError}[mode]):
            ext.write(part,90,values)
        assert part.bytes==13
        assert not list(tmp_path.glob('*.g4e'))
        if mode=='duplicate':assert tmp.read_bytes()==b'owner'
        else:assert not tmp.exists()
        return
    row=ext.write(_part(tmp_path),90,values)
    src=tmp_path/row['exterior']
    if mode=='step':
        src.rename(tmp_path/'exterior_000000000091.g4e')
        with pytest.raises(ValueError,match='header'):ext.read(tmp_path,91)
        return
    data=bytearray(src.read_bytes())
    if mode=='truncated':data.pop()
    else:data[1 if mode=='header' else -1]^=1
    src.write_bytes(data)
    with pytest.raises(ValueError):ext.read(tmp_path,90)


def test_actual_segment(tmp_path):
    mesh=info(0)
    with AdaptiveArchive(tmp_path,0,4,window=4,tol=1.e-8,reserve=0) as ar:
        with ar.segment(mesh,0,4) as part:
            for step in range(5):
                metric=sample(step,mesh)
                values=np.full((20,400),step/3)
                extra=ext.write(part,step,values)
                part.push(step,metric,lambda:dict(metric=metric),extra)
                delta=abs(ext.read(part.root,step)-values)
                assert delta[:10].max()<=1.e-8 and delta[10:].max()<=1.e-6
    assert ar.bytes==sum(f.stat().st_size for f in tmp_path.rglob('*') if f.is_file())


def _packet(root,first,slabs):
    path=root/ext.packet_name(first,len(slabs))
    header=ext.packet_header(first,map(len,slabs))
    assert len(header)==ext.packet_overhead(len(slabs))
    with path.open('xb') as f:
        f.write(header)
        for data in slabs:f.write(data)
    return path


@pytest.mark.parametrize('raw',[True,False])
def test_encoded_packet_compatibility(tmp_path,raw):
    legacy=tmp_path/'legacy'
    legacy.mkdir()
    part=_part(legacy,raw)
    slabs=[]
    for step in (29,30,31,32):
        a=np.random.default_rng(step).normal(size=(20,8197))
        a[0,1]=-0.
        if step==30:a[1,-1]=1.e100
        if step==31:a.fill(0.)
        before=a.copy()
        data,row=ext.encode_frame(step,a,raw=raw,tol=part.tol)
        assert isinstance(data,bytes) and len(data)==row['exterior_bytes']<=ext.bound(a.shape[1])
        assert row==ext.write(part,step,a)
        assert data==(legacy/row['exterior']).read_bytes()
        np.testing.assert_array_equal(a.view('u8'),before.view('u8'))
        slabs.append(data)
    p=_packet(tmp_path,29,slabs[:3])
    short=_packet(tmp_path,32,slabs[3:])
    index=ext.SegmentIndex(tmp_path)
    offset=ext.packet_overhead(3)
    for k,slab in enumerate(slabs[:3]):
        direct=ext.read_at(p,29+k,offset,len(slab))
        np.testing.assert_array_equal(direct.view('u8'),ext.read(legacy,29+k).view('u8'))
        with pytest.raises(ValueError):ext.read_at(p,30+k,offset,len(slab))
        with pytest.raises(ValueError):ext.read_at(p,29+k,offset,len(slab)-1)
        offset+=len(slab)
    for step in (32,31,29,30,31):
        ref=ext.read(legacy,step).view('u8')
        for check in (index.read(step),ext.read(tmp_path,step),ext.read_packet(p if step<32 else short,step)):
            np.testing.assert_array_equal(check.view('u8'),ref)
    with pytest.raises(ValueError,match='outside'):ext.read_packet(p,32)
    with pytest.raises(FileNotFoundError):index.read(33)


def test_packet_index_reuse(tmp_path,monkeypatch):
    a=np.ones((20,37))
    ext.write(_part(tmp_path),40,a)
    slabs=[ext.encode_frame(i,a*i,raw=False,tol=1.e-8)[0] for i in range(41,46)]
    _packet(tmp_path,41,slabs[:3])
    _packet(tmp_path,44,slabs[3:])
    (tmp_path/(ext.packet_name(41,2)+'.part')).write_bytes(b'not published')
    calls=[]
    orig_table=ext._offset_table
    orig_glob=ext.Path.glob
    def table(f,size):
        calls.append('index')
        return orig_table(f,size)
    def glob(self,*args,**kwargs):
        if self==tmp_path:calls.append('glob')
        return orig_glob(self,*args,**kwargs)
    monkeypatch.setattr(ext,'_offset_table',table)
    monkeypatch.setattr(ext.Path,'glob',glob)
    for step in (45,44,40,41,43,42):
        np.testing.assert_allclose(ext.read(tmp_path,step),a*(1 if step==40 else step))
    assert calls==['glob','index','index']


def test_packet_64_bit_offsets():
    header=ext.packet_header(10,[5*2**30,101])
    offsets=ext.struct.unpack_from('<3Q',header,ext._PACKET.size)
    assert offsets==(len(header),len(header)+5*2**30,len(header)+5*2**30+101)
    for first,lengths in [(0,[]),(0,[0]),(10**12-1,[80,80]),(-1,[64])]:
        with pytest.raises(ValueError):ext.packet_header(first,lengths)


@pytest.mark.parametrize('mode',['crc','length','trailing','offset','short-frame','payload','swapped',
                                'overlap','filename'])
def test_packet_damage(tmp_path,mode):
    a=np.ones((20,32))
    chunks=[ext.encode_frame(i,a*i,raw=True,tol=0.)[0] for i in (5,6)]
    p=_packet(tmp_path,5,chunks)
    data=bytearray(p.read_bytes())
    n=ext.packet_overhead(2)
    if mode=='crc':data[n-5]^=1
    elif mode=='length':data.pop()
    elif mode=='trailing':data.extend(b'x')
    elif mode=='offset':
        ext.struct.pack_into('<Q',data,ext._PACKET.size+8,n-1)
        ext._CRC.pack_into(data,n-4,ext.zlib.crc32(data[:n-4]))
    elif mode=='short-frame':
        data[:n]=ext.packet_header(5,[len(chunks[0])-1,len(chunks[1])+1])
    elif mode=='payload':
        # The second frame remains readable by a direct seek. The first
        # is checked only if requested, never decoded to reach the next one.
        data[n+len(chunks[0])-1]^=1
        p.write_bytes(data)
        np.testing.assert_array_equal(ext.read_packet(p,6),a*6)
    elif mode=='swapped':data[n:]=chunks[1]+chunks[0]
    elif mode=='overlap':_packet(tmp_path,6,chunks[1:])
    elif mode=='filename':
        p.rename(tmp_path/ext.packet_name(4,2))
        with pytest.raises(ValueError,match='name'):ext.read(tmp_path,5)
        return
    p.write_bytes(data)
    with pytest.raises(ValueError):ext.read(tmp_path,5)


def test_packet_atlas_handoff(tmp_path,monkeypatch):
    # Use the adaptive two-segment test geometry with repeated absolute step
    # 2 on distinct grids. Publish both packets instead of individual frames.
    import test_atlas_replay as atlas
    packets={}
    def collect(part,step,values):
        data,row=ext.encode_frame(step,values,raw=part.raw,tol=part.tol)
        packets.setdefault(part.root,[]).append((step,data))
        return row
    monkeypatch.setattr(ext,'write',collect)
    atlas._write(tmp_path,'redshift')
    assert len(packets)==2
    for root,frames in packets.items():
        _packet(root,frames[0][0],[data for _,data in frames])
    with atlas.replay.Spacetime(tmp_path) as st:
        ray=st.backtrace(1.1,(0.,0.,.2),(0.,0.,1.),sheet=1,substeps=4)
        np.testing.assert_allclose(ray.xyz[:,2],.2+ray.tau+.5*ray.tau**2-1.1-.605,atol=1.e-13)
        np.testing.assert_allclose(ray.frequency,1.,atol=1.e-13)
        np.testing.assert_allclose(ray.null,0.,atol=1.e-13)
        assert np.unique(ray.sheet).size==2
