"""Collect reproducible evidence for the 3.9.6 shader changes."""
import pathlib,json,hashlib
root=pathlib.Path(__file__).resolve().parent.parent;here=root/'elastic-view'
read=lambda name:json.loads((here/name).read_text(encoding='utf8'))
performance=[]
for case in ['rel','soft']:
 for frame,row in read('hit-final-'+case+'.json').items():
  old,new=row['before'],row['current']
  performance.append({'scene':case,'frame':int(frame),'oldMS':old['medianMS'],'newMS':new['medianMS'],'timeReductionPercent':100*(1-new['medianMS']/old['medianMS']),'oldStatuses':old['statuses'],'newStatuses':new['statuses']})
report={
 'version':'disc-portal-proper-time-3.9.6',
 'application':'D:/传送门/portal_realtime_v3_3.html',
 'shaderSHA256':hashlib.sha256((here/'shaders/solid.frag').read_bytes()).hexdigest(),
 'implemented':[
  '静止/惯性门在非惯性场景中的边界求交：平面、特殊方向二次式、归一化圆环四次式；不再沿静态边界距离场步进。',
  '近重根用几何二次种子和固定次数修正；凸支撑线排除近切但不相交的光线，避免宽容差误判。',
  '匀速自身法向滚转不改变圆盘集合；边界直接走静态代数分支，命中标架仍继续滚转。静止时间截面的类空射线也直接求交。',
  '一般加速/转动使用凸支撑平面和解析二阶变化上界跨过空白区；控制及导数上界在 CPU 每条轨迹只计算一次。',
  '内部出入口和正面/圆环接缝：在已计算 RK 步的三次密集输出上定位，直接计算切向量，消除为了命中边界而反复重积分。',
  '密集输出直接使用 RK 平均导数，避免相近坐标相减再除小步长造成切向量精度损失。',
  '固定边界圆柱判定用平方半径；缓存已命中的门事件、标架和切向量，交接时复用。',
  '锁定圆轨道数据：解析空间坐标和小钟差求解、圆柱世界管剔除；SI 光线曲率位移低于阈值时用仿射交点。',
  '弹性体查询用最近门交点截断，避免查询必然先被门挡住的世界管；四维包围盒改用向量 slab 运算。',
  '随门标记只对凸包/球采用支撑面跳步，不把非凸字形的局部切平面当作全局分离平面。',
  '保留原有惯性着色器逐字节相同；未增加树结构。双浮点四次式及较慢包围盒方案经 GPU 对比未采用。'
 ],
 'remainingNumerics':[
  '任意含时门的世界管与直线相交一般仍是非线性/超越方程；保留有界的标量定位及复杂运动回退，不宣称所有运动都有闭式交点。',
  '内部边界定位仍使用固定上限标量二分，只评估低次插值和几何不等式，不重新求度规或积分。',
  '真正退化到 float 精度内的切触仍保留未决诊断，测试不把这些点算作可可靠分类样本。'
 ],
 'verification':{
  'algebraic':read('hit-algebraic-verification.json'),
  'constantMotionDenseBoundary':read('hit-dense-boundary-verification.json'),
  'varyingMotionDenseBoundary':read('hit-dense-boundary-general-verification.json'),
  'compiledVariants':read('hit-variant-compilation.json'),
  'cpuTests':['tests/units-elastic.cjs','tests/units-physics.cjs','tests/proper-core.cjs','tests/proper-thin-critical.cjs','tests/proper-hit-bounds.cjs'],
  'controlHullChecks':32800,'varyingTrajectorySupportChecks':8000
 },
 'performance':performance,
 'measurementLimits':'RTX 4060 Laptop，native OpenGL，1920×1080 全分辨率完整光线，128×64 分块提交、glFinish、同一上下文交替前后版本，预热后各三次中位数。不是浏览器/ANGLE FPS，不是全场景性能保证。',
 'video':'此前输出的 MP4 没有在此次着色器修复中重新编码。'
}
(root/'proper-portal/hit-optimization-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(performance,ensure_ascii=False,indent=2))
