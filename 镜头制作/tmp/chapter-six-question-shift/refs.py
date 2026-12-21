from pathlib import Path
import sys,os,subprocess as sp,numpy as np,cv2 as cv
p=Path(__file__).resolve().parent;root=p.parents[1];folder=root/'剪辑/视频'
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
probe=ff.with_name('ffprobe.exe')
bg=folder/'第六节_双门复合运动接竖轴翻转.mp4'
after=folder/'第六节_环绕延长与原机位起冲.mp4'
left=folder/'第六节_和乐回顾地面仰看B门.mp4';right=folder/'第六节_和乐回顾三只圆盘钟.mp4'
marks=folder/'逐帧无损/第六节_两种和乐的勾叉与问号.mov'
def sheet():
 total=[]
 for path,idx in [(bg,[2695,2738,2900,2972,2973,3073,3180,3250]),(after,[0,148,190,253,340,390,420,426,427,460,530,600]),(left,[2600,2737]),(right,[2000,2129])]:
    cap=cv.VideoCapture(str(path));print(path,cap.get(7),cap.get(3),cap.get(4))
    for i in idx:
        cap.set(1,i);ok,img=cap.read()
        img=cv.resize(img,(336,189),interpolation=cv.INTER_AREA)
        cv.putText(img,str(i),(10,22),0,.64,(255,255,255),2)
        total.append(img)
    cap.release()
 cv.imwrite('refs.jpg',np.vstack([np.hstack(total[i:i+4]) for i in range(0,len(total),4)]))
if __name__=='__main__':sheet()
