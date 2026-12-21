from pathlib import Path
import statistics,hashlib,json
tmp=Path('tmp/weyl-unified')
out=Path('examples/weyl-v33')
load=lambda k:json.loads((tmp/(k+'.json')).read_text('utf-8'))
series={k:load('report_'+k) for k in ['base','live']}
assert len(series['base'])==3 and len(series['live'])==7
diff=load('live-diff')
freq=json.loads(load('checked-freq')[0][0])
opt=load('live-optics')
for d in series.values():
 for name,m in d.items():
  assert m['init']['size']==[1920,1080] and m['init']['reuse']==False and 'Vulkan' in m['init']['name']
  assert len(m['batches'])==8 and all(not x['disjoint'] and len(x['gpu'])==10 for x in m['batches'])
dig={file:hashlib.sha256(Path(file).read_bytes()).hexdigest() for file in ['portal_realtime_v3_3.html','portal_realtime_v3_3_weyl.html']}
data=dict(sha256=dig,sampling={'N':80,'warm':9,'period':23.7232369696,'stride':.61803398875,'batch':10},measurements=series,checks=dict(photometry=freq,axis=opt,precision=diff))
(out/'measurements.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
rows=[]
for name in ['legacy','swept','equal','fixed','wave','fixed_same','wave_same']:
 for k,version in [('base','v3.3'),('live','Weyl')]:
  if name not in series[k]:continue
  a=series[k][name]
  v=a['report']
  scene=dict(legacy='原版初始',swept='swept-object',equal='等大复合运动',fixed='不等大固定尺寸',wave='不等大正弦伸缩',fixed_same='固定尺寸 · 统一机位',wave_same='正弦伸缩 · 统一机位')[name]
  rows.append(f"| {version} | {scene} | {a['init']['fov']:.1f}° | {v['ms']:.3f} | {v['p50']:.3f} | {v['p95']:.3f} | {v['fps']:.2f} | {v['throughput']:.2f} |")
def delta(name):return 100*(series['live'][name]['report']['fps']/series['base'][name]['report']['fps']-1)
m=max(abs(x['delayErr']) for x in opt)*1e6
mx=max(r['stat'][0][3] for k in diff.values() for r in k['rows'])
ma=max(r['stepDiff'][0] for k in diff.values() for r in k['rows'])
err=max(r['slabDiff'][0] for k in diff.values() for r in k['rows'])
assert all(r['err']==0 and not r['stat'][0][2] for k in diff.values() for r in k['rows'])
report=f"""# v3.3 与 Weyl 版实测

2026-12-15 · RTX 4060 Laptop · Edge 可见窗口 · ANGLE Vulkan 1.4.303 · 1920 × 1080

两版直接加载本地 HTML，使用本机已授权的 `--no-sandbox`。测试前独显空闲，按顺序运行，监测功耗、利用率和核心频率。未修改文件关联。零测地线，光路复用、D³ 亮度和红蓝移关闭。保留门标记。步长参数 0.1，每条光路预算 512 步。Weyl 版开启默认的 64 倍截断，显示限制 2 倍。原版有固定的 64 倍截止。

| 版本 | 场景 | 水平视场 | GPU 均值 ms | 中位 ms | P95 ms | GPU 换算 fps | 提交至完成 fps |
|---|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

原版初始场景与 swept-object 的 GPU 换算帧率变化分别为 {delta('legacy'):+.2f}%、{delta('swept'):+.2f}%。数据只代表上述设备与场景。复合运动在贴边取景下未达到 165 fps。

每组预热 9 帧，随后按 tᵢ = 23.7232369696 × frac(0.61803398875 i) 秒取 80 帧。通过 `EXT_disjoint_timer_query_webgl2` 对每次显式渲染单独计时，以 1000 除以平均 GPU 毫秒数换算 fps。每批 10 帧，通过回读一个像素确认完成，最后一列包含提交和等待。两列均不代表显示器呈现帧率。原始计时和误差见 [measurements.json](measurements.json)。

## 场景和机位

在 [Weyl 版](../../portal_realtime_v3_3_weyl.html) 的「门对尺寸 → 预设场景」中切换三个复合运动预设，按 H 隐藏面板。原版可以直接加载 [equal.json](equal.json)。不等大两组分别是 [fixed.json](fixed.json) 与 [wave.json](wave.json)。

取 c = 1 m/s，参考 R = 2 m，a = 0.09 m，h = 2a/π。A 静止。B 的门心按 x = 2.715 + 0.18(cos 2ωt − 1)、z = 0.14(cos 3ωt − 1) 运动，翻转角 2ωt、滚转角 ωt，ω = 2π / 23.72324 s。两方向周期分别约 11.862 和 7.908 s。将轨迹和姿态转换成原版支持的 481 个固有时控制点，按原版周期闭合条件拟合。601 个门心样本相对理想简谐轨迹的最大位置偏差约 0.118 mm。

等大组两门均为 2 m。不等大组只将静门 A 改为 1 m。取门心瞬时静止系内的圆盘边缘最大转动线速度 R_B |Ω_B|，以 B 半径 2 m 标定峰值为 1.2c。伸缩组保留角运动，令 R_B = 2 + 0.2 sin(2πτ_B / 7.86518 s) m，其中 τ_B 是门心固有时。该组瞬时边缘速度随半径改变。

主对照固定机位，按全周期门框投影包络收紧视场，留约 1.7% 的切线余量。贴边约束针对门框本体，外围标牌可能出画。统一机位的两组将左门中心放回 x = −2.715 m，相机恢复为 (0, 0, 9.45) m。这两组用于隔离视野覆盖率变化。所有旧场景的前后测量都使用相同机位。

## 数值和频移

- 轴上固定 2 ∶ 1 穿越，GPU 输出的反向光子能量为 2。固定和伸缩两种门各选 4 个时刻，GPU 与双精度轨迹得到的出口时刻最大偏差为 {m:.3f} 微秒。
- 复合运动三组各取 6 个相位，将最大时间步从 0.01957 s 缩至约 0.00306 s，并将参考预算增至 4096 步。每像素取 RGB 三通道最大绝对差后全画面平均，最差一帧为 {ma:.4f}/255。单独关闭标记分段包围盒的最大全画面平均差为 {err:.6f}/255。没有 NaN 诊断，单帧最多有 {mx} 个掠射像素求交未决。这是采样比较，不能保证所有视角逐像素一致。
- 显示限制 2、计算限制 8 时，固定天空样本随 D 递增的 RGB 读数如下。正常频移仍由三色带计算，两端按 log₂ D 渐变。零测地线在追踪中一旦触及计算限制即终止。关掉截断可观察后续穿越导致的频率回落。纯类空模式忽略这组截断。

| D | 1/8 | 1/4 | 1/2 | 1 | 2 | 4 | 8 |
|---|---|---|---|---|---|---|---|
| RGB | {' | '.join(', '.join(map(str,b)) for a,b in freq['gradient'] if a in [1/8,1/4,1/2,1,2,4,8])} |

门对的外部半径可分别输入，半厚度和连接半径同步缩放。不等大使用正则有限厚度，要求 0 < h < a。加速、转动或伸缩自动采用 h = 2a/π。旧场景保留原版的薄门和奇异几何入口。离线材料须匹配计算时的门几何。相互穿入的同轴门使用预设中的专用拼接。
"""
(out/'测试报告.md').write_text(report,'utf-8')
print(*rows,sep='\n')
print(delta('legacy'),delta('swept'),ma,err,m,mx)
