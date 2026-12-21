from render import *
import csv
from contextlib import ExitStack
names=['重力地面系_上下门固定机位','重力地面系_仰视上门','重力地面系_上下门固定机位_读数']
def encoder(name):
    args=[str(ff),'-v','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{F}','-r',str(FPS),'-i','pipe:0','-an','-filter_threads','1','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','4','-crf','13','-preset','veryfast','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(here/(name+'.mp4'))]
    return subprocess.Popen(args,stdin=subprocess.PIPE,bufsize=2**20)
cn=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',27)
mono=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',31)
def readings(raw,T,up,down):
    ns=W*3*88
    im=Image.frombytes('RGB',(W,88),raw[:ns])
    draw=ImageDraw.Draw(im)
    def label(x,txt,font=mono,anchor='lm'):
        draw.text((x,43),txt,anchor=anchor,font=font,fill=(255,255,255),stroke_width=2,stroke_fill=(12,19,31))
    label(34,'上望',cn)
    label(112,f'D = {up:.3f}')
    label(960,f'T = {T:+.3f} s',anchor='mm')
    label(1886,'下望',cn,'rm')
    label(1808,f'D = {down:.3f}',anchor='rm')
    return im.tobytes()+raw[ns:]
def film():
    assert frames==600 and (frames-1)/FPS-5<T_h<=frames/FPS-5
    lens=Lens(4)
    with ExitStack() as stack:
        dst=[stack.enter_context(encoder(name)) for name in names]
        log=csv.writer(stack.enter_context((here/'axial.csv').open('w',encoding='utf8',newline='')))
        log.writerow(['frame','T_ground_s','upper_crossings_since_0','upper_D_axis','lower_crossings_since_0','lower_D_axis'])
        for i in range(frames):
            T=i/FPS-5.
            u=axis(T,True);d=axis(T,False)
            log.writerow([i,T,*u,*d])
            lens.set_map(T)
            raw=lens.capture(True)
            dst[0].stdin.write(raw)
            dst[2].stdin.write(readings(raw,T,u[1],d[1]))
            dst[1].stdin.write(lens.capture(False))
            if i%60==0 or i==frames-1:print('frame',i, 'T',T,'D',u[1],d[1],flush=True)
        for process in dst:process.stdin.close()
        for process in dst:assert process.wait()==0
    print('encoding complete',flush=True)
if __name__=='__main__':film()

