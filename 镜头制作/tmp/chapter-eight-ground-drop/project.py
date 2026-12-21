from export import *
import shutil,re,gzip,xml.etree.ElementTree as ET
from collections import Counter
prev=tmp/'chapter-eight-transfer'
project=root/'剪辑/传送门.prproj'
def scripts():
    (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    s=(prev/'install.jsx').read_text('utf-8-sig').replace(prev.name,w.name)
    s=s[:s.index('    function fx(')]+s[s.index('    var already=true;'):]
    s=s.replace('Math.max(rows[0][2],rows[1][2])','rows[rows.length-1][2]').replace('130033','130697').replace('129768','130033').replace('!==265','!==664')
    s=s.replace('第八节_门内曲率与双门走时.mp4','第八节_双钟叠至低光速双门与待释放方块_逆时针环绕.mp4')
    s=s.replace('            if(row[0]===1)inset(here[0]);','').replace('新增背景与推导回放','新增方块与地面系时空图')
    assert 'inset(' not in s
    (w/'install.jsx').write_text(s,'utf-8-sig')
    s=(prev/'check.jsx').read_text('utf-8-sig').replace(prev.name,w.name)
    s=re.sub(r'var samples=\[.*?\]','var samples='+str([base+k for k in samples]),s)
    (w/'check.jsx').write_text(s,'utf-8-sig')
def prepare():
    scripts()
    results=np.loadtxt(w/'camera/audit.csv',delimiter=',')
    assert results.shape==(count,8) and np.all(results[:,0]==np.arange(count))
    assert np.isfinite(results).all() and results[:,5].max()<.001 and results[:,6].min()>0
    print('all frames; peak residual, min D, max D',results[:,5].max(),results[:,6].min(),results[:,7].max())
    assert np.allclose(results[:,1],[width(i) for i in range(count)])
    assert np.allclose(results[turn:,3]-results[turn:,2],delta)
    assert np.all(np.diff(results[:,2])>=0)
    assert np.all(np.diff(center[:,0])>0) and np.all(np.diff(center[:,4])>0)
    print('max unresolved tail on chart px',272*(last-center[-1,4]/5))
    for l,r,name,_,v in rows:
        proof(out/name,r-l,(1920,1080))
    proof(preview,count,(1920,1080))
    sp.run([ff,'-v','error','-xerror','-i',preview,'-f','null','-'],check=True)
    for l,r,name,_,v in rows:
        if not (media/name).exists():shutil.copy2(out/name,media/name)
        assert (out/name).read_bytes()==(media/name).read_bytes()
def check():
    os.chdir(root)
    sys.path.insert(0,str(tmp/'chapter-six-intuition'))
    from captions import captions
    code=(tmp/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
    exec(code[code.index('def contents'):code.index('def alpha')],globals())
    before=w/'before.prproj'
    a,b=contents(before),contents(project)
    assert b==a+Counter(video_row(v,l,r,nm) for l,r,nm,_,v in rows)
    ca,cb=captions(before),captions(project)
    assert ca==cb
    assert [(l,r) for l,r,t in cb if base<=l<cuts[-1]]==list(zip(cuts,cuts[1:]))
    print('Existing items',sum(a.values()),'Inserted',sum((b-a).values()),'captions',len(cb))
    os.chdir(w)
    def actual(k):
        return Image.open(w/f'pr-{base+k}.png').convert('RGB')
    def small(pic):
        return pic.resize((480,270),Image.Resampling.LANCZOS)
    errors=[]
    for k in samples[1:]:
        act=np.asarray(small(actual(k)))
        ref=np.asarray(Image.open(w/f'ref{k}.png'))
        errors.append((k,cv2.absdiff(act[:237],ref[:237]).mean()))
    print('Max MAE',max(errors,key=lambda v:v[1]),'PR frames',len(samples))
    seq=[0,167,265,355,460,496,740,816,910,1091,1313,1594]
    sheet=Image.new('RGB',(1440,1080))
    for j,k in enumerate(seq):sheet.paste(small(actual(k)),(480*(j%3),270*(j//3)))
    sheet.save(w/'地面系落体_PR核对.jpg',quality=95,subsampling=0)
    assert max(x[1] for x in errors)<5
    # Check a reference image at the join and preserve the actual PR captions outside this measurement.
    mae=cv2.absdiff(np.array(actual(-1))[:945,330:],np.array(actual(0))[:945,330:]).mean()
    print('entrance',mae)
    assert mae<6
if __name__=='__main__':
    if '--pr' in sys.argv:check()
    elif '--scripts' in sys.argv:scripts()
    else:prepare()
