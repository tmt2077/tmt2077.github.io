# 字色与底色搭配

本轮以原有作品介绍字色 `#7f1769` 为基准，使用偏冷、近白的粉色背景，降低大面积底色的粉色感。

参考 [Radix Colors 的背景分层建议](https://www.radix-ui.com/colors/docs/palette-composition/understanding-the-scale)：第 1–2 级适合页面与轻量卡片背景。具体背景值核对了 [Radix 官方 Pink 色阶](https://cdn.jsdelivr.net/npm/@radix-ui/colors@3.0.0/pink.css)。网站直接使用颜色变量，无运行时组件依赖。

| 用途 | CSS 变量 | 颜色 |
| --- | --- | --- |
| 作品介绍文字与主色 | `--pink` | `#7f1769` |
| 全站近白冷粉底色 | `--page-surface` | `#fffcfe` |
| 卡片与辅助表面 | `--card-surface` | `#fef7fb` |
| 轻量边线 | `--line` | `#eee0ea` |
| 卡片分隔线 | `--divider` | `#d2b4c9` |
| 图片卡片边框 | `--card-border` | `#ead7e5` |
| 图片卡片浅投影 | `--card-shadow` | `#f8edf4` |

按 sRGB 相对亮度计算，原字色在页面底色上的对比度约为 **9.25:1**，在辅助卡片底色上约为 **8.93:1**。边线与投影采用相近粉紫色相，帮助保留层次。

统一入口为 `static/css/portfolio.css` 第 02 区。顶部通过 `--hero-surface` 引用全站底色；人物透明图仍单独使用 75% 饱和度，不随 CSS 调色改绘原图。
