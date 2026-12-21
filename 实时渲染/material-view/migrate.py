"""Copy current-metric PSOLID scenes to explicit physics metadata.

This one-time file conversion is the only place that knows the old orbit/roll
metadata convention. The renderer has no fallback geometry or special motion.
Original assets and collections are preserved; array payload bytes are unchanged.
"""
from pathlib import Path
import argparse, gzip, hashlib, json, math, shutil, struct
import h5py

def expected(meta):
    g=meta['geometry'];c=meta['c'];v=g['speed'];w=g['omega'];radius=g['radius']
    if g['motion'] not in ('roll','orbit'):raise ValueError('Unknown saved coordinate map')
    if meta.get('metric')!='common-motion-flat' or not math.isclose(meta['h'],2*meta['a']/math.pi,rel_tol=1e-10):raise ValueError('This is not a current-metric asset')
    gamma=1/math.sqrt(1-(v/c)**2);roll=g['motion']=='roll';period=c*2*math.pi/(gamma*w)
    control=dict(a=[0,0,0],omega=[0,0,w/c]) if roll else dict(a=[gamma*gamma*v*v/(radius*c*c),0,0],omega=[0,gamma*gamma*w/c,0])
    I=[[1,0,0],[0,1,0],[0,0,1]]
    return [dict(center=[g['exitX'],0,0],basis=I,velocity=[0,0,0],clock=0,gluing=dict(handedness='preserve',twist=0)),
        dict(center=[g['entryX'],0,0],basis=I if roll else [[-1,0,0],[0,1,0],[0,0,-1]],velocity=[0,0,-v/c],clock=0,
             motion=dict(mode='loop',reference=0,keys=[dict(tau=0,**control),dict(tau=period,**control)]))]

def equal(a,b):
    if isinstance(b,dict):return isinstance(a,dict) and all(k in a and equal(a[k],v) for k,v in b.items())
    if isinstance(b,list):return isinstance(a,list) and len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    if isinstance(b,(int,float)):return isinstance(a,(int,float)) and abs(a-b)<=2e-9*max(abs(b),1e-20)
    return a==b

def convert(source,out):
    source=Path(source);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    docs=[];scenes={}
    for p in source.glob('*.json'):
        doc=json.loads(p.read_text(encoding='utf-8-sig'))
        if doc.get('version') in ('portal-scene-collection-1','portal-elastic-scenes-1'):
            doc['version']='portal-scene-collection-1'
            for entry in doc['scenes']:
                s=entry['scene'];asset=s.get('elasticResult',{}).get('asset') or entry.get('asset')
                if asset:s.setdefault('elasticResult',{})['asset']=asset;scenes.setdefault(asset,[]).append(s)
                entry.pop('asset',None)
            docs.append((p.name,doc))
        elif 'params' in doc and 'mouths' in doc:
            asset=doc.get('elasticResult',{}).get('asset')
            if asset:scenes.setdefault(asset,[]).append(doc);docs.append((p.name,doc))
    report=[]
    for name,linked in scenes.items():
        src=source/name;target=out/name
        with gzip.open(src,'rb') as f:
            if f.read(8)!=b'PSOLID01':raise ValueError(str(src))
            n=struct.unpack('<I',f.read(4))[0];meta=json.loads(f.read(n));mouths=expected(meta)
            if 'R' not in meta:
                config=meta.get('sourceConfig')
                if not config:
                    original=Path(__file__).resolve().parents[1]/meta['source']
                    with h5py.File(original,'r') as raw:
                        if 'config_json' in raw.attrs:config=json.loads(raw.attrs['config_json'])
                        else:
                            # The original viewer's documented metadata
                            # convention fixed an omitted R to exactly 2 m.
                            # Resolve that convention ONCE, visibly, here.
                            config={'R':2.0};meta['radiusProvenance']='Resolved the archived PSOLID viewer convention R=2 m during explicit conversion'
                meta['R']=config['R'] if 'R' in config else config['geometry']['R']
            for s in linked:
                if not equal(s['mouths'],mouths) or not equal(s['params'],{k:meta[k] for k in ('R','a','h')}) or s['settings']['lightSpeed']!=meta['c']:raise ValueError('Scene mismatch: '+name)
            meta['physics']=dict(metric='portal-symmetric-new',c=meta['c'],params={k:meta[k] for k in ('R','a','h')},mouths=linked[0]['mouths'])
            meta.pop('geometry');meta['pair']=0
            header=json.dumps(meta,ensure_ascii=False,separators=(',',':')).encode('utf8');header+=b' '*((-len(header))%4)
            digest=hashlib.sha256();count=0;temp=target.with_suffix('.partial')
            with gzip.open(temp,'wb',compresslevel=2) as w:
                w.write(b'PSOLID01'+struct.pack('<I',len(header))+header)
                while chunk:=f.read(4*1024*1024):digest.update(chunk);count+=len(chunk);w.write(chunk)
            temp.replace(target)
        # Verify the copied numerical arrays, not just the new JSON header.
        check=hashlib.sha256()
        with gzip.open(target,'rb') as f:
            f.read(8);n=struct.unpack('<I',f.read(4))[0];f.read(n)
            while chunk:=f.read(4*1024*1024):check.update(chunk)
        if check.digest()!=digest.digest():raise ValueError('Numerical payload changed')
        for suffix in ('.lod.gz','.bvh.gz'):
            extra=source/name.replace('.psolid.gz',suffix)
            if extra.exists():shutil.copy2(extra,out/extra.name)
        report.append(dict(file=name,arrayBytes=count,arraySha256=digest.hexdigest(),outputBytes=target.stat().st_size))
        print(name,round(target.stat().st_size/1e6,1),'MB',flush=True)
    for name,doc in docs:(out/name).write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf8')
    (out/'migration-report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();convert(a.source,a.output)
