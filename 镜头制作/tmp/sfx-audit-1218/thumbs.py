from eyes import *
import ctypes
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
# Use sequence frames, not raw media times. Mark upper tracks separately in the report.
picks="""00:45:56 00:45:57 00:46:13 00:46:23
00:49:14 650=00:49:35 651=00:50:01 652=00:50:17
00:52:56 00:52:30 00:52:55 653=00:53:14
10:44:57 10:44:57 10:45:08 10:46:03 10:50:18
12:21:37 12:21:37 12:22:09 12:22:31
12:23:19 12:23:13 12:23:19 12:23:33 12:24:27
20:06:44 20:06:45 20:07:04 20:07:21
28:46:14 28:46:10 28:46:16 28:46:30 28:47:53
29:53:31 29:53:27 29:53:40 29:54:03 29:54:38
31:43:09 31:42:55 31:44:10 31:45:25
32:31:23 32:31:23 32:31:38 32:31:48 32:31:53
32:38:59 32:38:59 32:39:13 32:39:48 32:40:22
32:41:14 32:41:01 32:41:17 32:41:44 32:42:19
32:45:01 687=32:44:56 687=32:44:59 687=32:45:01
33:05:27 572=33:07:51 572=33:08:15 572=33:10:15
36:01:28 36:03:07 36:03:09 36:03:15 36:03:27
38:41:15 38:41:15 38:42:55 38:43:37 38:44:17
39:28:52 39:29:03 39:29:13 39:29:28
40:01:39 40:01:38 40:01:40 40:02:31
40:16:47 40:16:45 40:16:48 40:16:53 40:17:03
40:17:18 629=40:17:13 629=40:17:16 629=40:17:18
40:18:25 629=40:18:24 629=40:18:31 629=40:18:38
42:22:29 42:26:41 42:32:24 42:33:47 42:36:35
43:56:46 43:55:57 43:56:59 43:58:02 43:59:04
44:24:46 44:24:25 44:25:01 44:26:47 44:29:35
45:03:55 45:09:29 45:09:35 45:11:53 45:12:28
45:30:20 45:34:08 45:41:45 45:49:22 45:53:11"""
samples={}
for line in picks.splitlines():
    key,*arr=line.split()
    samples[key]=[]
    for target in arr:
        ts=target.split('=')[-1]
        f=frame(ts)
        i=int(target.split('=')[0]) if '=' in target else next(i for i,(_,a,b,*_) in enumerate(rows[:428]) if a<=f<b)
        v,a,b=rows[i][:3]
        assert a<=f<b, (target,i,a,b)
        pic=next(grab(i,[f-a],(256,144)))
        name=key.replace(':','')+'_'+ts.replace(':','')+'.jpg'
        cv.imwrite(name,pic,[cv.IMWRITE_JPEG_QUALITY,86])
        samples[key].append([v,ts,name])
(w/'samples.json').write_text(json.dumps(samples),'utf8')
pics=[[cv.resize(cv.imread(name),(144,81)) for _,_,name in group]for group in samples.values()]
for p in pics:
    if len(p)<4:p.append(p[0]*0)
while len(pics)%3:pics.append([pics[0][0]*0]*4)
cv.imwrite("summary.jpg",np.vstack([np.hstack(sum(pics[i:i+3],[])) for i in range(0,len(pics),3)]))
