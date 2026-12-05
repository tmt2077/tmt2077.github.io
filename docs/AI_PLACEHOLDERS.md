# AI 占位素材说明

选题依据为用户上传的 `TWW简历202612.pdf` 中“AIGC 资产从美术制作流程接入的提效路径、技术方案预研与成本对比”等职责。以下图片是本轮生成的展示占位，不是工作成果截图。

| 文件 | 展示用途 | 建议替换素材 |
| --- | --- | --- |
| `static/assets/placeholders/ai-concept.webp` | AI 项目封面、资产概念与流程接入示意 | 实际需求、流程图、输入输出或资产制作截图 |
| `static/assets/placeholders/ai-material.webp` | 材质方案示意 | 实际材质资产、节点、引擎验证图 |
| `static/assets/placeholders/ai-review.webp` | 方案对比示意、待添加视频海报 | 实际方案评估图、对比记录、录屏海报 |

这三张图片仅由 `contents/projects.json` 的 `ai-workflow` 使用。普通作品保留原有 PDF 提取图。

生成方向为粉色／象牙白的园林资产、材质与方案对比示意，不含项目品牌、伪造指标或客户标识。原始生成 PNG 保留在本次工作区的 `generated_images/`；网站加载的是 WebP 副本。

更新资料时，先替换路径与说明，再移除相应占位状态。`scripts/export_media.py` 只导出原有 PDF 作品，不会覆盖这里的 AI 图片。
