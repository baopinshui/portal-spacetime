# coding: utf-8
from pathlib import Path
import subprocess,sys,cv2
import imageio_ffmpeg as ff
w=Path(__file__).resolve().parent
root=w.parents[1];folder=root/'剪辑/视频'
bg='第六节_双门复合运动接竖轴翻转.mp4'
left='第六节_和乐回顾地面仰看B门.mp4'
right='第六节_和乐回顾三只圆盘钟.mp4'
marks='第六节_两种和乐的勾叉与问号.mov'
mathclip='第六节_门面与过门回路的快度和乐.mov'
desk='第六节_动态嵌入与全局时间.mov'
def write(args,name,frames,fmt='rgb',size=(1920,1080)):
    out=w/name
    enc=['-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-g','120','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart'] if fmt=='rgb' else ['-c:v','qtrle','-pix_fmt','argb']
    subprocess.run([ff.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-threads','5',*map(str,args),'-frames:v',str(frames),'-an','-threads','8',*enc,str(out)],check=True)
    c=cv2.VideoCapture(str(out));assert [c.get(i) for i in (7,3,4,5)]==[frames,*size,60],(name,[c.get(i) for i in (7,3,4,5)])
    c.release();assert not (folder/name).exists();out.replace(folder/name)

def ground():
    # Re-encode at constant raster size, sampling the native film at 60 Hz throughout.
    # Blurred-only middle was rendered at half size. The transition and clear film use full resolution.
    args=[];filters=[]
    for i,(a,b,key) in enumerate([(0,42,'full'),(42,2696,'blur'),(2696,3290,'full')]):
        args+=['-framerate',60,'-start_number',a,'-i',w/key/'f%04d.jpg']
        filters.append(f'[{i}:v]trim=end_frame={b-a},setpts=PTS-STARTPTS,scale=1920:1080:in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p[v{i}]')
    write(args+['-filter_complex_threads',8,'-filter_complex',';'.join(filters+['[v0][v1][v2]concat=n=3:v=1:a=0,settb=1/60,setpts=N']),'-r','60'],bg,3290)
def card(src,offset,active,name,length):
    filt=f'trim=end_frame={active},scale=1298:730:flags=lanczos,pad=1304:736:3:3:white,setsar=1,tpad=stop_mode=clone:stop_duration=50'
    write(['-ss',str(offset/60),'-i',folder/(src+'.mp4'),'-vf',filt],name,length,size=(1304,736))
if __name__=='__main__':
    if sys.argv[1]=='ground':ground()
    else:
        card('第四节_双门四钟_整点进位',1692,432,left,2738)
        card('第六节_门面三只圆盘钟翻转一周',72,310,right,2738-608)

