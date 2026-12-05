# 作品集更新指南

日常更新按“改内容 → 生成页面 → 检查 → 记录版本 → 提交”的顺序完成。网页直接读取生成后的 HTML；通常不需要改 CSS 或 JavaScript。

## 去哪里修改

| 要修改的内容 | 文件与字段 |
| --- | --- |
| 姓名、邮箱、地点、导航 | `contents/site.json` 的通用字段与 `nav` |
| 联系页展示的 GitHub、知乎等地址 | `contents/site.json` → `contact.social`；该页不包含发送表单 |
| 顶部人物、姓名、标题和饱和度 | `contents/site.json` → `hero` |
| 首页四个分类 | `contents/site.json` → `categories` |
| 关于我、联系方式文字 | `contents/site.json` → `home` |
| 作品标题、封面、简介、图像、视频 | `contents/projects.json` → `projects` 中的对应项目 |
| 简历正文 | `contents/resume.html` |
| 最新简历 PDF 下载路径 | `contents/site.json` → `resume` |
| 学习笔记的文字、小图、PDF | `contents/notes.json` |
| 页面结构 | `templates/`，已按区域加中文注释 |
| 字体、粉色、间距、字号 | `static/css/portfolio.css`，按 01–10 分区 |
| 菜单、分类、大图、打印 | `static/js/portfolio.js`，按 01–04 分区 |

JSON 内的 `_说明`、`_字段说明` 和媒体的 `_说明` 是编辑注释，不会显示到网站。请保留 JSON 的双引号与逗号，不添加 `//` 注释。

## 更新已有作品

1. 在 `contents/projects.json` 用作品的 `id` 或中文标题找到项目。
2. 修改 `title`、`subtitle`、`summary`、`focus`、`tools` 和 `steps`。
3. 替换 `cover` 为首页封面路径。首页图片比例与焦点在 `home.aspect`、`home.position` 中设置；详情图保留原比例。
4. 在 `media` 中增删图片与视频，数组顺序就是展示顺序。
5. `home.order` 控制连续排列顺序，普通作品不分批、不分页。`home.category_only: true` 代表仅在对应分类中显示；AI 占位项目保留此设置。

首页使用左图右文、左文右图交错排列。标题在图片旁边，文字层级为主标题、副标题、短介绍、项目入口；不显示序号和分类标签。卡片介绍使用紫粉色、中等字重标题与轻字重正文，其他正文保留深色。要调整卡片间距与横线，修改 CSS 第 04 区的 `.work-entry`；封面最高 300px，避免卡片过高。“查看项目”的横线由 `.entry-link .link-label` 的底边框绘制，箭头不加线。

## 作品详情页结构

电脑端左侧主标题、副标题，右侧集中简介、项目说明、工具、制作步骤和文档入口；平板和手机依次上下排列。右侧文字不设固定高度，不截断内容；长文自然撑高顶部，主图跟随其后。段落间距在 CSS 第 05 区的 `.project-description`、`.project-steps`、`.project-sources` 调整。

标题文案对应 `title`、`subtitle`、`summary`；项目说明对应 `focus`、`tools`、`steps`、`source`、`extra`。结构在 `templates/project.html`，顶部只显示一份说明。下面所有媒体按 `media` 数组顺序连续展示，每项独占整行并保持原始比例。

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

## AI 全生产流程的替换范围

三张 AI 生成占位图只绑定 `ai-workflow` 项目。这个项目设置了 `home.category_only: true`，仅在 AI 分类中展示；普通作品列表、顶部人物区和其他项目不使用 AI 占位素材。

替换时按以下顺序操作：

1. 将真实项目图放入 `static/assets/works/`，录屏放入 `static/assets/videos/`。
2. 修改 `ai-workflow` 的 `cover` 和 `media` 路径、尺寸、说明。
3. 替换对应项后将该媒体的 `placeholder` 设为 `false`。
4. 按实际工作补全 `steps`，再修改或移除项目的 `status`、`status_note`。
5. 如需放入首页普通列表，完成真实素材替换后再调整 `home.category_only` 与 `home.order`。

具体文件对应关系见 [AI_PLACEHOLDERS.md](AI_PLACEHOLDERS.md)。

## 生成、检查和提交

```sh
python scripts/build_portfolio.py
python -m http.server 3000 --bind 0.0.0.0
```

本地浏览 `http://localhost:3000`。已具备 Playwright 和 Chromium 的环境可运行：

```sh
python scripts/check_portfolio.py
```

每轮完成后同步 `VERSION`、`CHANGELOG.md` 和 README 的版本，再重新生成 HTML。提交标题采用 `v版本号：本次改动概述`；提交正文写改动与验证结果。生成后的 HTML 也需要一起提交，GitHub Pages 才会显示新内容。
