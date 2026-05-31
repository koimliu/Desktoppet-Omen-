# 桌面宠物

一个基于 PyQt5 的桌面宠物程序，宠物会在屏幕上自由行走，支持交互操作和系统托盘。

## 演示

[![Bilibili 演示视频](https://img.shields.io/badge/Bilibili-演示视频-FF6699)](https://www.bilibili.com/video/BV1HxVS61EVu/?vd_source=cbca99865456512eeb55052aba39f30a)

点击上方链接或直接访问：https://www.bilibili.com/video/BV1HxVS61EVu/

## 功能

- **自由行走**：宠物会在屏幕可用区域内随机走动
- **拖拽移动**：鼠标左键按住宠物可拖拽到任意位置
- **右键菜单**（或系统托盘菜单）：
  - **动作** — 喷漆动画 / Q 动画
  - **大小** — 支持 10%、20%、30%、50%、100% 五档缩放
- **滚轮缩放**：在宠物上滚动滚轮可连续调节大小（0.3x – 3.0x）
- **喷漆特效**：随机播放12种喷漆 GIF 动画，3 分钟后自动消失

## 依赖

**Python 3.10+** — [官网下载](https://www.python.org/downloads/)

- [PyQt5](https://pypi.org/project/PyQt5/)

安装依赖：

```bash
pip install PyQt5

国内阿里镜:pip install PyQt5 -i https://mirrors.aliyun.com/pypi/simple/
```

## 操作说明

| 操作           | 效果                           |
| -------------- | ------------------------------ |
| 左键拖拽       | 移动宠物位置                   |
| 滚轮滚动       | 缩放宠物大小                   |
| 右键点击       | 弹出功能菜单                   |
| 托盘图标右键   | 弹出完整菜单（动作/大小/退出） |
| 喷漆动画上双击 | 关闭该喷漆特效                 |
