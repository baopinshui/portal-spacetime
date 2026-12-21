"""Verify decoded videos, synchronized sampling, ray exits, and laboratory-time coverage."""
import csv,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
import numpy as np
from spacelike_film import Image,FF,VIEWS

def verify(root,out,groups=('single','pair')):
    rows=[]
    for group,title,field in [('single','单门','t_m'),('pair','双门','T_m')]:
        if group not in groups:continue
        clock=None
        for view,name in enumerate(VIEWS):
            src=root/(group+'_'+name+'.mp4')
            size=src.stat().st_size
            meta=json.loads(src.with_suffix('.json').read_text())
            h,t=meta['head'],meta['tail']
            info=meta['frames']
            idx=np.r_[np.zeros(h,dtype=int),np.arange(len(info)),np.full(t,len(info)-1,dtype=int)]
            assert len(idx)==240 and meta['fps']==60 and all(a['frame']==j and a['view']==view for j,a in enumerate(info))
            tm=np.array([a[field] for a in info])
            assert np.all(np.diff(tm)>0)
            if clock is None:
                clock=tm
                with (out/f'{title}逐帧时间.csv').open('w',newline='',encoding='utf-8-sig') as f:
                    wr=csv.writer(f)
                    wr.writerow(['视频帧（从0起）','视频时间（秒）','切片序号','单门 t（米）' if group=='single' else '双门 T（米）',
                                 '左端步号' if group=='single' else '相对外部首次接触的时间（米）','右端步号' if group=='single' else ''])
                    for j,k in enumerate(idx):
                        a=info[k]
                        wr.writerow([j,j/60,k,tm[k],*(a['interval'] if group=='single' else [a['lab_delta_m'],''])])
            else:assert np.array_equal(tm,clock)
            cnt=np.array([a['status'] for a in info])
            assert np.all(cnt.sum(axis=1)==1920*1080)
            norm=np.array([a['norm'] for a in info])
            assert np.isfinite(norm).all()
            probe=json.loads(subprocess.check_output([str(Path(FF).with_name('ffprobe.exe')),'-v','error','-select_streams','v:0','-show_streams','-of','json',str(src)]))['streams'][0]
            assert [probe[x] for x in ('codec_name','width','height','pix_fmt','r_frame_rate','nb_frames')]==['h264',1920,1080,'yuv420p','60/1','240']
            frames=[0,61,120,175,239]
            sel='select='+'+'.join(f'eq(n\\,{i})' for i in frames)
            pix=subprocess.check_output([str(FF),'-v','error','-xerror','-threads','4','-i',str(src),'-vf',sel,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'])
            data=np.frombuffer(pix,dtype='u1').reshape(len(frames),1080,1920,3)
            mae=[]
            for j,v in zip(frames,data):
                p=src.with_suffix('')/f'{idx[j]:04d}.png'
                ref=np.asarray(Image.open(p),dtype=np.int16)
                mae.append(round(float(np.mean(np.abs(v-ref))),3))
                assert v.std()>8 and mae[-1]<12
            dest=out/(title+'_'+('正视','斜俯视45度','侧视')[view]+'.mp4')
            if not dest.exists():shutil.copyfile(src,dest)
            def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
            assert digest(src)==digest(dest)
            rec=dict(video=dest.name,bytes=size,sha256=digest(dest),source=src.name,clock=field,first=tm[0],last=tm[-1],distinct=len(tm),hold=[h,t],
                 exit_counts=cnt.sum(axis=0).tolist(),max_missing_per_frame=int(np.max(cnt[:,1:].sum(axis=1))),
                 norm_max_by_percentile=norm.max(axis=0).tolist(),mean_absolute_rgb_error=mae)
            if group=='pair':
                q=np.array([a['path'] for a in info])
                rec['max_per_frame_p99_transfer_difference']=float(q[:,1,2].max())
            rows.append(rec)
            print(dest.name,rec['max_missing_per_frame'],mae,rec['norm_max_by_percentile'],flush=True)
    if len(rows)==6:
        (out/'检查记录.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf8')
    return rows

def preview(root,out,rows):
    # Contact sheet from decoded movie frames, without changing the video files.
    args=[]
    labels=[]
    for i,r in enumerate(rows):
        args+=['-ss','1.5' if i<3 else '0.5','-threads','2','-i',str(out/r['video'])]
        labels.append(f'[{i}:v]scale=576:324[q{i}]')
    stack=''.join(f'[q{i}]' for i in range(6))+'xstack=inputs=6:layout=0_0|580_0|1160_0|0_328|580_328|1160_328:fill=0x17232d'
    subprocess.run([str(FF),'-loglevel','error','-y',*args,'-filter_complex',';'.join(labels+[stack]),'-frames:v','1','-update','1',str(out/'机位预览.png')],check=True)

if __name__=='__main__':
    root=Path(os.environ['W'])
    out=root.parent/'等时类空渲染'
    out.mkdir(exist_ok=True)
    data=verify(root,out)
    preview(root,out,data)
