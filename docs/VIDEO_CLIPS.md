# 作品视频剪辑清单

## 小雷音寺试玩

首页卡片展示新版空场广场中第三招的收尾，取自 WebGPU 实录的 00:09.367 至 00:14.367。静态封面取自 00:12.767，画面中红雷向四周散开，角色已经落地。视频为 1280 × 720、30 帧每秒的静音 H.264，共 150 帧，文件位于 `static/assets/videos/interaction/arc-071/`。点击卡片进入试玩，流程页保留原图。

## 2025 作品集

原素材：用户上传的 `2025作品集.mp4`，1280 × 720，约 2 分 19 秒。源文件保留在 `static/assets/videos/source/portfolio-2025.mp4`。

每个作品文件夹包含 `preview.mp4`（首页固定 5 秒、静音循环）、`detail.mp4`（详情完整相关片段，保留原音轨）和 `poster.webp`（静态回退封面）。时长不足 5 秒的演示原速重复，详情不补帧、不延长。

| 作品 | 素材分类 | 首页状态 | 预览原片时间 | 详情原片时间 | 文件夹 |
| --- | --- | --- | --- | --- | --- |
| 程序化地形生成 | 程序化工具 | 程序化地形生成 | 00:00.20–00:03.50 | 00:00.10–00:03.60 | `static/assets/videos/tools/houdini-terrain/` |
| 交互草地生成工具 | 程序化工具 | 不作首页预览 | 00:05.90–00:10.90 | 00:03.70–00:19.55 | `static/assets/videos/tools/interactive-grass/` |
| 水墨材质库 | 渲染与材质 | 不作首页预览 | 00:19.80–00:24.80 | 00:19.65–00:25.15 | `static/assets/videos/rendering/ink-materials/` |
| 水墨角色与动作 | 渲染与材质 | 水墨角色与动作 | 00:31.20–00:36.20 | 00:25.25–00:43.60 | `static/assets/videos/rendering/ink-character/` |
| 水墨山林 | 渲染与材质 | 水墨山林 | 00:50.40–00:55.40 | 00:44.72–00:56.30 | `static/assets/videos/rendering/ink-world/` |
| 水墨技能特效 | 渲染与材质 | 水墨技能特效 | 00:59.00–01:04.00 | 00:56.40–01:11.35 | `static/assets/videos/rendering/niagara-vfx/` |
| 神庙花园 | 渲染与材质 | 神庙花园 | 01:17.64–01:22.64 | 01:11.45–01:22.64 | `static/assets/videos/rendering/temple/` |
| 神庙光照切换 | 渲染与材质 | 神庙光照切换 | 01:22.75–01:26.65 | 01:22.70–01:26.70 | `static/assets/videos/rendering/temple-lighting/` |
| 第一人称交互系统 | 交互系统 | 不作首页预览 | 01:29.80–01:34.80 | 01:26.82–01:35.15、01:38.35–01:47.75、02:01.15–02:02.50、02:05.60–02:08.45 | `static/assets/videos/interaction/first-person-ui/` |
| 目标扫描与状态反馈 | 交互系统 | 目标扫描与状态反馈 | 01:47.85–01:50.95 | 01:35.25–01:38.30、01:47.85–01:50.95、02:02.63–02:05.50 | `static/assets/videos/interaction/target-scanning/` |
| 昼夜与天气系统 | 交互系统 | 昼夜与天气系统 | 01:53.70–01:58.70 | 01:51.08–02:01.05、02:12.57–02:18.88 | `static/assets/videos/interaction/weather-system/` |
| 动态广告牌材质 | 渲染与材质 | 不作首页预览 | 02:08.57–02:12.50 | 02:08.57–02:12.50 | `static/assets/videos/rendering/billboard-shader/` |

时间段与选择依据在 `contents/video-clips.json`，作品接入位置在 `contents/projects.json` 的 `home.preview` 和 `media`。

批次命令：`python scripts/export_videos.py --source /path/to/2025作品集.mp4 --batch tools`；分类可选 `tools`、`rendering`、`interaction`，默认全部处理。

直接更新时，可替换对应目录中的 MP4 与封面；保留文件名即可沿用页面配置。新增主题时同时更新剪辑清单与作品数据，然后重新生成页面。
