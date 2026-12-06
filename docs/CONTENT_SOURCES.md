# 作品内容与素材来源

文字、截图与图表依据用户上传的《作品集202608.pdf》，原文档保存在 `static/assets/portfolio-202608.pdf`。视频来自《2025作品集.mp4》，时间段见 [VIDEO_CLIPS.md](VIDEO_CLIPS.md)。

| 首页项目 | 资料页码或视频来源 | 对应内容 |
| --- | --- | --- |
| 资源清理与资产规范 | PDF 2–4 页 | 资产规范、LookDev、资源清理、母材质归并、验收流程 |
| 场景材质系统 | PDF 12–13 页 | 主材质、材质实例、CPD、多层混合、纹理数组与复杂度控制 |
| 场景美术工具集 | PDF 6–10 页及草地演示视频 | 五个工具分区，视频与截图独立配置 |

## 工具集分区

| 分区 ID | 内容 | 当前媒体 | 后续视频建议目录 |
| --- | --- | --- | --- |
| `interactive-grass` | 交互草地生成工具 | 原视频完整相关片段 | `static/assets/videos/tools/interactive-grass/` |
| `water-landscape-baking` | Water 地形烘焙工具 | PDF 第 7 页截图 | `static/assets/videos/tools/water-landscape-baking/` |
| `texture-pixel-editor` | 材质实例贴图编辑工具 | PDF 第 8 页截图 | `static/assets/videos/tools/texture-pixel-editor/` |
| `material-texture-baking` | 贴图合并与材质烘焙 | PDF 第 9 页截图 | `static/assets/videos/tools/material-texture-baking/` |
| `texture-channel-tools` | 贴图通道与纹理数组工具 | PDF 第 10 页截图 | `static/assets/videos/tools/texture-channel-tools/` |

工具集内容集中在 `contents/projects.json` → `scene-art-tools`。`media_sections` 控制排列，`media[].section` 关联媒体。首页采用五张截图的局部竖图从左到右并排，草地完整视频在详情中播放。

## 更新 PDF 图像

原文档的图像提取位置在 `contents/document-media.json`，`topic` 对应项目或工具分区。更新后运行：

```sh
python scripts/export_document_media.py --source /path/to/作品集202608.pdf
python scripts/build_portfolio.py
```

导出依赖 PyMuPDF 与 Pillow，按原始图像或页面指定区域生成 WebP。来源图表保留在详情中，首页摘要只描述功能与流程。
