# 弹性介质

- [Start-Gel-Steel.cmd](Start-Gel-Steel.cmd) 启动凝胶和钢材队列。[Monitor-Gel-Steel.cmd](Monitor-Gel-Steel.cmd) 查看进度。[Start-Implicit-Steel.cmd](Start-Implicit-Steel.cmd) 单独启动隐式钢材计算。
- [offline-rim](offline-rim/) 包含门框、材料切面和实验队列。[offline-weyl](offline-weyl/) 包含 Weyl 尺度计算和二维钢材预览程序。
- [offline-solid](offline-solid/)、[offline-steel](offline-steel/)、[offline-thin](offline-thin/) 和 [offline-dust](offline-dust/) 分别保留弹性体、钢材、薄门和尘埃模型。[rebuild-11](rebuild-11/) 保存十一组场景的重建工作流。
- 启动脚本使用制作机上的 Python 环境和输出盘。换机前先核对脚本中的 RUNTIME、输出路径和 GPU 依赖。查看既有结果可直接使用[下载工具](../计算结果/README.md)。
