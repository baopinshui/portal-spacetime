from commit import *
import preview
out=deliver/'A_仿射参数回跳与居中问号.mp4'
def stage():
    assert json.loads((deliver/'edits.json').read_text('utf8'))==rows
    for a,b,nm,_,v in rows:
        src=deliver/nm
        if not v:proof(src,b-a,(1920,1080))
        if not (media/nm).exists():shutil.copy2(src,media/nm)
        assert (media/nm).read_bytes()==src.read_bytes()
    for name in ['install','check']:
        script=(wd/(name+'a.jsx')).read_text('utf-8-sig').replace('/chapter-eight-null/A/','/chapter-eight-null/selected/')
        script=script.replace('第八节_双钟叠至低光速双门与待释放方块_逆时针环绕.mp4','第八节_有限地面时间与光速极限_门对齐_靠近下门仰看.mp4')
        script=re.sub(r'var samples=\[.*?\]','var samples='+str([edge+k for k in samples2]),script)
        (wd/(name+'selected.jsx')).write_text(script,'utf-8-sig')
def review():
    join=deliver/'join.txt'
    join.write_text(''.join("file '"+row[2]+"'\n" for row in rows[:-1]),'utf8')
    args=['-f','concat','-safe','0','-i',join,'-i',deliver/rows[-1][2]]
    filt=[f'[1:v]setpts=PTS+{qstart}/60/TB[q]','[0:v][q]overlay=0:0[a0]']
    for i,(a,b) in enumerate(zip(cuts2,cuts2[1:])):
        args.extend(['-i',wd/f'cap{i}.png'])
        suffix=f'[a{i+1}]' if i<5 else ''
        filt.append(f"[a{i}][{i+2}:v]overlay=0:972:enable='between(n,{a},{b-1})'"+suffix)
    preview.encode(args,';'.join(filt),1425,out)
def proofpr():
    os.chdir(root)
    sys.path.insert(0,str(tmp/'chapter-six-intuition'))
    from captions import captions
    code=(tmp/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
    exec(code[code.index('def contents'):code.index('def alpha')],globals())
    before=deliver/'before.prproj';project=root/'剪辑/传送门.prproj'
    a,b=contents(before),contents(project)
    assert b==a+Counter(video_row(v,l,r,nm) for l,r,nm,_,v in rows)
    ca,cb=captions(before),captions(project)
    assert ca==cb
    print('Existing',sum(a.values()),'Inserted',sum((b-a).values()),'captions',len(cb))
    assert [(l-edge,r-edge)for l,r,t in cb if edge<=l<edge+1425]==list(zip(cuts2,cuts2[1:]))
    os.chdir(deliver)
    def pic(k):return np.asarray(Image.open(deliver/f'pr-{edge+k}.png').convert('RGB').resize((480,270),Image.Resampling.LANCZOS))
    sel=[365,510,604,678,679,680,785,786,1031,1281,1293,1424]
    sheet=np.vstack([np.hstack([pic(k) for k in sel[i:i+3]]) for i in range(0,len(sel),3)])
    Image.fromarray(sheet).save(deliver/'实帧.jpg',quality=96)
    filt="select='"+"+".join([f'eq(n,{j})' for j in samples2[1:]])+"',scale=480:270:in_color_matrix=bt709"
    raw=sp.check_output([ff,'-v','error','-xerror','-i',out,'-vf',filt,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
    frames=np.frombuffer(raw,np.uint8).reshape(len(samples2)-1,270,480,3)
    errors=[(cv2.absdiff(pic(k),f).mean(),k) for k,f in zip(samples2[1:],frames)]
    print('preview vs PR max MAE',max(errors))
    assert max(errors)[0]<4
    print('cut',cv2.absdiff(pic(-1),pic(0))[:235].mean())
    assert cv2.absdiff(pic(-1),pic(0))[:235].mean()<4
if __name__=='__main__':globals()[sys.argv[1]]()
