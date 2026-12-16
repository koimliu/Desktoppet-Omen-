# 桌面宠物 Desktop Pet

一个基于 **Python + PyQt5** 的桌面宠物程序：一只紫色兜帽小猫会在屏幕上自由行走，支持拖拽、缩放、喷漆特效与系统托盘常驻，透明无边框窗口，不打扰日常使用。

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PyQt5](https://img.shields.io/badge/PyQt5-5.15+-41CD52?logo=qt&logoColor=white)](https://pypi.org/project/PyQt5/)
[![Bilibili 演示](https://img.shields.io/badge/Bilibili-演示视频-FF6699?logo=bilibili&logoColor=white)](https://www.bilibili.com/video/BV1HxVS61EVu/)

🎬 演示视频：https://www.bilibili.com/video/BV1HxVS61EVu/

## 功能亮点

- **自由行走**：在屏幕可用区域内随机选点、平滑移动，到达后随机停留 2–5 秒再出发；朝向自动跟随移动方向（往左走自动镜像），停下时动画定格不原地踏步
- **多显示器适配**：按宠物当前所在屏幕计算活动范围，副屏上也不会走错位置
- **拖拽移动**：左键按住任意拖放，松手后自动恢复行走
- **双模式缩放**：滚轮连续缩放（0.1x–3.0x），或右键/托盘菜单五档预设（10%–100%），菜单带选中状态同步
- **喷漆特效**：随机播放 12 种喷漆动画（GIF/WebP 混合素材自动扫描），双击关闭，3 分钟后自动消失
- **Q 动画**：一键触发完整动作动画，播放期间防重复触发，结束后自动恢复行走
- **系统托盘常驻**：托盘图标 + 右键菜单（动作 / 大小 / 退出），关闭窗口不退出程序

## 技术实现

| 模块 | 实现要点 |
| --- | --- |
| 窗口 | 无边框 + 透明背景 + 置顶 + Tool 窗口，不占任务栏 |
| 动画 | `QMovie` 播放 GIF；自定义 `PetLabel` 用 `QPainter` 镜像绘制实现朝向翻转，无需双份素材 |
| 行走 | `QTimer` 驱动逐帧移动 + 随机目标点 + 停留计时，停留期间停表省资源 |
| 交互 | 鼠标拖拽、滚轮缩放、右键菜单、托盘菜单、双击关闭特效 |
| 素材 | 喷漆素材运行时扫描目录，增删文件无需改代码 |

## 快速开始

环境要求：Python 3.10+

```bash
# 安装依赖（国内可用阿里镜像）
pip install -r requirements.txt
# pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/

# 运行
python main.py
```

## 操作说明

| 操作 | 效果 |
| --- | --- |
| 左键拖拽 | 移动宠物位置 |
| 滚轮滚动 | 连续缩放大小（0.1x–3.0x） |
| 右键点击宠物 | 弹出功能菜单 |
| 托盘图标右键 | 动作 / 大小 / 退出 |
| 双击喷漆动画 | 关闭该喷漆特效 |

## 项目结构

```
├── main.py            # 程序入口（行走、交互、托盘、特效）
├── requirements.txt   # 依赖：PyQt5
└── assets/
    ├── zoul.gif       # 行走动画
    ├── q_jin.gif      # Q 动画
    └── penq/          # 12 种喷漆动画素材
```
