from pathlib import Path
import gzip
import hashlib
import json
import os
import shutil
import struct
import sys
import numpy as np

w=Path(__file__).resolve().parent
old=w.parent/'chapter-seven-speed-match'
sys.path.insert(0,str(old))
import trajectory as path

last_caption_frame=108142
delay=last_caption_frame-path.T0
cut=[path.boundaries[0]]+[b+delay for b in path.boundaries[1:]]
name='第六节_非惯性版本句末俯冲至中途'
release_frame=107826-cut[0]

def orbit(k):
    scene=path.prior.scene
    p=np.array(scene['pivot'])
    a=np.deg2rad(-4*k/60)
    c,s=np.cos(a),np.sin(a)
    rotation=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    def turn(field):
        return (p+rotation@(np.array(scene['poses'][0][field])-p)).tolist()
    return dict(q=turn('q'),aim=turn('aim'),fov=89.,ink=0.,up=[0,1,0],t=(k-504)/60)

def extra_packets(manifest,folder):
    # Every vertex is still in the stress-free rigid incoming cube during this
    # extension. Translate its 0.5 s swept atlas, including BVH and chart labels.
    base=manifest['packets'][0]
    assert base['start']==-8.5 and base['end']==-8.
    raw=gzip.decompress((old/'mesh-title'/base['file']).read_bytes())
    n=struct.unpack_from('<I',raw,8)[0];header=json.loads(raw[12:12+n])
    original={}
    for key,desc in header['arrays'].items():
        original[key]=np.frombuffer(raw,dtype=desc['dtype'],offset=12+n+desc['offset'],
                                     count=desc['bytes']//4).reshape(desc['shape'])
    result=[];velocity=3*path.prior.axis[2]
    for i,start in enumerate(np.arange(-14,-8.5,.5)):
        dest=folder/f'earlier-{i:02}.atlas.gz'
        if not dest.exists():
            a={k:v.copy() for k,v in original.items()}
            offset=start-base['start'];shift=offset*velocity
            a['position'][:,:,:3]+=shift;a['position'][:,:,3]+=offset
            labels=a['labels'];labels[:,:,1]-=3*offset
            labels[:,:,0]=np.hypot(labels[:,:,1],np.maximum(labels[:,:,2],0))
            tree=a['tree'];tree[:,:3]=np.nextafter((tree[:,:3]+shift).astype('f4'),-np.inf)
            tree[:,4:7]=np.nextafter((tree[:,4:7]+shift).astype('f4'),np.inf)
            tree[:,3]=np.nextafter(np.float32(start),np.float32(-np.inf))
            tree[:,7]=np.nextafter(np.float32(start+.5),np.float32(np.inf))
            h=dict(header,start=start,end=start+.5)
            data=json.dumps(h,separators=(',',':')).encode();data+=b' '*(-len(data)%4)
            with gzip.open(dest,'wb',compresslevel=1) as g:
                g.write(b'PMATLAS1'+struct.pack('<I',len(data))+data)
                for key in h['arrays']:g.write(a[key].tobytes())
        result.append(dict(base,file=dest.name,start=start,end=start+.5,
                           sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),bytes=dest.stat().st_size))
    return result

def link(src,dst):
    if not dst.exists():os.link(src,dst)

def make():
    olds=json.loads((old/'poses.json').read_text('utf8'))
    poses=[orbit(k) for k in range(-delay,0)]+olds
    (w/'poses.json').write_text(json.dumps(poses,separators=(',',':')),'utf8')
    folder=w/'mesh-title';folder.mkdir(exist_ok=True)
    m=json.loads((old/'first.json').read_text('utf8'))
    for p in m['packets']:link(old/'mesh-title'/p['file'],folder/p['file'])
    extra=extra_packets(m,folder)
    m.update(packets=extra+m['packets'],samples=[p['start'] for p in extra]+m['samples'],
             start=extra[0]['start'],worldBounds=[[-65,-5,-65],[20,10,18]])
    m['bytes']=sum(p['bytes'] for p in m['packets'])
    (w/'first.json').write_text(json.dumps(m,ensure_ascii=False),'utf8')
    for file in ['shot.html','ink.png']:shutil.copyfile(old/file,w/file)
    (w/'render.cjs').write_text((old/'render.cjs').read_text('utf8').replace('18718','18719'),'utf8')
    for folder in ('half','native'):(w/folder).mkdir(exist_ok=True)
    for k in range(delay,release_frame):link(old/'half'/f'f{k-delay:04}.png',w/'half'/f'f{k:04}.png')
    for k in range(delay+208,cut[1]-cut[0]):
        link(old/'native'/f'f{k-delay:04}.png',w/'native'/f'f{k:04}.png')
    print('New cuts',cut,'native renders',delay,release_frame,delay+208-1)

if __name__=='__main__':make()
