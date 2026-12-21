# 非惯性不等大传送门的 Weyl 构造

固定半径比、两端几何相似时，可以沿用[现行有限厚度门](当前传送门度规_对称形式.md)的全部空间几何。两端可以独立加速和转动。若进一步要求**正面区域的 Weyl 联络平直**，则两端必须按比例同步运动。在现行插值下，这个条件也充分。

这里的平直指联络的完整曲率为零。正面指两张圆盘内部，不包括有曲率的门框。以下取 $c=1$，号差 $(-+++)$，讨论几何及平行输运，不假定门框材料的动力学。

## 1. 配对门心的钟与标架

用 $\sigma=-,+$ 标记两端，取一套公共喉部参数

$$
R>0,\qquad a>0,\qquad h=2a/\pi,\qquad -a\le s\le a.
$$

给每端常数 $\lambda_\sigma>0$。用外部统一标尺在各门的瞬时共动系测量尺寸。几何参数、配对的门心固有时和门上位置满足

$$
\boxed{
(R_\sigma,a_\sigma,h_\sigma)=\lambda_\sigma(R,a,h),\qquad
\tau_\sigma=\tau_{\sigma0}+\lambda_\sigma\tau,\qquad
\mathbf y_\sigma=\lambda_\sigma J_\sigma^{-1}\boldsymbol\rho .
}
$$

$J_\sigma$ 沿用原来的切向拼接和法向展开，$\tau$ 是公共参数。这里选择时间和空间按同一比例缩放，使两端的局部光锥相配，保留惯性缩放门的平直极限。配对钟读数不代表外部实验室同时，也不代表一次有限厚度穿越的出入时刻相同。

设 $\mathbf a_\sigma,\boldsymbol\omega_\sigma$ 是各门自身正交标架中的固有加速度和角速度。用粗体 $\mathbf a_\sigma$ 与半厚度 $a_\sigma$ 区分。在同一 $\tau$ 上，先将两端数据换到公共标架和公共时间单位

$$
\boxed{\begin{aligned}
\widetilde{\mathbf a}_\sigma(\tau)&=
 \lambda_\sigma J_\sigma\mathbf a_\sigma(\tau_{\sigma0}+\lambda_\sigma\tau),\\
\widetilde{\boldsymbol\omega}_\sigma(\tau)&=
 \lambda_\sigma\det(J_\sigma)J_\sigma
 \boldsymbol\omega_\sigma(\tau_{\sigma0}+\lambda_\sigma\tau).
\end{aligned}}
$$

角速度是轴向量，必须带行列式。对公共时间求导时，链式法则再给一个 $\lambda_\sigma$，所以两组一阶时间导数的系数均为 $\lambda_\sigma^2$。若用米和秒输入，先以 $c\tau_\sigma$ 作时间坐标，加速度除以 $c^2$，角速度除以 $c$。

## 2. 度规与尺度联络

沿用五次权重和两端对称插值

$$
x=\frac{s+a}{2a},\quad w_+=10x^3-15x^4+6x^5,\quad w_-=1-w_+,
\qquad
\boldsymbol\alpha=\sum_\sigma w_\sigma\widetilde{\mathbf a}_\sigma,\quad
\boldsymbol\Omega=\sum_\sigma w_\sigma\widetilde{\boldsymbol\omega}_\sigma .
$$

空间量 $\gamma,\boldsymbol\rho,\boldsymbol\zeta$ 取自[现行度规第 4 节](当前传送门度规_对称形式.md)。正面用 $\boldsymbol\rho=(u,v,\varepsilon s)$、$\gamma=|d\boldsymbol\rho|^2$、$\boldsymbol\zeta=d\boldsymbol\rho$，$\varepsilon=\pm1$。门框仍用

$$
\begin{aligned}
b&=a-h\cos(s/h),&r&=R+b\cos\theta,\\
\gamma&=ds^2+b^2d\theta^2+r^2d\phi^2,&
\boldsymbol\rho&=r\mathbf e_r+s\sin\theta\,\mathbf e_z,\\
\boldsymbol\zeta&=d\boldsymbol\rho+(bb'-s)\cos\theta\,\mathbf e_z\,d\theta .
\end{aligned}
$$

这里 $d\boldsymbol\rho$ 只取空间微分。保留 $\boldsymbol\zeta$ 的修正项，以延续门框和正面的接缝条件。令

$$
N=1+\boldsymbol\alpha\cdot\boldsymbol\rho,\qquad
B_i=(\boldsymbol\Omega\times\boldsymbol\rho)\cdot\boldsymbol\zeta_i,
\qquad \beta^i=\gamma^{ij}B_j,
$$

$$
g_0=-N^2d\tau^2+\gamma_{ij}(dq^i+\beta^i d\tau)(dq^j+\beta^j d\tau).
$$

将外部的两套尺度接起来

$$
\boxed{
f=\exp\!\left(\sum_\sigma w_\sigma\ln\lambda_\sigma\right),\qquad
g=f^2g_0,\qquad A=d\ln f,\qquad
Dg=2A\otimes g .
}
$$

这里 $D=\widetilde\nabla$ 为无挠 Weyl 联络，$A$ 为尺度一形式。喉内 $Dg_0=0$，故 $D=\nabla^{g_0}$。外部 $g=\eta,\ A=0$。这样可以直接在公共尺度用 $g_0$ 求测地线和输运，外部换回各自的长度和钟。对非零模长的平行向量，沿路径有 $d\ln |V|_g=A$，从负端到正端的模长乘以 $k=\lambda_+/\lambda_-$。若沿外部返回，闭路积分为 $\oint A=\ln k$，尺度倍率为 $\exp(\oint A)=k$。当 $k\ne1$ 时，即使 $dA=0$，也无法用全局单值的规范变换消去这个尺度比。

## 3. 外部匹配与适用范围

用 $Z_\sigma$ 表示门心参考世界线，$E_{\sigma0}$ 为四速度，$E_\sigma$ 为三个空间标架列。外部事件映射是

$$
X_\sigma=Z_\sigma(\tau_\sigma)+E_\sigma(\tau_\sigma)\lambda_\sigma J_\sigma^{-1}\boldsymbol\rho.
$$

将随动标架方程代入微分，得到

$$
dX_\sigma=\lambda_\sigma\left[
 E_{\sigma0}(1+\widetilde{\mathbf a}_\sigma\cdot\boldsymbol\rho)d\tau
 +E_\sigma J_\sigma^{-1}
 (d\boldsymbol\rho+\widetilde{\boldsymbol\omega}_\sigma\times\boldsymbol\rho\,d\tau)
\right].
$$

因此外部闵氏度规的拉回恰好是

$$
X_\sigma^*\eta=\lambda_\sigma^2
\left[-(1+\widetilde{\mathbf a}_\sigma\cdot\boldsymbol\rho)^2d\tau^2
+\left|d\boldsymbol\rho+\widetilde{\boldsymbol\omega}_\sigma\times\boldsymbol\rho\,d\tau\right|^2\right].
$$

在 $s=\sigma a$，有 $bb'=s,\ b''=0$，从而 $\boldsymbol\zeta=d\boldsymbol\rho$、$\gamma=|d\boldsymbol\rho|^2$。权重的一、二阶导数均为零，$f=\lambda_\sigma$、$A=0$，度规与一阶导数和外部相接。两端等大取 $\lambda_-=\lambda_+=1$ 即回到原模型。

每个时刻都要有 $N>0$。一个可直接按各端外部数据检查的条件是

$$
R_\sigma\sqrt{(a_\sigma^1)^2+(a_\sigma^2)^2}
 + a_\sigma|\mathbf a_\sigma|<1 .
$$

前两分量在门面内。正面和门框的 $\boldsymbol\rho$ 都落在半径 $R$ 的圆盘加半径 $a$ 的球形成的凸体内。上式正是各端加速度在该凸体上的支撑函数界，取凸组合后整个喉道仍有 $N>0$。这保证洛伦兹号差。若还要求固定坐标的标记点是物质点，则另需 $N^2>\gamma_{ij}\beta^i\beta^j$。外部坐标管必须嵌入，使用普通挖孔拼接时还须互不相交。

## 4. 正面何时完全平直

在这套有限厚度插值中，两张正面上处处 $R[D]=0$ 的充要条件是

$$
\boxed{\quad
\widetilde{\mathbf a}_-(\tau)=\widetilde{\mathbf a}_+(\tau),\qquad
\widetilde{\boldsymbol\omega}_-(\tau)=\widetilde{\boldsymbol\omega}_+(\tau)
\quad}
$$

对整个配对时间区间成立。

**充分性。** 匹配后 $\boldsymbol\alpha,\boldsymbol\Omega$ 只依赖时间，正面的 $g_0$ 就是一套加速、转动的闵氏坐标。由标架微分方程的唯一性，存在固定洛伦兹变换 $\Lambda$ 和常向量 $P$，使两套展开坐标满足

$$
X_+(\tau,\boldsymbol\rho)=P+k\Lambda X_-(\tau,\boldsymbol\rho).
$$

其中 $\Lambda$ 把初始负端展开标架 $(E_{-0},E_-J_-^{-1})$ 送到正端展开标架。这里比较的是同一公共事件的两种平直延拓。

**必要性。** 正面取 $\mathbf x=(u,v,z)$、$z=\varepsilon s$。空间度规为欧氏度规，移位向量为 $\boldsymbol\Omega(\tau,z)\times\mathbf x$。记 $\mathbf V=(\partial_z\boldsymbol\Omega)\times\mathbf x$，空间切片的外曲率除整体符号外为

$$
K_{ij}=\frac{\delta_{iz}V_j+\delta_{jz}V_i}{2N}.
$$

若四维平直，Gauss 方程对任一 $p=u,v$ 给出

$$
0=K_{zz}K_{pp}-K_{zp}^2=-\frac{V_p^2}{4N^2}.
$$

这要对整张圆盘成立，故 $z\ne0$ 处 $\partial_z\boldsymbol\Omega=0$，由连续性也覆盖 $z=0$。于是 $K_{ij}$ 恒为零。此时沿切片单位法向 $n$ 的曲率分量为 $R_{ninj}=\pm\partial_i\partial_jN/N$，故 $N$ 必须是空间仿射函数。两端权重导数为零，两端的 $\nabla_{\mathbf x}N$ 分别等于 $\widetilde{\mathbf a}_-$ 和 $\widetilde{\mathbf a}_+$，两者必须相同。

例如大门静止，仅小门沿展开法向以固有加速度 $a_{\rm n}$ 加速，取 $\lambda_-=1,\lambda_+=k$。在 $\varepsilon=+1$ 正面有 $N=1+k a_{\rm n}s w_+(s)$。按 $R(g_0)=-2N''/N$ 的曲率号差，

$$
R(g_0)\big|_{s=0}=-\frac{15k a_{\rm n}}{4a}.
$$

因此单独加速小门可以接成门对，但一般无法将正面的引力场整体变换掉。

**为什么改动原来的等固有时配对。** 如果保留 $d\tau_-=d\tau_+=d\tau$，即使两门静止，端点匹配也要求 $N_\sigma=1/\lambda_\sigma$。在两端拼接导数为零的前提下，这两个不同的端值无法由同一个空间仿射函数连接。仍可插值做出有曲率的喉道，但会失去平直的惯性缩放门极限。

## 5. 一个两门都在加速的自穿例子

沿用大门 $R=2\,\mathrm m,\ a=0.04\,\mathrm m$，小门所有尺寸减半。令 $T=ct$，外部两门同轴，无转动，公共展开法向取正 $z$。取 $\ell=1\,\mathrm m$，大门中心沿

$$
z_-(T)=0.01\ell\,[1-\cos(T/\ell)]
$$

运动。令 $F(X)=\tfrac12\Lambda_z(0.1)X$，其中 $\Lambda_z$ 取 $T'=\gamma(T+0.1z),\ z'=\gamma(z+0.1T)$。小门中心轨迹为大门轨迹的 $F$ 像，展开标架为大门展开标架的 $\Lambda_z$ 像。两端在原点将固有时置零。这样 $\tau_+=\tau_-/2$，配对的固有加速度满足 $\widetilde{\mathbf a}_+=\widetilde{\mathbf a}_-$，所以正面 Weyl 平直。

在 $T=0$ 两门共面。两端速度分别为 $0$ 与 $0.1c$，固有加速度分别为 $0.01c^2/\ell$ 和 $0.02c^2/\ell$。整个过程中 $|v_-|/c\le0.01$，而 $v_+/c\ge(0.1-0.01)/(1-0.001)>0.09$，故小门只穿过一次。若取演示光速 $c=1\,\mathrm{m/s}$，共面瞬间的相对速度就是 $0.1\,\mathrm{m/s}$。

**切面没有相撞。** 门心参考轨迹的交会不能直接按两个相交的实心挖孔处理。这里正面平直，能把拼接面移到平直区。记 $\varrho=\sqrt{X^2+Y^2}$，大门切面由两段组成。

1. 在 $\varrho=2\,\mathrm m$，从门框内侧的正 $z$ 边界沿圆柱延伸到 $z=\sqrt{T^2+4\,\mathrm m^2}$。
2. 在 $\varrho\le2\,\mathrm m$，用这张双曲面上盖封口。

小门切面取上述切面的 $F$ 像。大门运动有界，随动薄层满足 $|z|<0.061\,\mathrm m$，且 $a|\mathbf a_-|<0.000401$。记 $\xi$ 为沿正法向的共动距离，$\gamma_-$ 为大门的洛伦兹因子，$\alpha_-$ 为有符号的固有加速度。薄层中 $\partial T/\partial\tau_-|_\xi=\gamma_-(1+\alpha_-\xi)>0$，固定 $T$ 时 $\partial z/\partial\xi|_T=1/\gamma_->0$，故随动坐标没有折叠。

小门切面及门框均有 $\varrho\le1.02\,\mathrm m$，碰不到大门圆柱和门框。又因 $F$ 把 $z^2-T^2$ 乘以 $1/4$，整个小门切面及门框均满足 $z^2-T^2\le1\,\mathrm m^2$，碰不到大门上盖。两张辅助切面可按同一个 $F$ 成对拼接，转角两侧仍用同一个平直延拓。

这个例子证明存在穿越时仍有加速度的自穿解。一般独立运动的正面有曲率，不能直接沿用上述移动切面的证明。
