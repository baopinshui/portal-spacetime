from sign_light import *
import cv2 as cv
from PIL import Image,ImageFont,ImageDraw
q=tracks()
def raw(p,k,n=1):
    b=sp.check_output([ff,'-v','error','-nostdin','-threads','3','-ss',str(k/60),'-i',p,'-frames:v',str(n),'-filter_threads','2','-vf','scale=in_range=tv:out_range=pc:in_color_matrix=bt709:flags=accurate_rnd','-pix_fmt','rgb24','-f','rawvideo','-'])
    return np.frombuffer(b,np.uint8).reshape(n,1080,1920,3)
def photo(f):
    y=f[:170,925:998,:]@[.2126,.7152,.0722]
    return [y[28:60,:9].mean(), y[86:93,39:57].mean()]
def check():
    for j in (421,422):
        new=work/f'{j}.mp4'
        verify(new,q[j][2]-q[j][1])
        sp.run([ff,'-v','error','-xerror','-nostdin','-threads','4','-i',new,'-f','null','-'],check=True)
    incoming=raw(output(423),0,6)
    end=raw(work/'422.mp4',311,6)
    old=raw(q[422][4],311,6)
    for f in (old,end):
        series=np.array([photo(a) for a in [*f,*incoming]])
        print('plate & letter',series.round(2).tolist(),flush=True)
        print('delta',np.diff(series,axis=0)[5])
    assert abs(np.diff(series,axis=0)[5]).max()<3
    for j in range(421,428):
        assert q[j][3]==0 and (j<423 or output(j).samefile(q[j][4]))
    thumb=[]
    for j in range(421,427):
        a,b=[work/f'{k}.mp4' if k<=422 else output(k) for k in (j,j+1)]
        z=raw(a,q[j][2]-q[j][1]-2,2)
        x=raw(b,0,2)
        scores=[]
        for v,v2 in [(z[0],z[1]),(z[1],x[0]),(x[0],x[1])]:
            d=cv.absdiff(v,v2);scores.append([round(float(d.mean()),3),round(float(d[:240].mean()),3)])
        print(tc(q[j][2]),'frame and top strip', scores)
        thumb.append(np.hstack([cv.resize(t,(480,270),interpolation=cv.INTER_AREA) for t in [z[1],x[0]]]))
    cv.imwrite(str(work/'cuts.jpg'),np.vstack(thumb)[:,:,::-1],[cv.IMWRITE_JPEG_QUALITY,96])
    sheet=Image.new('RGB',(908,500),'#191c21')
    d=ImageDraw.Draw(sheet)
    f=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',21)
    for i,label in enumerate(['修改前','修改后']):
        d.text((50+449*i,18),label,font=f,fill='#f3f4f6')
        for l,im in enumerate([(old if i==0 else end)[-1],incoming[0]]):
            cx=10+449*i+221*l
            tile=Image.fromarray(im[:198,909:1017,:]).resize((216,396),Image.Resampling.NEAREST)
            sheet.paste(tile,(cx,61))
            d.text((cx+47,460),'00:44:43:'+str(47+l),font=f,fill='#f3f4f6')
    sheet.save(work/'A门牌接缝对照.png')
    (work/'checked.json').write_text(json.dumps([q[j] for j in [421,422]],ensure_ascii=False),'utf8')
if __name__=='__main__':check()
