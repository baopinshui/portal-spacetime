from generate import *
import re
def check():
    for m,n in [('metrics',720),('inset',160)]:
        data=np.loadtxt(wd/(m+'.csv'),delimiter=',')
        assert len(data)==n and np.isfinite(data).all()
        v=4 if m=='metrics' else 2
        print(m,'error',data[:,v].max(),'D',data[:,v+1].min(),data[:,v+2].max())
        assert data[:,v].max()<.001 and data[:,v+1].min()>0
    positions=[]
    for k in range(begin,end):
        p,aim,z=view(k)
        x,y=(xy(*p[1:3])-aim)*z+[480,540]
        positions.append((x,y))
        assert 16<x<944 and 115<y<958
        i,h,t,inside=p
        if k>begin and motion(k-1)[0]!=i:print('jump',k,i,x,y)
        assert abs(t+L/C*B**(-i)-(L+A*log(U/(h+A)))/C)<1e-9
    print('position bounds',np.min(positions,axis=0),np.max(positions,axis=0))
    for v in 'AB':
        data=info(v)
        for a,b,nm,_,_ in data:
            proof(wd/v/nm,b-a,(1920,1080))
        (wd/v/'edits.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
        src=(prior/'install.jsx').read_text('utf-8-sig').replace(prior.name,wd.name+'/'+v)
        src=src.replace('130697','132292').replace('130033','132040').replace('!==664','!==252')
        src=src.replace('第八节_双钟叠至低光速双门与待释放方块_逆时针环绕_门对齐.mp4',links[-1][-1].replace('.mp4','_靠近下门仰看.mp4'))
        src=src.replace('新增方块与地面系时空图','新增光线与仿射参数')
        (wd/('install'+v.lower()+'.jsx')).write_text(src,'utf-8-sig')
        s=(prior/'check.jsx').read_text('utf-8-sig').replace(prior.name,wd.name+'/'+v)
        s=re.sub(r'var samples=\[.*?\]','var samples='+str([edge-1]+[edge+k for k in samples]),s)
        (wd/('check'+v.lower()+'.jsx')).write_text(s,'utf-8-sig')
def review():
    sheet=Image.new('RGB',(1440,1080))
    for i,v in enumerate('AB'):
        path=wd/f'{v}_{versions[v]}_字幕预览.mp4'
        proof(path,1425,(1920,1080))
        checks=[0,244,413,444,679,1320] if not i else [80,245,413,758,913,1030]
        filt="select='"+"+".join([f'eq(n,{j})' for j in checks])+"',scale=480:270:in_color_matrix=bt709"
        data=sp.check_output([ff,'-v','error','-xerror','-i',path,'-vf',filt,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
        arr=np.frombuffer(data,np.uint8).reshape(6,270,480,3)
        for j,num in enumerate(checks):sheet.paste(Image.fromarray(arr[j]),(480*(j%3),270*(j//3+2*i)))
    sheet.save(wd/'review.jpg',quality=96,subsampling=0)
    sp.run([ff,'-v','error','-xerror','-i',wd/'小窗曝光对比_左A右B.mp4','-f','null','-'],check=True)
if __name__=='__main__':
    check()
    review()
