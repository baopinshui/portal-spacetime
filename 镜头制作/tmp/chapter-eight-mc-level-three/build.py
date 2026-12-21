from record import *
import json
root=d.parents[1]
media=root/'剪辑/视频'
plate='第八节_口袋维度_延续答案桌面.mp4'
name='第八节_MC缩放门_Level3_推荐栏模糊.mov'
rows=[[0,123756,124272,plate,0,516,1013],[1,123756,124272,name,0,516,516]]
def render():
    # The reference still first appears at frame 597, with subsequent captured frames paired at 60p.
    graph="""[0:v]trim=start_frame=597:end_frame=1113,setpts=PTS-STARTPTS,format=gbrp,split[base][corner];
    [corner]crop=490:736:1228:160,gblur=sigma=17:steps=3[blur];
    nullsrc=s=490x736:r=60,format=gray,trim=end_frame=1,geq=lum='255*clip(X/21,0,1)*clip(Y/24,0,1)'[mask];
    [blur][mask]alphamerge[soft];[base][soft]overlay=x=1228:y=160:format=gbrp:shortest=1,
    scale=1660:866:flags=lanczos,setsar=1,format=rgba,
    pad=1666:872:3:3:color=white,pad=1920:1080:127:87:color=black@0,format=argb[out]"""
    tmp=d/'window.mov'
    assert not (media/name).exists()
    sp.run([ff,'-hide_banner','-loglevel','warning','-nostdin','-y','-threads','5','-i',d/'level3.mp4','-filter_complex_threads','6','-filter_complex',graph,'-map','[out]','-an','-frames:v','516','-c:v','qtrle','-pix_fmt','argb','-g','120','-threads','3','-movflags','+faststart',tmp],check=True)
    st,=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-loglevel','error','-show_streams','-of','json',tmp]))['streams']
    info=[st[x] for x in ['width','height','pix_fmt','r_frame_rate','nb_frames','duration']]
    print('mov',info)
    assert info==[1920,1080,'argb','60/1','516','8.600000']
    sp.run([ff,'-v','error','-nostdin','-y','-i',media/plate,'-i',tmp,'-filter_complex','[0:v][1:v]overlay=format=rgb:shortest=1','-frames:v','1','-update','1',d/'window.png'],check=True)
    (d/'rows.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
if __name__=='__main__':render()