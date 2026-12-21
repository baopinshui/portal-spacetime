from pathlib import Path
import os,sys,subprocess as sp
d=Path(__file__).resolve().parent
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
if __name__=='__main__':
    test=len(sys.argv)<2
    out=d/('test.png' if test else sys.argv[1]+'.mp4')
    src='gfxcapture=hwnd=328296:capture_cursor=0:max_framerate=120,hwdownload,format=bgra,crop=1718:896:113:154'
    args=['-frames:v','1','-update','1'] if test else ['-t',sys.argv[2],'-an','-c:v','libx264rgb','-preset','ultrafast','-qp','8','-g','60']
    if not test:src+=',setpts=PTS-STARTPTS,fps=60,format=bgr0'
    sp.run([ff,'-hide_banner','-nostats','-y','-init_hw_device','d3d11va=win','-filter_complex',src,*args,out],check=True,timeout=7 if test else int(sys.argv[2])+10)