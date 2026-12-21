from lens import *
from PIL import ImageDraw,ImageFont
import csv
def label(raw,st):
    height=82
    cut=1920*4*height
    im=Image.frombytes('RGBA',(1920,height),raw[:cut])
    pen=ImageDraw.Draw(im)
    for x,txt,font in [(28,'向上',fontcn),(668,'向下',fontcn),(1308,'侧视',fontcn),(206,f'τ = {st.proper:.4f} s',ft),(869,'已穿门',fontcn),(968,f'{st.n:2d}',ft),(1542,'8 倍慢放',fontcn)]:
        pen.text((x,39),txt,font=font,fill='#ffffff',anchor='lm',stroke_fill='#13171d',stroke_width=2)
    return im.tobytes()+raw[cut:]
fontcn=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',26)
ft=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',31)
def record(stream,tail):
    basename='slow' if tail else 'main'
    dst=here/(basename+'.mp4')
    with (here/(basename+'.csv')).open('w',newline='') as data:
        w=csv.writer(data)
        w.writerow(['frame','tau_s','completed_cycles','chart','ct_in_local_chart','gamma','gap_m','invalid','max_entries','max_energy_residual','min_frequency_ratio','max_frequency_ratio'])
        args=[str(ff),'-loglevel','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-r','60','-i','pipe:0','-an','-filter_threads','1','-vf','drawbox=x=639:y=0:w=2:h=ih:color=black@0.7:t=fill,drawbox=x=1279:y=0:w=2:h=ih:color=black@0.7:t=fill,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','6','-crf','12','-preset','fast','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(dst)]
        length=ceil((flight.end-8.)*480) if tail else flight.count
        with sp.Popen(args,stdin=sp.PIPE,bufsize=2**22) as enc:
            for n in range(length):
                u=(3840+n)/480 if tail else n/fps
                st=flight.get(u)
                raw,m=stream.get_frame(u)
                assert gap(st)>0
                if tail:raw=label(raw,st)
                enc.stdin.write(raw)
                w.writerow([n,u,st.n,st.label(),st.ctcoord,st.gamma,gap(st),*m])
                if n%60==0 or n==length-1:
                    print(basename,n,u,st.n,m,flush=True)
                    data.flush()
            enc.stdin.close()
            if enc.wait()!=0:raise RuntimeError('ffmpeg failed')
if __name__=='__main__':
    stream=Stream();stream.pose(82.,53.)
    for which in ['main','slow']:
        if not sys.argv[1:] or which in sys.argv[1:]:record(stream,which=='slow')

