from direct import *
import shutil,subprocess as sp
def verify():
 stats=np.vstack([np.loadtxt(w/f'stats{i}.csv',delimiter=',') for i in range(len(rows))])
 assert np.array_equal(stats[:,0],np.arange(2109)) and np.isfinite(stats).all()
 assert np.max(stats[:,2])<.001 and stats[:,3].min()>0
 print('stats',stats.max(axis=0))
 for c,d in enumerate(manifests):
    assert d['a']==.09 and d['c']==299792458 and d['R']==2. and d['material']==manifests[0]['material']
    tt=np.array([action(k)[3] for k in range(cuts[4+c],cuts[5+c])])
    assert max(abs(np.diff(tt)-1./380))<1.e-10
    print(cases[c],tt[0],tt[-1],d['source'])
 for a,b,name,_,v in rows:
    proof(w/name,b-a,(1920,1080))
 j=w/'join.txt'
 j.write_text(''.join("file '"+row[2]+"'\n" for row in rows),'utf8')
 dst=w/'门框测厚与凝胶三方向.mp4'
 if not dst.exists():sp.run([ff,'-v','error','-n','-f','concat','-safe','0','-i',j,'-c','copy','-movflags','+faststart',dst],check=True)
 proof(dst,2109,(1920,1080))
 proc=sp.Popen([ff,'-v','error','-i',dst,'-vf','scale=384:216','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=sp.PIPE)
 mov=Image.new('RGB',(384*4,216*5))
 indices=[1,30,145,236,492,580,683,884,983,1120,1216,1356,1357,1548,1630,1732,1733,1927,2000,2108]
 diffs=[]
 for k in range(2109):
    b=proc.stdout.read(384*216*3)
    assert len(b)==384*216*3
    m=np.frombuffer(b,np.uint8)
    if k:diffs.append(float(cv2.absdiff(m,prev).mean()))
    prev=m.copy()
    if k in indices:
        i=indices.index(k)
        mov.paste(Image.frombytes('RGB',(384,216),b),(i%4*384,i//4*216))
 assert proc.wait()==0
 mov.save(w/'assembly.jpg',quality=95)
 print('largest frame changes',[(i+1,round(diffs[i],2)) for i in np.argsort(diffs)[-10:]])
 print('seams',[(k,round(diffs[k-1],2)) for k in cuts[1:-1]])
def stage():
 for a,b,name,_,v in rows:
    if not (media/name).exists():shutil.copy2(w/name,media/name)
    assert (media/name).read_bytes()==(w/name).read_bytes()
 (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
if __name__=='__main__':verify();stage()
