# 坨媽头 tmt · 渲染 / 技术美术作品集

[访问网站](https://tmt2077.github.io/) · **v1.11.1** · [迭代记录](CHANGELOG.md) · [中文更新指南](docs/EDITING.md)

![网站预览](screenshot_full.png)

全站底色采用近白冷粉 `#fffcfe`，搭配原紫粉色字色 `#7f1769` 与浅粉卡片层次。[配色依据](docs/PALETTE.md)。顶部保留完整人物与黑色手提包，饱和度为 75%；不显示提示栏、装饰画框、口号及标签。普通作品连续显示并左右交错，保留横线，不显示序号和分类标签。卡片文字为中等字重标题、轻字重正文；链接只给文字加下划线，箭头不加。

## 在线更新

在 GitHub 上编辑 [visibility.toml](https://github.com/tmt2077/tmt2077.github.io/edit/main/contents/visibility.toml)，找到作品名，将引号内改为「显示」「仅分类」或「隐藏」。修改文案请编辑 [projects.json](https://github.com/tmt2077/tmt2077.github.io/edit/main/contents/projects.json)。提交到 main 后，在 [Actions](https://github.com/tmt2077/tmt2077.github.io/actions/workflows/pages.yml) 查看进度。请以「自动发布作品集」工作流的结果为准。

当前保留分支发布，工作流会等待同一提交的分支发布结束。建议在 Settings → Pages → Source 选择 GitHub Actions，避免重复发布。生成结果直接发布，不回写仓库里的 HTML。

## 内容归类

| 文件 | 修改内容 |
| --- | --- |
| `contents/site.json` | 导航、顶部背景、分类、关于我、联系、简历下载和页脚 |
| `contents/projects.json` | 每个作品的标题、封面、排序、简介、技术说明、图片与视频 |
| `contents/video-clips.json` | 原视频时间段、剪辑批次、首页 5 秒片段与详情完整片段 |
| `contents/document-media.json` | 最新作品 PDF 的图片、图表页码与工具分区来源 |
| `contents/notes.json` | 学习笔记文字、缩略图和 PDF |
| `contents/resume.html` | 简历正文 |
| `templates/` | 页面结构，已按内容区加中文注释 |
| `static/css/portfolio.css` | 统一字体、粉色、字号、间距、分隔线、手机与打印样式，按 01–10 分区 |
| `static/js/portfolio.js` | 手机菜单、视频预览、连续作品分类、大图、打印，按 01–05 分区 |

JSON 内的 `_说明` 和 `_字段说明` 是编辑提示，不会显示在网页。具体更新与视频接入方法见 [编辑指南](docs/EDITING.md)。

宝塔上传包可用 `python scripts/package_site.py --base-url https://tmt2077.cn --output /path/to/site.zip` 生成，操作方法见 [部署说明](docs/DEPLOYMENT.md)。

详情页左侧为标题、副标题，右侧集中简介、项目说明、工具、制作步骤和文档入口；文字自然撑高顶部，平板和手机改为上下排列。媒体在说明之后按原比例逐项整行展示，视频不并排。底部只保留上一件、全部作品、下一件的切换文字。首页“查看项目”仅文字下方显示横线，箭头无横线。

## 生成与检查

Python 3.12 或更高版本：

```sh
python scripts/build_portfolio.py
python -m http.server 3000 --bind 0.0.0.0
```

打开 `http://localhost:3000`。本地预览前请重新生成 HTML，线上由 Actions 构建发布，不依赖 Node.js 或外部字体 CDN。

在具备 Playwright 与 Chromium 的环境中检查：

```sh
python scripts/check_portfolio.py
python scripts/check_video_previews.py
```

原有作品图来自仓库已有的 `portfolio.pdf`，保留原比例详情及 PDF 链接。需要重新导出时，在具备 PyMuPDF 与 Pillow 的环境中运行 `python scripts/export_media.py`。

## 作品视频

《黑神话·小雷音寺逆向》置顶，封面和标题可直接试玩，点击「查看流程」可阅读五步制作简介。其余作品按显隐配置展示。视频成功播放后显示，加载中、失败或自动播放受限时保留静态封面。离屏、后台、减少动态和省流量设置会暂停或避免自动加载。详情页展示原视频中对应的完整相关片段。

水墨合集通过 `ink-series` 控制显示。首页用五张竖向局部截图，详情页通过 `media_sections[].project` 引用原项目的山林、材质、角色和技能视频与图片。原卡片保持隐藏，详情地址仍有效。

最新 PDF 的资源清理、场景材质系统与四类编辑器工具已整理到首页。四类编辑器工具和交互草地合并为“场景美术工具集”，首页封面以五条局部竖图并排，详情按五个分区展示视频或截图，内容映射见 [来源说明](docs/CONTENT_SOURCES.md)。

视频按 `static/assets/videos/tools/`（程序化工具）、`rendering/`（渲染与材质）、`interaction/`（交互系统）分类，每个作品单独保存 `preview.mp4`、`detail.mp4`、`poster.webp`。源视频在 `source/`，剪辑时间与替换方法见 [视频清单](docs/VIDEO_CLIPS.md)。

```sh
python scripts/export_videos.py --source /path/to/2025作品集.mp4 --batch tools
```

批次可选 `tools`、`rendering`、`interaction`，省略 `--batch` 则处理全部。已移出首页或合并的独立作品在 `contents/visibility.toml` 中设为「隐藏」，旧详情地址和资料保留。

## 岩石减面与烘焙

[查看对比](https://tmt2077.github.io/projects/ai-workflow.html) · [更新图片](docs/EDITING.md#岩石减面与烘焙)

“AI自动化岩石减面”卡片位于小雷音寺之后，也收录在“AI全生产流程”分类中。拖动分隔线对比同一视角的模型，放大或全屏时加载 4K 图片。

## AI管线-原画建筑生成低模

[查看六栋建筑](https://tmt2077.github.io/projects/ai-architecture.html) · [更新图片](docs/EDITING.md#建筑低模)

建筑卡片紧跟岩石减面，封面取自花店原画局部。选中一栋楼，上下两组对比图同步更新。第一组对照彩色原画与 UE 5.8 实拍，第二组可切换贴图、建筑线框、完整线框和饰条分布，并显示源四边面与 UE 近景三角面数。紧接着的 [360° 建筑模型](https://tmt2077.github.io/projects/ai-architecture.html#model-view) 同步切换建筑，支持旋转、缩放、平移、全屏及白模和四边面线框切换。[模块化拼接](https://tmt2077.github.io/projects/ai-architecture.html#assembly)按四步显示构件组合。[UV 与材质贴图](https://tmt2077.github.io/projects/ai-architecture.html#uv-maps)展示每栋的双通道布局与实际材质贴图。制作过程包括 Blender 视口和 SDXL 图生图中间帧。原作画面版权归各自权利人所有，不适用代码许可。

每轮提交更新 `VERSION` 与 `CHANGELOG.md`，提交备注同时写明版本、改动与验证结果。

## License

[MIT](LICENSE)。本地字体授权见 `static/assets/fonts/`。
