from chapter import *
import hashlib
probe=ff.with_name('ffprobe.exe')
def verify():
    for tr,x,y,file in rows:
        stream=json.loads(sp.check_output([probe,'-v','error','-of','json','-show_entries','stream=codec_name,pix_fmt,avg_frame_rate,width,height,nb_frames,color_space:packet=flags,pts',file]))
        info,=stream['streams']
        print(file.name,info, flush=True)
        assert (int(info['nb_frames']),info['avg_frame_rate'],info['width'],info['height'])==(y-x,'60/1',1920,1080)
        if tr:
            assert info['codec_name']=='qtrle' and info['pix_fmt']=='argb'
            assert len(stream['packets'])==y-x and all('K' in z['flags'] for z in stream['packets'])
        else:assert info['color_space']=='bt709' and info['pix_fmt']=='yuv420p'
    def checksum(src):
        return sp.check_output([ff,'-loglevel','error','-i',src,'-an','-vcodec','rawvideo','-pix_fmt','argb','-f','hash','-hash','sha256','-'])
    for src,dest in [(media/edit.core,c),(legacypunct,e)]:
        assert checksum(src)==checksum(dest)
        print('alpha and color match',dest.name,flush=True)
def preview():
    import itertools
    before=48;after=48
    start=begin-before;end=begin+1286+after
    paths=[(0,-before,0,lead,383-before),(1,-before,0,hud,383-before)]+[(v,x,y,file,0) for v,x,y,file in rows]+[(0,1286,1286+after,m.next1,58),(1,1286,1286+after,next2,33)]
    probes=[-1,0,18,87,180,390,697,882,901,920,942,1134,1262,1285,1286]
    outputfile=dir9.parents[1]/'视频输出/第九节_凝胶与钢接分镜墙与胡闹传送门_预览.mp4'
    # Match the series' subtitle proofing style, using only text from this sequence.
    head=(edit.w/'dialogue.ass').read_text('utf-8').split('Dialogue:')[0]
    entries=json.loads((dir9/'sub.json').read_text('utf-8'))
    def time(f):
        m=(f*100+30)//60
        return f'0:00:{m//100:02d}.{m%100:02d}'
    for x,y,txt in entries:
        lo=max(start,x);hi=min(end,y)
        if lo<hi:head+=f'Dialogue: 0,{time(lo-start)},{time(hi-start)},Film,,0,0,0,,{txt}\n'
    (dir9/'preview.ass').write_text(head,'utf8')
    cmds=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1280x720','-framerate','60','-i','pipe:0','-filter_threads','3','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,ass=preview.ass,setsar=1','-an','-c:v','libx264','-preset','fast','-crf','15','-g','60','-threads','6','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',dir9/'check.mp4']
    show=[];seams={}
    streams=[(v,x,y,edit.decode(file,offset,y-x,size,v!=0)) for v,x,y,file,offset in paths]
    with sp.Popen(cmds,cwd=dir9,stdin=sp.PIPE) as enc:
        for k in range(-before,1286+after):
            active=sorted((v,reader) for v,x,y,reader in streams if x<=k<y)
            assert active[0][0]==0
            frame=next(active[0][1]).copy()
            for _,reader in active[1:]:
                edit.overlay(frame,next(reader),True)
            if k in probes:show.append(cv2.resize(frame,(400,225),interpolation=cv2.INTER_AREA))
            if k in [-1,0,883,884,1285,1286]:seams[k]=frame
            if k in (0,884,1286):print('cut',k,cv2.absdiff(seams[k-1],frame).mean(),flush=True)
            enc.stdin.write(cv2.resize(frame,(1280,720),interpolation=cv2.INTER_AREA).data)
        enc.stdin.close();assert enc.wait()==0
    for v,x,y,it in streams:assert next(it,None) is None
    cv2.imwrite('check.jpg',np.vstack([np.hstack(show[i:i+3]) for i in range(0,len(show),3)]),[cv2.IMWRITE_JPEG_QUALITY,95])
    for k in [0,1286]:assert cv2.absdiff(seams[k-1],seams[k]).mean()<4
    assert int(sp.check_output([probe,'-v','error','-show_entries','stream=nb_frames','-of','csv=p=0',dir9/'check.mp4']))==end-start
    (dir9/'check.mp4').rename(outputfile)
    print(outputfile)
if __name__=='__main__':
    if 'verify' in sys.argv:verify()
    if 'preview' in sys.argv:preview()
