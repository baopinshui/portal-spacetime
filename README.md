# 传送门 V3.3 与视频生成程序

本仓库保存 2026 年 12 月 6 日的 V3.3、四份解析文稿，以及截至第六节 B 门双侧入射镜头的制作程序。

## V3.3 和解析文稿

主程序是 [portal_realtime_v3_3.html](portal_realtime_v3_3.html)。Windows 本地启动方式见 [START-HERE.txt](START-HERE.txt)。构建入口为 `node proper-portal/build.cjs`。

- [构造解释](构造解释.md)
- [当前传送门度规的对称形式](当前传送门度规_对称形式.md)
- [非惯性门性质](非惯性门性质.md)
- [新度规下的临界入射重算](非惯性门临界入射_新度规重算.md)

## 镜头制作

| 目录 | 内容 |
| --- | --- |
| [tmp](tmp) | 按镜头、修订版本归档的场景、动画、相机轨迹、渲染、合成、编码和 Premiere 剪辑脚本 |
| [剪辑/分镜](剪辑/分镜) · [剪辑/场景模板](剪辑/场景模板) | 分镜配置、公式动画、绿板桌面和光学材质 |
| [rebuild-11](rebuild-11) · [视频输出](视频输出) | 离线物理场景的计算程序、镜头配置及导出脚本 |
| [system-temp](system-temp) | 原制作环境中保存在 Windows 临时目录的项目脚本和配置 |

最近的镜头在 [tmp/chapter-six-b-fork](tmp/chapter-six-b-fork)。从仓库根目录运行以下命令，可以用已有场景在本机 Chrome 中渲染几张 1080p 对照帧。输出位于该镜头目录的 `sample` 子目录。

```powershell
node tmp/chapter-six-b-fork/render.cjs sample --frames=0,440,658,812,1258
```

原项目根目录是 `D:\传送门`。复现旧镜头时，查看对应脚本使用的绝对路径、前一镜帧和输入文件。部分镜头还读取外来原片、Premiere 工程或单独存放的离线物理数据。这里保存的是制作源文件，尚未对全片做从零恢复测试。

第五节缠绕镜头的生成脚本还会读取根目录中的 `portal_realtime_dynamic_v4.html` 和 `dynamic-lab/model.js`。需要将成片接入 Premiere 的 JSX 脚本使用本机 Adobe ExtendScript 调试组件。
