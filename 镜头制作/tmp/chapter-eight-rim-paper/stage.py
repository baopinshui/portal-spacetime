from compose_rim import *
def trace():
    xy=[]
    for k in range(576):
        folder='delivery' if k<508 else 'field'
        path=w/folder/f'{k}.jpg'
        data=json.loads(Path(str(path)+'.json').read_text())
        xy.append([*data['center'],data['s'],*data['eye']])
        assert Image.open(path).size==(1920,1080)
    xy=np.asarray(xy)
    assert np.all(np.isfinite(xy)) and np.diff(xy[:,2]).min()>=-1e-8
    assert xy[115:,0].min()>145 and xy[:,1].min()>250 and xy[:,1].max()<860
    print('center speed',np.linalg.norm(np.diff(xy[:,0:2],axis=0),axis=1).max(),xy[115:,:2].min(axis=0),xy[115:,:2].max(axis=0))
    px=[]
    for k in range(154,508):
        x,y=np.rint(xy[k,:2]).astype(int)
        img=cv2.imread(str(w/'delivery'/f'{k}.jpg'),cv2.IMREAD_REDUCED_COLOR_2)
        b,g,r=cv2.split(img[y//2-14:y//2+14,x//2-14:x//2+14])
        px.append(float(np.mean(b.astype(float)-r)))
    print('min blue at tile',min(px),px.index(min(px))+154)
    assert min(px)>15
def stage():
    for a,b,name,_,v in rows:
        proof(w/name,b-a,(1920,1080))
        if not (media/name).exists():shutil.copy2(w/name,media/name)
        assert (media/name).read_bytes()==(w/name).read_bytes()
    (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    src=w.parent/'chapter-eight-clean-cut'
    s=(src/'install.jsx').read_text('utf-8-sig').replace(src.as_posix(),w.as_posix())
    s=s.replace("133910,134287,'第八节_双向自由落体_固有时渐慢.mp4'","134895,135238,'第八节_门框恢复厚度.mp4'").replace('clips(v,begin,end).length','clips(v,v===0?135238:begin,end).length').replace('新增归位与零厚门切割','新增纸面跟拍与潮汐力')
    (w/'install.jsx').write_text(s,'utf-8-sig')
    s=(prior/'check.jsx').read_text('utf-8-sig').replace(prior.as_posix(),w.as_posix())
    s=re.sub(r'var samples=\[.*?\]','var samples='+str([start+k for k in [-1,0,31,62,161,162,224,283,351,400,401,502,548,635,743]]),s)
    (w/'check.jsx').write_text(s,'utf-8-sig')
    s=(src/'verify.py').read_text('utf8').replace('cap[477:479]','cap[479:482]')
    (w/'verify.py').write_text(s,'utf8')
trace()
stage()
