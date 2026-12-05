"""Upgrade a committed v3.3 atlas from its recorded H5, preserving every interval."""
import argparse, concurrent.futures, gzip, json, struct, time
from pathlib import Path
import numpy as np,h5py
import hashlib
from fragments import fragments,centers,sphere_records
import export as ex


def init(folder_name,stage_name):
 global folder,stage,meta
 folder=Path(folder_name);stage=Path(stage_name)
 meta=json.loads((folder/'result.material.json').read_text(encoding='utf8'))


def packet(job):
 i,p,geometry,small_refs=job
 compressed=(folder/p['file']).read_bytes()
 if hashlib.sha256(compressed).hexdigest()!=p['sha256']:raise ValueError('Source packet checksum: '+p['file'])
 raw=gzip.decompress(compressed)
 size=struct.unpack_from('<I',raw,8)[0];header=json.loads(raw[12:12+size])
 arrays={k:np.frombuffer(raw,dtype=a['dtype'],count=a['bytes']//4,offset=12+size+a['offset']).reshape(a['shape']) for k,a in header['arrays'].items()}
 keep=arrays['fields'][:,0,2]<.5
 if len(small_refs):
  ref=arrays['material'][:,0,:3].copy().view('V12').ravel()
  keep &= ~np.isin(ref,small_refs.view('V12').ravel())
 chunks=[[arrays[k][keep] for k in ('position','labels','material','fields','charts')]]
 c0,c1,r,free,groups=geometry
 if len(r):chunks+=sphere_records(c0,c1,r,meta,p['start'],p['end'],[m['center'] for m in meta['physics']['mouths']],ex.atlas_records)
 rec=[np.concatenate(a) for a in zip(*chunks)]
 tree,order,roots=ex.hierarchy(rec[0],rec[4])
 arrays={k:rec[j][order] for j,k in enumerate(('position','labels','material','fields','charts'))};arrays['tree']=tree
 desc=ex.write_packet(stage/f'spheres-{i:05}.atlas.gz',arrays,dict(start=p['start'],end=p['end'],roots=roots,prisms=len(order),freeMassNodes=free,displaySpheres=len(r),smallClusters=groups))
 outer=rec[0][rec[4]<2,:,:3]
 return i,desc,([outer.min(axis=(0,1)).tolist(),outer.max(axis=(0,1)).tolist()] if len(outer) else None)
def run(target):
 target=Path(target).resolve()
 staging=target.parent/('.'+target.name+'-volume-staging')
 init(target,staging)
 if meta.get('fragmentModel')=='volume-spheres-1':return
 staging.mkdir(exist_ok=True)
 with h5py.File(meta['source'],'r') as f,concurrent.futures.ProcessPoolExecutor(4,initializer=init,initargs=(target,staging)) as pool:
  tr=f['trajectory'];times=tr['time'][:];tets=f['mesh/tets'][:];ref=f['mesh/reference'][:].astype('f4');mass=f['mesh/mass'][:]
  vol=mass.sum()/meta['material']['rho']/len(mass);stride=int(np.ceil(len(mass)/4096)) if meta['maxFreeMassNodes']>4096 else 1
  prev=None;pending=set();results=[];maxgroups=0;maxspheres=0
  for i,p in enumerate(meta['packets']):
   def frame(t):
    k=int(np.searchsorted(times,t));assert k==len(times) or abs(times[k]-t)<1e-9;return k
   a,b=frame(p['start']),frame(p['end'])
   if not i:q=tr['q'][a]
   nextq=tr['q'][b] if b<len(times) else f['final/q'][:]
   active=tr['fields'][a,:,0]<1
   if prev is None or not np.array_equal(prev,active):
    small,ids,group,counts,w,free=fragments(tets,active,mass,stride);prev=active
    attached=np.zeros(len(mass),bool);attached[tets[active].ravel()]=True
    small_refs=np.ascontiguousarray(ref[small&attached]);r=np.cbrt(3*counts*vol/(4*np.pi))
   ng=int(np.count_nonzero(counts>1));maxgroups=max(ng,maxgroups);maxspheres=max(maxspheres,len(r))
   pending.add(pool.submit(packet,(i,p,(centers(q,ids,group,w),centers(nextq,ids,group,w),r,free,ng),small_refs)))
   q=nextq
   if len(pending)>=7:
    done,pending=concurrent.futures.wait(pending,return_when=concurrent.futures.FIRST_COMPLETED);results.extend(x.result() for x in done)
   if i%20==0:print(i,flush=True)
  results.extend(x.result() for x in pending)
  results.sort();packets=[row[1] for row in results];bounds=np.array([row[2] for row in results if row[2]])
  meta.update(fragmentModel='volume-spheres-1',meanNodeVolume=vol,fragmentNodeLimit=8,isolatedNodeStride=stride,maxSmallClusters=maxgroups,maxDisplayedSpheres=maxspheres,particleDisplay='Volume-equivalent spheres. Isolated node selection by stable reference ID. All connected components with 2 to 8 nodes retained.',packets=packets,bytes=sum(p['bytes'] for p in packets),worldBounds=[bounds[:,0].min(axis=0).tolist(),bounds[:,1].max(axis=0).tolist()])
  (stage/'result.material.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
  publish(target,staging)
def publish(target,staging):
 manifest=json.loads((staging/'result.material.json').read_text(encoding='utf8'))
 old=json.loads((target/'result.material.json').read_text(encoding='utf8'))
 if manifest['samples']!=old['samples'] or manifest['source']!=old['source']:raise ValueError('Scene changed during export')
 for packet in manifest['packets']:
  name=packet['file'];file=staging/name
  if not file.exists():file=target/name
  if file.stat().st_size!=packet['bytes'] or hashlib.sha256(file.read_bytes()).hexdigest()!=packet['sha256']:raise ValueError(name)
  if file.parent==staging:file.replace(target/name)
 (staging/'result.material.json').replace(target/'result.material.json')
 summary=target/'display-summary.json'
 if summary.exists():
  value=json.loads(summary.read_text(encoding='utf8'));value['bytes']=manifest['bytes']
  temp=summary.with_suffix('.tmp');temp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8');temp.replace(summary)
 print('Volume spheres ready:',target,flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('folder',type=Path,nargs='+')
 parser.add_argument('--wait-for-batch',type=Path,help='Existing exporter status for an in-flight direction')
 args=parser.parse_args()
 for directory in args.folder:
  if args.wait_for_batch:
   while not (directory/'result.material.json').exists():
    status=json.loads(args.wait_for_batch.read_text(encoding='utf8'))
    if status['status'] in ('failed','finished'):raise RuntimeError('Direction missing: '+str(directory))
    time.sleep(5)
  run(directory)
