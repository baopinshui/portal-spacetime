钢铁门框模拟

在工作区根目录双击 Start-Implicit-Steel.cmd，或在 PowerShell 执行：
  .\Start-Implicit-Steel.cmd
查看计划用 plan 参数，重开进度窗口用 monitor 参数。关闭窗口后工作进程继续运行。
队列在 E:\传送门计算结果\钢铁隐式三方向 顺序运行门外径向、门内径向、法向三组。
每组为 64³、3 m/s、2 s。每组结束即写独立的预览 HTML 和可载入 v3.3 的场景文件夹。
暂停按钮保存当前已验算状态。下次启动从同一队列的 HDF5 检查点继续。

物理模型
沿用新静止度规 g=-c²dt²+γ，R=2 m，a=0.09 m，h=2a/π。
门沿 γ=ds²+b(s)²dθ²+[R+b(s)cosθ]²dφ²；b=a-h cos(s/h)，
|s|≥πh/2 时 b=a+|s|-πh/2。面片使用与此等价的平直内禀坐标。
Q=(X,Y,Z,W) 是四维欧氏空间中的空间嵌入，W 不是时间。

本实现是给定超静态背景中的低速、低弹性能近似：
L=∫[ρ0 γ_ab xdot^a xdot^b/2 - ψ(FᵀγF,Fp,α,D)]dV0。
空间几何保留，材料和节点运动同时依赖 γ；没有把欧氏弹性力直接套在
投影后的形状上。此近似不要求曲率小，但空间离散必须解析曲率变化。
它不包含任意 lapse/shift、运动门、介质对时空的反作用及完整相对论惯性。
3 m/s 的运动速度与约 6001 m/s 的弹性波速均远小于真实光速。

材料：密度 7850 kg/m³，E=210 GPa，ν=0.3，初始屈服 235 MPa，
各向同性硬化 H=1 GPa。F=Fe Fp；每个体积高斯点保存 K=Fp⁻¹。
用弹性 Hencky 应变和 Kirchhoff 应力实施 J2 指数返回映射，保持 det(Fp)=1。
全局每次残差从同一个已提交状态重新试算；不累计 Newton 迭代的塑性。

损伤是等效塑性应变启动的裂带近似：α0=0.12，w=ell(α-α0)，
σ0=σy+Hα0，wf=2Gf/σ0，Gf=50000 J/m²。
σ有效=σ0(1-w/wf)，D=1-σ有效/(σy+Hα)，不可逆且最大为1。
这修正了在硬化材料中直接线性增加 D 所造成的软化面积不匹配。
Gf 在这里标定的是起裂后的等效软化功，不是已独立验证的真实裂面能。
塑性耗散与损伤释放能单独记账；数值能量缺口另列，不补成“热”。
塑性返回和损伤更新的整体时间精度不能由弹性二阶测试代替。

空间与时间离散
四面体内插内禀坐标，四个体积高斯点直接计算拉回度规。
参考形状也由同一图册插值定义，使用其初始局部标架逆矩阵、体积权重
及行和集中质量，初态无应力。有限网格的初始几何近似误差单独验证。
不再用“平直边长/指定曲面路径”切换构造钢铁单元的应变。
原边长方案的切换会有有限网格长度跳变，对钢铁尤为明显。
节点坐标仍存为 Q，满足嵌入约束；在局部切空间中求隐式平衡。

使用 Arnold–Brüls 的端点平衡 generalized-alpha 格式。
辅助算法加速度与物理加速度分开存储。默认 rho_infinity=0.8；
它控制高频数值耗散，不是材料阻尼。没有求解后强行投影速度。
CPU 参考使用固定步长。GPU 使用帧对齐的名义步长，并在每个区间开始前按接触频率和节点加速度确定子步数。
超过残差、几何、法向速度或能量预算即停止，保留最后通过检查的状态。
非线性求根迭代不是显式积分的拒步回退。

CPU 原型使用 Newton–Krylov，Jacobian-vector product 为方向差分；
材料力对位移的一阶导数由解析公式和前向自动微分计算。
预条件器采用冻结的正定弹性刚度和质量矩阵，稀疏 LU 求解。
冻结刚度仅用于预条件；残差包含完整的新材料状态、损伤和几何。
GPU 生产路径使用下述几何多重网格。

CPU 参考验证与复现
运行 build.cmd（Visual Studio 2022 C++），再运行：
  C:\Users\bcy00\.codex\runtimes\portal-rim\Scripts\python.exe validate.py
完整数值见 validation.json；控制台日志为 validation-log.txt。
覆盖材料势梯度、屈服面、塑性体积、客观性、不可逆损伤、软化功、
真实钢铁自由平移、新度规测地线、钢铁有限元振型、曲面材料力梯度、
三个方向的小尺度运动、时间步减半、参考体积网格细化和断点续算。
门外测试仅为 0.02 m 方块、n=2、3 m/s、0.004 s；不是 0.88 m 正式场景。
2e-5 s 步长约为同网格显式 CFL 步长的141倍；200步能量账差约0.0046%。
位置差随步长两次减半约缩小4倍。这个步数比不是已测得的生产加速比。
振子测试特意保留一个“稳定但相位误差很大”的大步长例子，防止误用。

小规模运行入口：
  python run_reference.py --config checks\rim-small.json --dt 0.00002 --steps 20 --output example-run
续算：
  python run_reference.py --resume example-run\checkpoint.npz --steps 20 --output example-run
输入配置中 n 最大12（最多2197节点，硬上限2500节点）；禁止误启动64³。
检查点包含状态、两类加速度、参考度量、权重、质量、配置和代码哈希。
同输出目录放置 STOP 文件可在当前有效步后停止。

物理与工程验收边界
当前结果支持所选低速超静态弹塑性离散的基础一致性，不能据此宣称
“真实钢铁在该时空中如何断裂”已经预测正确。
还没有真实材料的三轴度、Lode 参数、应变率及温度依赖破坏标定；
标量损伤会退化压缩刚度，裂带有网格方向性，也没有已验证的裂纹空间收敛。
接触采用有限半径的节点惩罚模型。完整损伤的积分点停止承载，节点保留质量；
裂缝沿失去承载的单元带形成。面连续碰撞检测和实验标定的裂纹轨迹仍属模型以外。

GPU 求解与复现

入口在 offline-rim/run.py。implicit_steel.py 推进时间，steel_gpu.cu 计算度规、
四点积分的拉回、虚功和节点力，steel_law.h 与 CPU 参考共享乘法 J2 本构。
统一图册在两侧门面中心与门沿都正规。门内配置平移展开坐标的原点，使整个初始钢块都处于笛卡尔区间。
平直仿射单元在四个历史完全一致时合并相同积分，历史一旦不同即逐积分点计算。
GPU 上保留双精度的历史、力和端点残差。局部材料标架中的三分量几何多重网格用单精度预条件。
屈服及损伤区按试算塑性流动方向和剩余刚度更新各层。外层多重割线迭代在 CPU 上处理最多 6 阶的小矩阵。
门外径向与法向名义步长为 1/24000 s，门内径向为 1/72000 s。求解器在已接受的状态上预估即将发生的节点接触，
并按接触频率、加速度和现有子步分辨率选取本区间的步数。失败时输出最后一个通过审核的子步。
每个检查点保存四个积分点各自的塑性与损伤历史、节点位置和速度、两类加速度和步长历史。
旧显式结果与 CPU 参考的检查点使用不同的状态表示。

用项目 Python 运行 offline-steel/verify_gpu.py 可复查新度规、材料力、加载与卸载、
能量失败回滚、碎块再接触、步长减半、HDF5 续算、预览 HTML 及 v3.3 场景导出。
加 --full-grid 可复查 64³ 网格的输出和三个方向的短程性能，加 --report 文件名可保存 JSON。

一手资料及采用范围
Brown, Elasticity Theory in General Relativity (2020)：物质坐标作用量、
radar metric、非相对论极限。https://arxiv.org/html/2004.03641v2
Jadoo, Brown, Evans, Extended body dynamics in general relativity:
Hyperelastic models (2023)：相对论作用量的有限元离散；该文采用显式RK4，
仍受波速步长约束，不能直接解决此次钢铁效率问题。
https://arxiv.org/html/2308.07963v2
Arnold, Bruls, Convergence of the generalized-alpha scheme for constrained
mechanical systems：本实现使用其端点平衡/辅助加速度版本和固定步长参数。
https://orbi.uliege.be/bitstream/2268/27094/1/pa_ArnoldBruls2007_ConvergenceOfTheGeneralizedAlphaSchemeForConstrainedMechanicalSystems.pdf
Ortiz, Stainier (1999), The variational formulation of viscoplastic constitutive
updates：局部增量势与一致材料更新的参考；本模型的损伤更新并非该论文的完整复现。
https://doi.org/10.1016/S0045-7825(98)00219-9
Li et al., Incremental Potential Contact (2020)：未来接触设计参考，当前没有实现IPC。
https://ipc-sim.github.io/file/IPC-paper-fullRes.pdf
PETSc PCGAMG 官方文档：弹性系统的块结构及近零空间信息；生产预条件器参考。
https://petsc.org/main/manualpages/PC/PCGAMG/
