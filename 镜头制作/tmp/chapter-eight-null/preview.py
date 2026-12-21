from generate import *
from 分割线 import divider
def encode(args,filters,n,out):
    sp.run([ff,'-v','error','-y','-xerror','-filter_complex_threads','3',*args,'-filter_complex',filters,'-an','-frames:v',str(n),'-c:v','libx264','-preset','veryfast','-threads','7','-crf','12','-pix_fmt','yuv420p','-g','60','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv','-movflags','+faststart',out],check=True)
    proof(out,n,(1920,1080))
def cap(v):
    args=['-i',mainfilm(v)]
    filt=[]
    for j,(a,b) in enumerate(zip(cuts2,cuts2[1:])):
        f=wd/f'cap{j}.png'
        pic=Image.open(wd/f'pr-{edge+max(1,a)}.png')
        assert pic.getbbox()[1]>969
        pic.crop((0,972,1920,1050)).save(f)
        args+=['-i',f]
        src='0:v' if j==0 else 'x'+str(j)
        dst='[x'+str(j+1)+']' if j<5 else ''
        filt.append(f"[{src}][{j+1}:v]overlay=0:972:enable='between(n,{a},{b-1})'"+dst)
    encode(args,';'.join(filt),1425,wd/f'{v}_{versions[v]}_字幕预览.mp4')
def compare():
    divider(960,1080,60)[0].save(wd/'bar.png')
    args=['-ss','3.6','-i',mainfilm('A'),'-ss','3.6','-i',mainfilm('B'),'-i',wd/'bar.png']
    encode(args,'[0:v]crop=960:1080:0:0[l];[1:v]crop=960:1080:0:0[r];[l][r]hstack=inputs=2[ab];[ab][2:v]overlay=958:0',288,wd/'小窗曝光对比_左A右B.mp4')
if __name__=='__main__':
    compare()
    for v in 'AB':cap(v)
