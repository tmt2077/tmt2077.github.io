# 作品集更新指南

在 GitHub 上编辑 [visibility.toml](https://github.com/tmt2077/tmt2077.github.io/edit/main/contents/visibility.toml)，找到作品名，将引号内改为「显示」「仅分类」或「隐藏」。修改文案请编辑 [projects.json](https://github.com/tmt2077/tmt2077.github.io/edit/main/contents/projects.json)。提交到 main 后，在 [Actions](https://github.com/tmt2077/tmt2077.github.io/actions/workflows/pages.yml) 查看进度。保留分支发布时，可能会先短暂显示仓库中的旧页面。请以「自动发布作品集」工作流的结果为准。

新增作品默认显示。修改或删除作品 id 时请同步修改或删除显隐文件中的对应行。独立配置优先于旧 JSON 中的显隐设置。隐藏只移除展示入口，详情页和媒体仍然公开。

## 去哪里修改

| 要修改的内容 | 文件与字段 |
| --- | --- |
| 姓名、邮箱、地点、导航 | `contents/site.json` 的通用字段与 `nav` |
| 联系页展示的 GitHub、知乎等地址 | `contents/site.json` → `contact.social`；该页不包含发送表单 |
| 顶部人物、姓名、标题和饱和度 | `contents/site.json` → `hero` |
| 首页四个分类 | `contents/site.json` → `categories` |
| 关于我、联系方式文字 | `contents/site.json` → `home` |
| 作品标题、封面、简介、图像、视频 | `contents/projects.json` → `projects` 中的对应项目 |
| 视频剪辑时间、分类与批次 | `contents/video-clips.json`，对应 [视频清单](VIDEO_CLIPS.md) |
| 最新 PDF 的截图与图表来源 | `contents/document-media.json`，对应 [来源说明](CONTENT_SOURCES.md) |
| 简历正文 | `contents/resume.html` |
| 最新简历 PDF 下载路径 | `contents/site.json` → `resume` |
| 学习笔记的文字、小图、PDF | `contents/notes.json` |
| 页面结构 | `templates/`，已按区域加中文注释 |
| 字体、粉色、间距、字号 | `static/css/portfolio.css`，按 01–10 分区 |
| 菜单、视频预览、分类、大图、打印 | `static/js/portfolio.js`，按 01–05 分区 |

JSON 内的 `_说明`、`_字段说明` 和媒体的 `_说明` 是编辑注释，不会显示到网站。请保留 JSON 的双引号与逗号，不添加 `//` 注释。

## 更新已有作品

1. 在 `contents/projects.json` 用作品的 `id` 或中文标题找到项目。
2. 修改 `title`、`subtitle`、`summary`、`focus`、`tools` 和 `steps`。
3. 替换 `cover` 为首页封面路径。首页图片比例与焦点在 `home.aspect`、`home.position` 中设置；详情图保留原比例。
4. 在 `media` 中增删图片与视频，数组顺序就是展示顺序。
5. 首页先排 `home.pinned` 为 true 的作品，再排有 `home.preview` 的作品，再排静态作品；同组内由 `home.order` 控制顺序，分类和详情导航保持一致。
6. 在 `contents/visibility.toml` 设为「显示」可进入首页及所属分类，「仅分类」只在所属分类显示，「隐藏」从首页、分类和相邻作品导航移除。

首页使用左图右文、左文右图交错排列。标题在图片旁边，文字层级为主标题、副标题、短介绍、项目入口；不显示序号和分类标签。卡片介绍使用紫粉色、中等字重标题与轻字重正文，其他正文保留深色。要调整卡片间距与横线，修改 CSS 第 04 区的 `.work-entry`；封面最高 300px，避免卡片过高。“查看项目”的横线由 `.entry-link .link-label` 的底边框绘制，箭头不加线。

## 首页 5 秒视频与详情完整片段

视频分为 `tools`（程序化工具）、`rendering`（渲染与材质）、`interaction`（交互系统）三批。每个作品都有自己的文件夹，内含 `preview.mp4`、`detail.mp4`、`poster.webp`；原始素材在 `static/assets/videos/source/`。首页与详情使用独立文件，替换时不会相互影响。

```json
"preview": {
  "src": "static/assets/videos/rendering/ink-world/preview.mp4",
  "duration": 5,
  "fit": "cover"
}
```

这段配置位于作品的 `home` 对象中。`fit: contain` 完整保留参数界面与字幕，`cover` 填满卡片，适合场景与角色镜头。`cover` 字段仍是静态封面，视频加载中、失败或不能自动播放时显示该封面。不配置 `home.preview` 即仅显示图片。

首页预览固定 5 秒、无音轨，进入视口后加载并静音循环。离屏、分类移除或切换到后台会暂停；减少动态、省流量或无 JavaScript 时使用静态封面。详情视频位于 `media` 数组第一项，保留原音轨、播放、拖动与全屏控制，不截成 5 秒。

原片时间段与选择依据在 `contents/video-clips.json`，完整文件对应关系见 [VIDEO_CLIPS.md](VIDEO_CLIPS.md)。修改时间段后运行：

```sh
python scripts/export_videos.py --source /path/to/2025作品集.mp4 --batch rendering
python scripts/build_portfolio.py
```

导出依赖本机 FFmpeg / ffprobe。短于 5 秒的首页演示原速重复补足，详情保留原长度；输出为 H.264 / yuv420p / faststart MP4。直接替换文件时，请保持相同路径，并确保首页 MP4 长度为 5 秒。

## 作品详情页结构

电脑端左侧主标题、副标题，右侧集中简介、项目说明、工具、制作步骤和文档入口；平板和手机依次上下排列。右侧文字不设固定高度，不截断内容；长文自然撑高顶部，主图跟随其后。段落间距在 CSS 第 05 区的 `.project-description`、`.project-steps`、`.project-sources` 调整。

标题文案对应 `title`、`subtitle`、`summary`；项目说明对应 `focus`、`tools`、`steps`、`source`、`extra`。结构在 `templates/project.html`，顶部只显示一份说明。下面所有媒体按 `media` 数组顺序连续展示，每项独占整行并保持原始比例。

“场景美术工具集”使用 `media_sections` 定义分区标题、简介与顺序，`media[].section` 指定每个视频或截图的归属。当前为交互草地、Water 地形烘焙、材质实例贴图编辑、贴图合并与材质烘焙、通道与纹理数组五区。首页 `home.collage` 将五张原截图裁成竖向窄图，从左到右并排，保持卡片原尺寸；`position` 控制裁切焦点。`home.summary` 为首页短介绍，不显示工具名称列表；详情顶部逐项功能说明在 `steps` 中。上传新的工具演示后，将对应分区的图片媒体改为 `type: video` 并填写 `src`、`poster` 与尺寸即可；首页 5 秒预览仍由 `home.preview` 独立配置。

底部只显示“上一件作品 / 全部作品 / 下一件作品”，不显示相邻作品名称、图片或“继续浏览”推荐区。相邻链接按 `projects` 数组顺序循环生成。

## 顶部人物与色彩

- `hero.characters`：原背景人物的透明 WebP 前景，原图仍保留在 `static/assets/img/background.jpeg`。
- 人物素材保留黑色手提包；页面不添加人物后方的装饰画框。
- `hero.saturation`：图层饱和度，当前 `0.75` 表示原饱和度的 75%。文字颜色不受此滤镜影响。
- `hero.title`、`subtitle`：顶部可编辑文案。提示条、口号和标签已删除。
- 全站屏幕底色在 CSS 第 02 区的 `--page-surface` 配置，顶部同步使用同一底色。
- 当前配色以紫粉字色搭配近白冷粉，颜色表和选色依据见 [PALETTE.md](PALETTE.md)。
- 图层结构在 `templates/partials/hero.html`，人物位置与手机排列在 CSS 第 03 区。

`id` 决定 `projects/id.html` 的网址。更新作品时尽量保持原有 `id`，便于已有链接继续使用。

## 图片与视频配置

图片示例（把文件放进仓库后填写路径）：

```json
{
  "type": "image",
  "src": "static/assets/works/my-work.webp",
  "width": 1600,
  "height": 900,
  "caption": "效果图说明",
  "layout": "full"
}
```

- `layout` 统一填写 `full`，图片、真实视频和视频占位都独占整行；旧 `half` 值也会按整行展示。
- 项目说明已移到顶部，媒体不再按 `lead_count` 分组；该旧字段已移除。数组首图优先加载，后续图像按需加载。
- 图片点击后进入大图浏览，可用方向键切换、Esc 退出。
- `source` 是既有 PDF 图像的提取记录。直接添加自己的图片时可以省略。

真实视频示例：

```json
{
  "type": "video",
  "src": "static/assets/videos/my-demo.mp4",
  "poster": "static/assets/works/my-poster.webp",
  "width": 1920,
  "height": 1080,
  "caption": "引擎实时录屏",
  "layout": "full",
  "placeholder": false
}
```

视频使用浏览器原生播放、进度和全屏控制。没有实际文件时，保留 `src: ""` 与 `placeholder: true`，网页会显示待添加海报，不出现无效播放器。

## 岩石减面与烘焙

`ai-workflow` 设为“显示”，在全部作品中排在水墨合集前，也可从 AI 分类进入。编辑 `contents/projects.json` 的 `cover`、`summary` 与 `media`，素材目录为 `static/assets/works/rock/`。

- `comparison` 用于同机位对比。每组的 `folder` 指向图片目录，`views` 指定机位，`initial` 指定初始视角，`models` 的前两项分别为默认左图和右图。
- 每个机位提供 `机位-thumb.webp`，每个模型分别提供 `机位-模型.webp` 和 `机位-模型-4k.webp`。构建时检查模型图片是否齐全。
- `pairs` 逐组显示灰模的 `before`、`after` 和面数标签。点击图片可放大。

悬崖截图来自 RockView 4K 的 High、F、A 三版。独立砂岩截图来自 Rock04 AO 实测页，比较 AO 时应选择同面数的纯白与烘焙版本。五组灰模来自减面实测页。

## 建筑低模

`ai-architecture` 在首页和 AI 分类中紧跟 `ai-workflow`。编辑 `contents/projects.json` 修改标题和图注。图片位于 `static/assets/works/millhaven/`。

- 卡片和分享预览共用 `flower-shop.jpg`。封面截取花店彩色参考的局部，详情页保留完整的彩色构图。

- 两个 `comparison` 使用相同的 `sync`、`views` 和 `initial`，按建筑键同步选择。每组 `models` 的前两项指定默认左右图。第一组的 `details` 提示轮廓与门窗的观察点。
- 第二组的 `quads` 和 `triangles` 按建筑键分别填写 Blender 的源四边面和 UE 的 LOD 0 三角面数。每个视图的三角面数应为对应四边面数的两倍。对应 `wire` 的数字为隐藏植被面片后的网格数，`all` 为完整网格数，`trim` 为使用饰条材质的三角面数。填写整数，图内标注、缩略图和图注自动读取。
- 同名替换建筑截图后，更新该作品的 `media_revision`。构建会将版本号附在封面、对比图和图集的 URL 上，切换建筑或放大时沿用同一版本。
- `buildings` 中的 `art` 仅展示原作对照图内的新版彩色画面，保留原画面标识和作者链接。`native` 指定图像使用原生分辨率。请勿给原画人为添加 4K 放大版。
- `orbit` 紧跟带有 `quads` 的线框组，沿用该组的建筑键、标题、初始楼栋和 `wire` 面数。`angles` 为每栋初始水平角，单位为度。更换网格时，同步更新 `static/assets/works/millhaven/orbit/` 下的对应数据文件和 `media_revision`。构建时会校验每个文件的四边面数量并检查数据封装。
- 视图支持拖动旋转、Shift 加拖动平移、双指捏合和移动、单击激活后滚轮缩放。聚焦画布时也可用方向键旋转、加减键缩放、Home 复位、空格切换自动旋转。
- `assembly` 和 `uv-maps` 从 `study/` 加载同一栋建筑的拼装与贴图图解。各组 `view` 取建筑键，`sync` 与前两组对比保持一致。装配顺序为主体、开口部件、屋面、附属构件。UV0 显示饰条岛取样，UV1 标色对应四类几何和植被。代表材质的四张图分别是基础色、DirectX 法线，以及打包贴图的 R 粗糙度和 B 环境遮蔽通道。
- `lit` 是 4K UE 实拍，`wire` 隐藏了藤蔓一类的植被面片，`all` 显示含植被的完整四边面网格，`trim` 用橙色标出使用共享饰条图集的网格。四种图使用同一机位，均提供标准和 `-4k` 文件，另有一张 `-thumb` 缩略图。
- `gallery` 按 `groups` 显示制作过程。每组 `images` 的键是文件名主体，值是图注。`preview_suffix` 和 `full_suffix` 分别用于预览与大图。无脚本时所有组都直接显示。
- `blender` 为独立视口截图，`sd` 包含实际扫描图、按本版参数重跑的 SDXL 中间帧和 UE 贴图。

## 生成、检查和提交

```sh
python scripts/build_portfolio.py
python -m http.server 3000 --bind 0.0.0.0
```

本地浏览 `http://localhost:3000`。已具备 Playwright 和 Chromium 的环境可运行：

```sh
python scripts/check_portfolio.py
python scripts/check_video_previews.py
```

线上发布不需要手动提交生成的 HTML。发布新版本时同步更新 VERSION、CHANGELOG.md 和 README。
