# 传送门时空 · Portal Spacetime

这些是动态传送门时空的显式完整解析构造相关的工作，基于广义相对论和weyl几何。

代码部分，实时渲染的html我自己盯了实现，性能和精度还是可以的。数值相对论我不熟悉，基本上全是vibe的，我不保证会不会有申必bug，算个乐吧。

无论如何，这个时空构造确实一举终结了跨越数年的传送门相关的争论。

视频还在做，暂未发布/

[在线模拟器](https://baopinsui-portal-v33.brainy-rhino-3764.chatgpt.site) · [已发布的数据分卷](https://github.com/baopinshui/portal-spacetime/releases) · [数据下载说明](计算结果/README.md)

在浏览器中追踪穿过传送门的测地线。可以改变门户的尺寸、运动与拼接方式，观察光路、频移、时钟和物体穿越的过程。

| 目录 | 从这里开始 |
| --- | --- |
| [实时渲染](实时渲染/) | 下载并打开 [v3.3 单文件](实时渲染/portal_realtime_v3_3.html)，在顶栏选择中文或 English。需要支持 WebGL 2 的浏览器。 |
| [时空构造与性质](时空构造与性质/) | [构造解释](时空构造与性质/构造解释.md) · [度规的对称形式](时空构造与性质/当前传送门度规_对称形式.md) · [非惯性门性质](时空构造与性质/非惯性门性质.md) |
| [弹性介质](弹性介质/) | [凝胶和钢材](弹性介质/offline-rim/README.txt) · [Weyl 介质模拟](弹性介质/offline-weyl/README.md) · [钢材参考计算](弹性介质/offline-steel/README.txt) |
| [数值相对论](数值相对论/) | [三维非线性时空与双弹性材料求解器](数值相对论/portal_nr/README.md) |
| [计算结果](计算结果/) | 分卷索引、校验与按目录下载工具。无需下载全部数据即可运行实时版。 |
| [镜头制作](镜头制作/) | 讲稿、分镜、场景模板、渲染与剪辑脚本。仓库不包含视频文件。 |

## 构建与运行

在根目录用 Node.js 和 Python 3 执行 `node 实时渲染/proper-portal/build.cjs`，生成 `实时渲染/portal_realtime_v3_3.html`。正常使用请直接打开 HTML。Windows 的本地 Vulkan 兼容启动器会关闭该浏览器实例的沙箱，仅用于可信的本地页面。

[Weyl 3+1D](实时渲染/Weyl-3+1D.html) 也位于实时渲染目录。

[早期动态构造](实时渲染/portal_realtime_dynamic_legacy.html) 独立于 v3.3。历史镜头脚本中仍有原制作机路径、外置盘路径及对前一镜素材的依赖。离线求解器的 Python、GPU 与编译环境见各模块说明。
