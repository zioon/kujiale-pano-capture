# 酷家乐3D全景效果图存档 (kujiale-pano-capture)

自动抓取酷家乐全景漫游链接中的所有视角点，通过操控Three.js相机精确旋转360°，生成完整的3D效果图留底。

## 功能

- 🖼️ 自动识别所有户型导航视角点，按房间名归类
- 🎯 每个视角点精确覆盖8个方向（0°/45°/90°/135°/180°/225°/270°/315°）
- 🔧 直接操控Three.js `camera.rotation.y`，零累积误差
- 📁 自动按规范命名输出文件夹
- 🚀 基于Playwright无头浏览器，全自动流程

## 快速开始

### 安装依赖

```bash
pip install playwright
python -m playwright install chromium
```

### 使用

```bash
python capture.py <酷家乐全景链接> <输出目录>
```

### 输出

```
酷家乐3D全景效果图-方案ID3FO3B6HKJSUW-留底时间2026年05月13日10时00分/
├── scene00_客餐厅_默认_角度000°_20260513_101015.png
├── ...
└── scene11_主卫_视角11_角度315°_20260513_101015.png
```

## 工作原理

1. Playwright 无头浏览器加载酷家乐全景页面
2. 截取初始默认场景 + 遍历户型导航所有视角点
3. 每个视角点：直接设置 `camera.rotation.y`，步进 45°×8 覆盖360°
4. 自动重命名为规范文件夹名

## 依赖

- Python 3.8+
- Playwright + Chromium
