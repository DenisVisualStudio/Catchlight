# Catchlight

**免费、开源的 Blender 摄影棚。** 真实的闪光灯、真实的附件、准确的测光表，还有一台按真实曝光工作的相机。租棚之前，先把光布好。

[官网](https://catchlight.denisvisualstudio.com/zh/) · [下载](https://github.com/DenisVisualStudio/Catchlight/releases/latest) · [English](README.md)

![巴黎公寓风格影棚里的三灯布光，Catchlight 渲染](docs/images/studio.jpg)

## 功能

- **灯具**：Godox、Profoto、Aputure、Nanlite、ARRI 共 27 盏，按真实闪光指数建模。功率按档调，色温可调，支持高速同步的减光。
- **附件**：64 种柔光箱、条形箱、八角箱、抛物线反光伞、雷达罩、束光筒、菲涅尔、投影灯和图案片。
- **控光工具**：48 件旗板、黑网、泡沫板、V 型板、反光板、蝴蝶布架、柔光纸框。
- **校准过的透光材料**：18 种（LEE 216 / 250 / 251 / 252 / 410 / 129、网格布、丝绸、棉布、黑网、玻璃、乳白亚克力），渲染实测的透过率和厂家数据相差不超过 0.1 档。
- **测光表**：每盏灯在主体处的入射测光值，中间隔着柔光布也算进去。直接输入光圈，功率自动反推。
- **相机**：快门、光圈、ISO、白平衡按 1/3 档拨，画幅比例、景深、自动对焦到主体、直方图、伪色、构图辅助线。
- **拍摄条和出片队列**：按下快门，照片在后台进程里渲染，你继续布光。每张照片都存着完整布光，随时可以恢复。
- **房间**：12 种影棚房间，真实开窗、天窗、护墙板线条、无影墙，层高 2.6 到 12 米。太阳位置按城市、日期、时间计算。
- **视口手柄**：在 3D 视图里直接拖灯绕主体转、升降、俯仰、调功率。
- **布景**：道具自动落到下面的台面上，手柄在产品中心，房间的墙可以直接拖，天花板默认隐藏。挪动设备后线材自动重新走线；一键在桌下装插线板，地上只留一根线通到墙插座。
- **布光图**：俯视灯位图、相机参数、器材清单，导出 PDF。
- **八种语言**：English、简体中文、繁體中文、日本語、한국어、Deutsch、Français、Español。

![裸灯直打、隔丝绸、隔全网格布](docs/images/diffusion.jpg)

![Blender 里的拍摄条](docs/images/capture-bar.jpg)

## 安装

需要 macOS（Apple 芯片或 Intel）上的 Blender 4.5 或更新版本（在 Blender 5.3、Cycles 下开发）。

1. 到 [Releases](https://github.com/DenisVisualStudio/Catchlight/releases/latest) 下载最新的 `.zip`。
2. Blender 里打开 **编辑 › 偏好设置 › 获取扩展**，点右上角的箭头，选 **从磁盘安装…**，选中这个 zip。
3. 在 3D 视图按 **N**，打开 **Catchlight** 标签，点 **演示影棚**。

自己打包：

```bash
blender --command extension build --source-dir photo_studio
```

## 不包含模型和贴图

这个仓库只有插件代码、插件自己的图标，和一个 CC0 的基础人体模型。

- **人物模特**：请自备。`.blend`、`.fbx`、`.obj`、`.glb`、`.usdz` 都能导入。RenderPeople、3D Scan Store、Ten24 等扫描真人各有各的授权，需要到它们的官网自行下载。
- **房间材质**：房间用的是 [ambientCG](https://ambientcg.com) 的 CC0 贴图，没有打包进来。

详见 [THIRD_PARTY.md](THIRD_PARTY.md)。

## 开发

```bash
blender -b --factory-startup -P tests/all.py        # 全量自检
blender -b --factory-startup -P tests/exposure.py   # 灰卡曝光实测
blender -b --factory-startup -P tests/diffusion.py  # 透光材料对照厂家数据
```

所有器材数据都在 `photo_studio/data.py`。加灯或附件只改这里，再跑 `tools/生成缩略图.py` 渲染图标。

## 许可证

[GPL-3.0-or-later](LICENSE)。

Godox、Profoto、Aputure、Nanlite、ARRI、LEE Filters 均为各自所有者的商标。Catchlight 是独立项目，与它们没有关联，也未获其背书。灯具和附件模型是按公开规格自建的原创几何体。
