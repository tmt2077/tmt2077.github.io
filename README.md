# 坨媽头 tmt · 渲染 / 技术美术作品集

[访问网站](https://tmt2077.github.io/) · 当前版本：**v1.0.0** · [迭代记录](CHANGELOG.md)

![桌面作品墙](screenshot_full.png)

首页按照 [指定 ArtStation 参考站](https://sprwtv.artstation.com/) 和用户提供的桌面截图实现：深灰导航、整行分类、窄间距图片墙、首张加宽封面、悬停标题。背景与头像使用原网站素材，作品图片来自已有的个人作品集 PDF。

## 修改内容

- `contents/projects.json`：项目标题、分类信息、技术说明、原文页码及图片来源。
- `contents/resume.html`：简历正文，首次改版从既有简历保留。
- `contents/media.json`：导出的图片尺寸及 PDF 页码、图像编号。
- `scripts/build_portfolio.py` 中的 `CATEGORIES` 和 `MEMBERS`：分类名称与项目归属。
- `static/css/portfolio.css`、`static/js/portfolio.js`：页面样式与交互。

编辑后使用 Python 3.12 或更高版本重新生成：

```sh
python scripts/build_portfolio.py
python -m http.server 3000 --bind 0.0.0.0
```

打开 `http://localhost:3000`。生成后的 HTML 已提交到仓库，GitHub Pages 直接提供文件，不需要构建服务或 Node.js 依赖。

## 图片来源

`static/assets/works/` 的 34 张项目图片均从 `static/assets/portfolio.pdf` 的作品展示区域导出。第 4 页的两张场景参考图没有导出。首页完整作品集封面使用同一 PDF 第 2 页的神庙作品图。

原始 `photo.png` 和 `background.jpeg` 保留；网页加载它们的 WebP 副本。缩略图在首页按参考站比例裁切，详情页保留原比例，点击可查看大图。

需要重新提取图片时，在具备 PyMuPDF 与 Pillow 的环境中运行：

```sh
python scripts/export_media.py
python scripts/build_portfolio.py
```

## 验证与提交

在已安装 Playwright 及 Chromium 的环境中，先启动本地服务，再运行：

```sh
python scripts/check_portfolio.py
```

每轮完成后同步 `VERSION`、`CHANGELOG.md` 及本文件版本号，再重新生成 HTML。提交信息包含版本和改动内容，例如：

```text
v1.0.0：首页复刻 ArtStation 作品墙，接入个人作品与项目详情
```

联系页的表单通过 `mailto:` 打开访客的邮件客户端，需要访客确认发送。网站不包含收集或转发留言的服务器。

## License

[MIT](LICENSE)
