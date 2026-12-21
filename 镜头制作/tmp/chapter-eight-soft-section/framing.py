from motion import *
rig=json.loads((p/'rig.json').read_text('utf8'))
data=np.memmap(folder/'saved.bin','<f4','r',shape=(301,rig['topo']['nv'],4))
def area(o):
    k=o['k']
    b=k>245
    idx=o['clockB' if b else 'clockA']
    lo=min(299,int(idx))
    q=mix(data[lo,:,:3],data[lo+1,:,:3],idx-lo)*([-1,1,1] if b else [1,1,-1])* (1 if b else o['scale'])
    q[:,0]+= D if b else -D
    x,y,z=np.asarray(o['axes'])@(q-o['eye']).T
    X=960+960*x/z/o['tan'];Y=540-960*y/z/o['tan']
    return np.array([X.min(),Y.min(),X.max(),Y.max()])
allb=np.array([area(o) for o in rig['frames']])
for k in [1,44,82,125,187,211,277,304,318,344,366,389,411,440,475,512,552,580,606,620]:
    print(k,allb[k].round().astype(int))
for a,b in [(0,188),(304,620)]:
    print(allb[a:b].min(0).round().astype(int),allb[a:b].max(0).round().astype(int))
