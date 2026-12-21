import struct
def preserve_icc(src, dst):
    with open(src,'rb') as f:
        lead=f.read(65536)
    index=lead.index(b'colrprof')-4
    size=struct.unpack_from('>I',lead,index)[0]
    profile=lead[index:index+size]
    assert profile[8:12]==b'prof' and len(profile)==size
    with open(dst,'r+b') as f:
        f.seek(0,2)
        end=f.tell()
        pos=0
        while pos<end:
            f.seek(pos)
            size,kind=struct.unpack('>I4s',f.read(8))
            assert size>=8
            if kind==b'moov':break
            pos+=size
        assert kind==b'moov' and pos+size==end
        f.seek(pos)
        moov=bytearray(f.read(size))
        parents=[0]
        current=0
        for kind in [b'trak',b'mdia',b'minf',b'stbl',b'stsd',b'avc1',b'colr']:
            tag=moov[current+4:current+8]
            cursor=current+8+({b'stsd':8,b'avc1':78}.get(bytes(tag),0))
            limit=current+struct.unpack_from('>I',moov,current)[0]
            while cursor<limit and moov[cursor+4:cursor+8]!=kind:
                skip=struct.unpack_from('>I',moov,cursor)[0]
                assert skip>=8
                cursor+=skip
            assert cursor<limit,kind
            current=cursor
            if kind!=b'colr':parents.append(current)
        prior=struct.unpack_from('>I',moov,current)[0]
        for offset in parents:struct.pack_into('>I',moov,offset,struct.unpack_from('>I',moov,offset)[0]+len(profile)-prior)
        moov[current:current+prior]=profile
        f.seek(pos);f.write(moov);f.truncate()
