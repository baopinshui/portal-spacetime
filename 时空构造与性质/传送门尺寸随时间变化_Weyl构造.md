# 从等大门连续变成不等大门

沿用[非惯性不等大门的构造](非惯性不等大传送门_Weyl构造.md)。两端门框各自保持几何相似，外部为同一闵氏时空，外部尺度联络为零。让穿门尺度倍率从 $1$ 连续变到 $1/2$ 是可行的。过渡时，门缘有径向速度，喉内有非零的 Weyl 尺度曲率。两端尺寸稳定后，自动回到固定比例模型。

## 1. 从门缘世界线得到膨胀项

取 $c=1$。公共空间几何仍用固定的 $R,a,h=2a/\pi$。把尺寸的变化放在两端的正函数 $\lambda_\sigma(\tau)$ 中，令

$$
(R_\sigma,a_\sigma,h_\sigma)=\lambda_\sigma(R,a,h),\qquad
k=\frac{\lambda_+}{\lambda_-},\qquad
\tau_\sigma(\tau)=\tau_{\sigma0}+\int_0^\tau\lambda_\sigma(u)\,du .
$$

这里继续采用时空同比缩放的配对规则 $d\tau_\sigma=\lambda_\sigma d\tau$。若直接用 $\lambda_\sigma(\tau)\tau$，求导会多出 $\tau\dot\lambda_\sigma$。

设 $Z_\sigma,E_{\sigma0},E_\sigma$ 为门心世界线、四速度和空间标架，$J_\sigma$ 为原有的展开映射。端点的外部位置为

$$
X_\sigma=Z_\sigma(\tau_\sigma)
+\lambda_\sigma E_\sigma(\tau_\sigma)J_\sigma^{-1}\boldsymbol\rho .
$$

定义

$$
\begin{aligned}
H_\sigma&=\frac{d\ln\lambda_\sigma}{d\tau}
         =\frac{d\lambda_\sigma}{d\tau_\sigma},\\
\widetilde{\mathbf a}_\sigma&=\lambda_\sigma J_\sigma\mathbf a_\sigma(\tau_\sigma),\\
\widetilde{\boldsymbol\omega}_\sigma&=\lambda_\sigma\det(J_\sigma)J_\sigma
\boldsymbol\omega_\sigma(\tau_\sigma).
\end{aligned}
$$

直接微分可得

$$
\frac{dX_\sigma}{\lambda_\sigma}
=E_{\sigma0}(1+\widetilde{\mathbf a}_\sigma\cdot\boldsymbol\rho)\,d\tau
+E_\sigma J_\sigma^{-1}
\left[d\boldsymbol\rho+
\left(\widetilde{\boldsymbol\omega}_\sigma\times\boldsymbol\rho
+H_\sigma\boldsymbol\rho\right)d\tau\right].
$$

所以径向运动自然给出 $H_\sigma\boldsymbol\rho$。它和转动的 $\widetilde{\boldsymbol\omega}_\sigma\times\boldsymbol\rho$ 一同进入移位向量。

## 2. 喉内度规

记 $w=w_+=10x^3-15x^4+6x^5$，$x=(s+a)/(2a)$，$w_-=1-w$。沿用[现行度规](当前传送门度规_对称形式.md)的 $\gamma,\boldsymbol\rho,\boldsymbol\zeta$，包括门框的 $bb'-s$ 修正。令

$$
\begin{aligned}
\ln f&=\sum_\sigma w_\sigma\ln\lambda_\sigma,&
H&=\partial_\tau\ln f=\sum_\sigma w_\sigma H_\sigma,\\
\boldsymbol\alpha&=\sum_\sigma w_\sigma\widetilde{\mathbf a}_\sigma,&
\boldsymbol\Omega&=\sum_\sigma w_\sigma\widetilde{\boldsymbol\omega}_\sigma,\\
N&=1+\boldsymbol\alpha\cdot\boldsymbol\rho,&
\mathbf W&=\boldsymbol\Omega\times\boldsymbol\rho+H\boldsymbol\rho,\\
\beta^i&=\gamma^{ij}\mathbf W\cdot\boldsymbol\zeta_j .
\end{aligned}
$$

$$
\boxed{g=f^2g_0,\qquad
g_0=-N^2d\tau^2+\gamma_{ij}(dq^i+\beta^i d\tau)(dq^j+\beta^j d\tau).}
$$

端点有 $f=\lambda_\sigma,\ \boldsymbol\zeta=d\boldsymbol\rho,\ \gamma=|d\boldsymbol\rho|^2$，恰好得到上一节 $dX_\sigma$ 的闵氏内积。权重在端点的一、二阶导数为零，保留原有的一阶接缝匹配。要有 $N>0$、外部世界管嵌入且不相交。若要求固定坐标的门框标记点均为类时，还要有 $N>|\boldsymbol\beta|_\gamma$。

一个直接检验是两门静止、无转动，且同倍率伸缩 $\lambda_-=\lambda_+=\lambda(\tau)$。正面上

$$
g=-\left[d\!\left(\int^\tau\lambda(u)\,du\right)\right]^2
+|d(\lambda\boldsymbol\rho)|^2 .
$$

这正是平直时空的伸缩坐标，缺少 $H\boldsymbol\rho$ 就无法得到这个结果。

## 3. 比例改变时，尺度曲率不可避免

取无挠 Weyl 联络 $Dg=2A\otimes g$。若直接沿用恒定尺寸时的 $A=d\ln f$，在伸缩的端点会留下 $H_\sigma d\tau$，无法直接接上外部的 $A=0$。这里选择在固定喉部坐标上没有额外尺度输运，即 $A_\tau=0$，并沿用每个公共时间切片的原尺度分布。这样得到

$$
\boxed{A=\ln k(\tau)\,dw,\qquad
\mathcal F=dA=\frac{d\ln k}{d\tau}\,d\tau\wedge dw.}
$$

由于 $w'=w''=0$ 在两个端点均成立，$A$ 及其一阶导数都接上外部的零值。换到 $g_0$ 规范，尺度一形式变为 $C=A-d\ln f=-H\,d\tau$。此时 $Dg_0=2C\otimes g_0$，完整联络为

$$
D_XY=\nabla^{g_0}_XY-C(X)Y-C(Y)X+g_0(X,Y)C^{\sharp_{g_0}} .
$$

零测地线的无参数轨迹仍可用 $g_0$ 求出，因为沿零切向量 $K$ 有 $D_KK=\nabla^{g_0}_K K-2C(K)K$。仿射参数、时钟和向量输运需要另外处理。

**必要性与插值无关。** 取早晚两条从负端通向正端的路径，沿两个端点世界管连接起来，形成正面上一条带状曲面 $\Sigma$ 的边界。沿端点的尺度积分为零。按 $d\tau\wedge ds$ 定向，Stokes 公式给出

$$
\boxed{\int_\Sigma\mathcal F=\ln k_{\rm final}-\ln k_{\rm initial}.}
$$

从 $1$ 过渡到 $1/2$，通量等于 $-\ln 2$。只要早晚都实现相应的穿门倍率、外部保持零尺度联络且这条带没有拓扑断裂，就无法使过渡期整张正面的 Weyl 联络平直。若只要求开口半径发生变化，放弃穿门尺度倍率跟随半径比的要求，则不受这个结论约束。

**实际穿越。** 对沿路径 $\Gamma$ 平行输运的非零模长向量，有

$$
\frac{|V_{\rm out}|_g}{|V_{\rm in}|_g}
=\exp\!\left(\int_\Gamma\ln k(\tau)\,dw\right).
$$

在公共时间切片上从负端走到正端，倍率为 $k(\tau)$。有实际通行时长时，倍率取决于路径上经历的收缩过程。对 $w$ 单调增加的穿越，它是经过的各个 $k$ 按 $dw$ 加权的几何平均。

## 4. 让一扇半径 2 米的门在 10 秒内缩到 1 米

两端静止、无转动，门心相距 $10\,\mathrm m$，初始均为 $R=2\,\mathrm m,\ a=0.04\,\mathrm m$。负端始终不动，$\lambda_-=1$。用正端门心固有时 $t_B$ 指定动作，取 $T=10\,\mathrm s$，$u=t_B/T$。在 $0\le u\le1$ 取

$$
P(u)=35u^4-84u^5+70u^6-20u^7,\qquad
\lambda_+(t_B)=1-\tfrac12 P(u).
$$

之前和之后分别保持 $1$ 和 $1/2$。$P$ 的前三阶导数在端点均为零，含伸缩速度的度规也能在时间上二阶连续接入稳定段。正端最终半径为 $1\,\mathrm m$，半厚度为 $0.02\,\mathrm m$。

两端静止，正端收缩所用的 10 秒也是外部实验室的 10 秒。按喉部配对规则，与之对应的负端钟间隔为

$$
\Delta t_A=\int_0^{10\,\mathrm s}\frac{dt_B}{\lambda_+(t_B)}
\simeq14.34517\,\mathrm s .
$$

这个数是配对的钟间隔，两个静止的外部钟在实验室里仍然同速。由于 $P'=140u^3(1-u)^3$，最大值为 $35/16$，门框最外缘速度为

$$
v_{\max}=(R+a)\max\left|\frac{d\lambda_+}{dt_B}\right|
=2.04\,\mathrm m\;\frac{35}{32T}
=0.223125\,\mathrm{m/s}.
$$

即使取演示光速 $1\,\mathrm{m/s}$，门框轨迹仍为类时。这里给定了尺寸历史，尚未指定负责收缩的物质和场方程。
