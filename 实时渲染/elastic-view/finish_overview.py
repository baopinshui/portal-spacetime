"""Package and validate the 10-second single-shot relativistic overview."""
import json, pathlib, subprocess, hashlib, shutil
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT/'视频输出/双门同框'
FF = next(pathlib.Path('C:/Users/bcy00/AppData/Local/Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
source = OUT/'双门同框_相对论_10s.webm'
target = source.with_suffix('.mp4')
label = OUT/'参数.png'
shutil.copyfile(ROOT/'视频输出/中心扫过三组/rel_label.png', label)
subprocess.run([str(FF), '-v','error','-y','-i',str(source),'-i',str(label),
    '-filter_complex','[0:v][1:v]overlay=x=24:y=24:format=auto[out]',
    '-map','[out]','-an','-c:v','libx264','-preset','fast','-crf','16',
    '-pix_fmt','yuv420p','-r','60','-frames:v','600','-movflags','+faststart',str(target)], check=True)
probe = json.loads(subprocess.check_output([str(FF.with_name('ffprobe.exe')), '-v','error','-count_frames',
    '-show_streams','-show_format','-of','json',str(target)]))
video = next(s for s in probe['streams'] if s['codec_type']=='video')
assert (video['width'],video['height']) == (1920,1080)
assert video['r_frame_rate']=='60/1' and int(video['nb_read_frames'])==600
assert abs(float(probe['format']['duration'])-10)<1e-5
subprocess.run([str(FF),'-v','error','-i',str(target),'-f','null','-'],check=True)
render = json.loads(source.with_suffix('.render.json').read_text(encoding='utf8'))
if render.get('statusAudit'):
 assert len(render['statusAudit'])==600
 assert all(row['counts']=={'0':1920*1080} for row in render['statusAudit'])
report = {
 'description':'单一固定外部观察者；左侧静止门、右侧运动门；完整入射与出射过程',
 'asset':'rel_center.psolid.gz', 'c':1, 'R':2, 'a':0.3, 'h':0.12,
 'cubeHalfWidth':0.44, 'axisDistance':3, 'mouthCenterSpeed':0.4,
 'movingAssemblyIsometry':{'rotation':[[-1,0,0],[0,1,0],[0,0,-1]],'translation':[-1,0,0]},
 'staticCenter':[-10,0,0], 'movingCenterAtZero':[-4,0,0], 'axisOrigin':[-1,0,0], 'axisDirection':[0,1,0],
 'cameraSource':'camera.scene.json',
 'cameraOrientation':json.loads((OUT/'camera.scene.json').read_text(encoding='utf8'))['camera'],
 'cameraDirectionNote':'位置保持 [-7,4,6.5]；水平视线沿静止门法向的反向 -Z；保留原来的俯视角。',
 'cameraFileNote':'相机与基础数据配置。双门新布局由离线 overview_layout.py 同时作用于门、附属标记和入射材料世界管；此文件单独载入 HTML 不会应用该变换。',
 'physics':'仅对运动门及其外部材料轨迹做保持手性的欧氏等距变换；门内度规与弹性解不变。光沿新布局的零测地线完整传播，保留延迟、红蓝移和亮度。',
 'materialDisplay':'应力；Y=0 实切面，Y 正半边外表面透明度 0.2',
 'physicalColor':'应力/应变配色不参与相对论频移及亮度变换；普通棋盘纹理仍参与。',
 'version':'disc-portal-proper-time-3.9.7',
 'render':render,'validation':{'frames':600,'fps':60,'seconds':10,'fullDecode':'passed'},
 'mp4':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()
}
(OUT/'制作记录.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS',target,video['nb_read_frames'],'frames',probe['format']['duration'],'seconds')
