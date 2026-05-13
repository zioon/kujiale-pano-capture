---
name: kujiale-pano-capture
description: 酷家乐3D全景效果图存档技能。当用户提供酷家乐全景漫游链接（pano.kujiale.com），要求截图保存、存档留底、导出效果图时使用。通过Playwright无头浏览器加载页面，直接操控Three.js相机实现精确360°旋转截图，覆盖所有户型导航视角点。
agent_created: true
---

# 酷家乐3D全景效果图存档

> `capture.py` 已打包在技能目录中，调用技能时直接使用。

## 输入

用户提供一个酷家乐全景漫游链接，格式如：
`https://pano.kujiale.com/cloud/design/{DESIGN_ID}/airoaming?friendid={FRIEND_ID}&fromqrcode=true&min=minpic&needmplogin=1`

## 输出

按规范命名的文件夹，包含所有场景的精确截图：

- 文件夹名：`酷家乐3D全景效果图-方案ID{DESIGN_ID}-留底时间YYYY年MM月DD日HH时MM分`
- 文件命名：`scene{编号}_{房间名}_{视角|默认}_{角度}°_{时间戳}.png`

## 使用方式

1. 从用户提供的链接中提取 `DESIGN_ID` 和完整URL
2. 修改脚本底部 `URL` 和 `OUTPUT_BASE` 变量
3. 运行 `python <技能目录>/capture.py`
4. 脚本自动：加载页面 → 截初始场景 → 激活户型导航 → 逐视角点截8方向
5. 最终文件夹自动以规范格式命名

## 工作原理

### 页面结构

酷家乐全景页面是 WebGL 3D 场景：
- `window.sdk_instance` — 主SDK实例
  - `.viewer` — 全景查看器
    - `.camera` — Three.js 透视相机（`camera.rotation.y` = yaw轴）
    - `.view` — 当前视角参数 `{hlookat, vlookat, fov}`
- `.mainMenu-button` — 底部菜单（"房间选择"/"户型导航"等）
- `[class*="floorplan-guider-point"]` — 户型导航点（DIV元素）
- `[class*="room-name"]` — 房间名显示

### 截图策略

1. 仅遍历**户型导航视角点**（不与"房间选择"列表交叉）
2. 额外截取**初始默认场景**（页面首次加载的视角）
3. 每个点8方向精确旋转

### 旋转方案

直接设置 `camera.rotation.y`（弧度值），8步每步45°，精确覆盖360°：

```js
cam.rotation.y = baseY + angle * Math.PI / 180;
cam.updateMatrixWorld();
viewer.view.hlookat = cam.rotation.y * 180 / Math.PI;
```

**不用鼠标拖拽**的原因：距离-角度映射不确定且累积误差大。

### 依赖

- Python 3.8+
- `playwright` + `playwright install chromium`
