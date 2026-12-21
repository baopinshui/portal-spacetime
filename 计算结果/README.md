# 计算结果

[index.json](index.json) 列出 14,306 个文件，合计约 882.72 GiB。每行记录相对路径、起始字节和长度。原始文件按顺序串联，分成 3,531 卷，每卷 256 MiB，尾卷按实际大小保存。每 800 卷组成一组，首组标签是 data-local，后续为 data-2 至 data-5。分组可以跨越数据目录。

[GitHub Releases](https://github.com/baopinshui/portal-spacetime/releases) 的原始数据上传已暂停。当前仅发布了第 00000 至 00019 卷，共 5 GiB。索引列出完整数据目录，未发布的分卷暂不可下载。只有涉及的分卷都发布后，才能完整恢复对应文件。

## 按需还原

使用 Python 3.9 或更高版本。在本目录运行以下命令，先列出选择范围，再下载。路径区分大小写。请使用单独的空输出目录，重试时沿用原命令。

```console
python restore.py "本地/数值相对论/portal_nr/sample/"
python restore.py "本地/数值相对论/portal_nr/sample/" --download --output sample-data
python restore.py "移动盘/数值相对论/double_v21_001/"
python restore.py "本地/实时渲染/examples/material-results/"
python restore.py "移动盘/弹性介质/"
```

脚本按需下载相关分卷，核对 GitHub 返回的 SHA-256 后写回原文件。目标目录内的 .parts 保存已校验记录。若遇到未发布的分卷或网络中断，稍后重新执行。大批量下载可能遇到 GitHub API 限流。

原始数据保留实验目录结构。名称带 partial、part、packing 或 test 的内容包括未完成的计算、测试样本和检查点，请参考同目录的运行记录判断用途。不要把它们作为已收敛的物理解。
