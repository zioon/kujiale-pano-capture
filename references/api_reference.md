# 酷家乐全景页面 API 参考

> 通过 `window.sdk_instance` 暴露的 SDK 结构

## SDK 顶层

```js
window.sdk_instance = {
    panoCore: { ... },   // 核心模块
    viewer: { ... },     // 全景查看器（与 panoCore.viewer 同一引用）
    document: { ... },   // 文档/热点管理
    i18n: { ... },       // 国际化
    config: { ... },     // 配置
    ui: { ... },         // UI层
    // 方法
    init(), start(), reload(), dispose(), resize(),
}
```

## viewer（全景查看器）

```js
viewer = {
    // -- 相机 --
    camera: THREE.PerspectiveCamera,  // Three.js 相机对象
        camera.rotation: { x, y, z }  // y = yaw轴（水平旋转），单位弧度
        camera.quaternion: { x, y, z, w }
    
    // -- 当前视角 --
    view: {
        hlookat: -180,   // 水平角（度数）
        vlookat: 0,      // 垂直角（度数）
        fov: 70,         // 视场角（度数）
    },
    
    // -- 方法 --
    changeView(hlookat, vlookat, fov, duration_ms, callback),
    loadScene(sceneId, params, callback),
    changeLevel(levelIndex, data),
    switchToHouse(),
    switchToPanorama(),
    getPlayer(),
    reloadView(data),
    startVr(),
    
    // -- 子模块 --
    player: { core, extensions, ... },
    dimension: { enabled, sceneLines, ... },
    vrcontrol: { enabled, cameraControls, sceneNavigator, ... },
    autoRotate: { paused, viewer, rate },
    
    // -- 状态 --
    switching: false,       // 是否正在切换场景
    houseLoaded: false,     
    isReady: true,
}

// ⚠ 注意：viewer 和 panoCore.viewer 指向同一个对象
window.sdk_instance.viewer === window.sdk_instance.panoCore.viewer  // true
```

## 相机旋转关键操作

```js
const viewer = window.sdk_instance.viewer;
const cam = viewer.camera;

// 读取当前 yaw
let currentYaw = cam.rotation.y;  // 弧度，范围 [-π, π]

// 设置 yaw
cam.rotation.y = targetRadians;
cam.updateMatrixWorld();

// 同步 viewer.view（否则UI不同步）
viewer.view.hlookat = cam.rotation.y * 180 / Math.PI;
```

## 配置

```js
config = {
    panoType: 3,             // 全景类型
    imageType: "cube",       // cube / sphere
    id: "3FO3B6HKJSUW",      // 方案ID
    planId: "3FO3B6HKJSUW",
    locale: "zh_CN",
    hasUI: true,
    multiresEnabled: true,
    enableRuler: true,
}
```

## DOM 选择器

| 用途 | 选择器 |
|------|--------|
| 户型导航点 | `[class*="floorplan-guider-point"]` (DIV only) |
| 底部菜单按钮 | `.mainMenu-button` |
| 房间名显示 | `[class*="room-name"]`, `.index-module__room-name-container` |
| 3D Canvas | `canvas` |

## 已知问题

- `changeView()` 可用但会触发内部导航逻辑，可能导致页面重载
- 直接操作 `camera.rotation.y` 不触发导航，是最稳健的方案
- 设置 rotation 后 `updateMatrixWorld()` 是必需的，否则渲染不更新
