# 宝塔部署与更新

网站是静态 HTML，可使用宝塔的纯静态站点。网站目录中应直接包含 `index.html`、`projects/`、`static/`，文件夹层级不要多套一层。

## 生成部署包

更新作品、剪辑视频并生成页面后，运行：

```sh
python scripts/build_portfolio.py
python scripts/package_site.py --base-url https://tmt2077.cn --output /path/to/tmt-portfolio.zip
```

部署包同步调整 HTML 和模板中的规范网址及分享图片地址。内容配置、维护文档、源码和分类视频一并保留，方便后续编辑；不包含 Git 历史、Python 缓存或工作区临时文件。

## 上传到网站目录

1. 在宝塔打开对应站点的网站根目录，备份现有站点文件。
2. 上传 ZIP 并解压，使 `index.html` 直接位于根目录。
3. 默认文档使用 `index.html`，确认站点绑定 `tmt2077.cn`。
4. 打开首页和任意项目，确认静态封面、5 秒循环预览及详情视频能播放。

视频目录详见 [VIDEO_CLIPS.md](VIDEO_CLIPS.md)。只更新某个作品视频时，可上传其独立文件夹中的 `preview.mp4`、`detail.mp4` 与 `poster.webp`；修改标题、分类或简介后需要重新生成并上传对应 HTML。
