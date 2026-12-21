from sidefilm import *
import re,shutil,subprocess as sp
def prep():
 (w/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')
 src=up
 for kind in ('relink','check'):
    s=(src/(kind+'.jsx')).read_text('utf-8-sig').replace(src.as_posix(),w.as_posix())
    if kind=='relink':
        s=s.replace('&&v===0&&','&&v===row[4]&&')
        assert 'v===row[4]' in s
    else:
        keys=[134286,134287,134496,134538,134539,134798,135075,135076,135107,135237,135820,136060,136530,136635,136759,136901,136992,137109,137177,137245,137350,137432,137553,137617,137744,137851,137928]
        s=re.sub(r'var samples=\[.*?\]', 'var samples='+str(keys),s)
        assert '137928' in s
    (w/(kind+'.jsx')).write_text(s,'utf-8-sig')
 s=(src/'verify.py').read_text('utf8').replace('video_row(0,','video_row(v,').replace('l,r,old,name in rows','l,r,old,name,v in rows').replace('print(\'removed\',a-b,\'added\',b-a)','print("Replaced",len(a-b),len(b-a))')
 (w/'review.py').write_text(s,'utf8')
def concatenate(rows,out):
 j=w/(out+'.txt')
 j.write_text(''.join("file '"+r[3]+"'\n" for r in rows),'utf8')
 path=w/(out+'.mp4')
 if not path.exists():sp.run([ff,'-v','error','-n','-f','concat','-safe','0','-i',j,'-c','copy','-movflags','+faststart',path],check=True)
 proof(path,sum(r[1]-r[0] for r in rows),(1920,1080))
 return path
def decode(path):
 proc=sp.Popen([ff,'-v','error','-i',path,'-vf','scale=448:252','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=sp.PIPE)
 changes=[]
 keys=[31,175,230,602,779,845,932,1005,1042,1090,1170,1291,1302,1330,1357,1402,1413,1426,1466,1520,1583,1680,1733,1788,1840,1894,1959,2040,2108,2108]
 out=Image.new('RGB',(3*448,10*252))
 for k in range(2109):
    b=proc.stdout.read(448*252*3);assert len(b)==448*252*3
    im=np.frombuffer(b,np.uint8).reshape(252,448,3)
    if k:changes.append(np.mean(cv2.absdiff(im,last),axis=(0,1,2)))
    if k in keys:
        j=keys.index(k)
        out.paste(Image.fromarray(im),((j%3)*448,j//3*252))
    last=im
 assert proc.wait()==0
 out.save('actual.jpg',quality=95)
 print('cut means',[(j,round(changes[j-1],2)) for j in cuts[1:-1]])
 print('fastest cuts after split',[(j+1,round(changes[j],2)) for j in np.argsort(changes[885:])[-8:]+885])
def stage():
 for i,(l,r,oldfile,file,tr) in enumerate(edits):
    a=np.loadtxt(w/f'log{i}.csv',delimiter=',')
    assert np.isfinite(a).all() and np.array_equal(a[:,0],np.arange(l,r)-(134287 if i<4 else start))
    assert a[:,2].max()<.001 and a[:,3].min()>0
    proof(w/file,r-l,(1920,1080))
    assert (media/oldfile).exists()
 for k in range(237,951):
    r=gluing(k)@np.diag([1,1,-1])@sc.layout(k)[2].T
    assert np.allclose(r,np.diag([-1,1,-1]))
 for k in range(981,2109):
    p,a,c,t,o,top,b=program(k)
    assert b==.5 and np.isfinite(p[0]).all()
    if min(abs(k-1357),abs(k-1733))<=45:assert o==0
 concatenate(edits[:3],'双门上下对齐与切割')
 path=concatenate(edits[4:],'门框测厚与三向应力分屏')
 decode(path)
 for _,_,_,name,_ in edits:
    if not (media/name).exists():shutil.copy2(w/name,media/name)
    assert (media/name).read_bytes()==(w/name).read_bytes()
if __name__=='__main__':
 prep()
 if 'stage' in sys.argv:stage()
