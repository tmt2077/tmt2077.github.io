"""Regenerate the static GitHub Pages site with Python's standard library.

Edit contents/projects.json and contents/resume.html, then run this script.
No client-side Markdown parser, framework, CDN, or build service is required.
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = json.loads((ROOT / 'contents/projects.json').read_text())
MEDIA = json.loads((ROOT / 'contents/media.json').read_text())
VERSION = (ROOT / 'VERSION').read_text().strip()
CATEGORIES = [
    ('all', '全部作品'), ('environment', '场景渲染'), ('water', '水体材质'),
    ('procedural', '程序化工具'), ('shaders', 'Shader 实验'),
    ('stylized', '风格化材质'), ('vfx', '实时特效'), ('interactive', '交互开发'),
]
MEMBERS = {
    'ink-world': ['environment', 'stylized'], 'temple': ['environment'],
    'lake-water': ['water', 'shaders'], 'interactive-grass': ['procedural', 'interactive'],
    'weather-system': ['environment', 'shaders'], 'shader-lab': ['shaders', 'vfx'],
    'city-night': ['environment', 'procedural'], 'ink-materials': ['shaders', 'stylized'],
    'niagara-vfx': ['vfx', 'stylized'], 'first-person-ui': ['interactive'],
}


def esc(value):
    return html.escape(str(value), quote=True)


def header(prefix='', active='home', categories=False):
    links = [('home', '首页', 'index.html'), ('resume', '简历', 'cv-contact.html'),
             ('contact', '联系', 'contact.html'), ('notes', '学习笔记', 'notes.html'),
             ('github', 'GitHub', 'https://github.com/tmt2077')]
    nav = ''.join(f'<a href="{prefix + url if key != "github" else url}"'
                  f'{" aria-current=\"page\"" if key == active else ""}>{label}</a>'
                  for key, label, url in links)
    filters = ''
    if categories:
        items = ''.join(f'<a href="{prefix}index.html#category={key}" data-filter="{key}"'
                        f'{" aria-current=\"true\"" if key == "all" and not prefix else ""}>{label}</a>'
                        for key, label in CATEGORIES)
        filters = f'<nav class="category-bar" aria-label="作品分类"><div class="category-links">{items}</div></nav>'
    return f'''<a class="skip-link" href="#main">跳至主要内容</a>
<header class="site-header" id="top">
  <a class="site-logo" href="{prefix}index.html" aria-label="坨媽头 tmt，返回首页"><img src="{prefix}static/assets/img/avatar.webp" width="80" height="80" alt="坨媽头的头像"></a>
  <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="site-menu">菜单 <span aria-hidden="true">☰</span></button>
  <nav class="site-nav" id="site-menu" aria-label="主导航">{nav}</nav>
</header>{filters}'''


def footer(prefix=''):
    return f'''<footer class="site-footer">
  <a href="#top">返回顶部 ↑</a><p>© tmt 2025–2028. All rights reserved.</p>
  <div class="footer-links"><a href="https://github.com/tmt2077">GitHub</a>
  <a href="https://beian.miit.gov.cn/" rel="noreferrer" target="_blank">渝ICP备2025070995号</a>
  <a href="https://www.beian.gov.cn/portal/registerSystemInfo?recordcode=50022702001185" rel="noreferrer" target="_blank"><img src="{prefix}static/assets/img/gongan.png" width="14" height="14" alt="">渝公网安备50022702001185号</a></div>
</footer>'''


def document(title, content, prefix='', path='', description='谭雯文（坨媽头 tmt）的渲染与技术美术作品集。UE5 材质、Unity Shader、Houdini 程序化工具与实时特效。'):
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{esc(description)}">
  <meta name="author" content="谭雯文 · tmt">
  <meta name="version" content="{VERSION}">
  <meta name="theme-color" content="#303030">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:image" content="https://tmt2077.github.io/static/assets/works/temple-wide.webp">
  <link rel="canonical" href="https://tmt2077.github.io/{path}">
  <link rel="icon" href="{prefix}static/assets/favicon.ico">
  <link rel="stylesheet" href="{prefix}static/css/portfolio.css">
  <script src="{prefix}static/js/portfolio.js" defer></script>
  <title>{esc(title)}</title>
</head>
<body>{content}</body>
</html>
'''


def card(project):
    cover = project['images'][0]['name']
    cats = ' '.join(MEMBERS[project['id']])
    return f'''<a class="work-card" href="projects/{project['id']}.html" data-categories="{cats}" style="--aspect:1" aria-label="{esc(project['title'])}：{esc(project['focus'])}">
  <img src="static/assets/works/{cover}-thumb.webp" width="{MEDIA[cover]['width']}" height="{MEDIA[cover]['height']}" alt="{esc(project['title'])}" loading="lazy" decoding="async">
  <span class="work-caption"><span class="work-label">{esc(project['label'])}</span><strong>{esc(project['title'])}</strong><span class="work-subtitle">{esc(project['subtitle'])}</span></span>
</a>'''


featured = '''<a class="work-card work-card--featured" href="static/assets/portfolio.pdf" data-categories="featured" style="--aspect:1.777777778" aria-label="查看完整技术美术作品集 PDF" target="_blank" rel="noopener">
  <img src="static/assets/works/temple-boat.webp" width="1126" height="594" alt="完整技术美术作品集：神庙花园" fetchpriority="high" decoding="async">
  <span class="work-caption"><span class="work-label">PORTFOLIO · PDF</span><strong>技术美术作品集</strong><span class="work-subtitle">查看完整作品集 ↗</span></span>
</a>'''

cards = [featured] + [card(p) for p in PROJECTS]
rows = ['<div class="gallery-row">' + ''.join(cards[:4]) + '</div>']
for i in range(4, len(cards), 5):
    row = cards[i:i + 5]
    spacer = f'<span class="gallery-spacer" style="flex-grow:{5 - len(row)}" aria-hidden="true"></span>' if len(row) < 5 else ''
    rows.append('<div class="gallery-row">' + ''.join(row) + spacer + '</div>')
home = header(categories=True) + f'''<main class="gallery-shell" id="main">
  <h1 class="sr-only">坨媽头 tmt · 渲染与技术美术作品集</h1>
  <p class="sr-only" role="status" id="filter-status" aria-live="polite">全部作品</p>
  <div class="gallery" id="portfolio">{''.join(rows)}</div>
  <noscript><p class="noscript-note">当前展示全部作品。点击封面查看项目详情。</p></noscript>
</main>''' + footer()
(ROOT / 'index.html').write_text(document('坨媽头 tmt · 渲染 / 技术美术作品集', home))

project_dir = ROOT / 'projects'
project_dir.mkdir(exist_ok=True)
for index, project in enumerate(PROJECTS):
    pictures = []
    for n, picture in enumerate(project['images']):
        name = picture['name']
        dim = MEDIA[name]
        loading = 'fetchpriority="high"' if n == 0 else 'loading="lazy"'
        pictures.append(f'''<figure><a href="../static/assets/works/{name}.webp" data-lightbox data-caption="{esc(picture['caption'])}" aria-label="放大：{esc(picture['caption'])}"><img src="../static/assets/works/{name}.webp" width="{dim['width']}" height="{dim['height']}" alt="{esc(picture['caption'])}" {loading} decoding="async"></a><figcaption>{esc(picture['caption'])}</figcaption></figure>''')
    steps = ''.join(f'<section><h2>{esc(title)}</h2><p>{esc(body)}</p></section>' for title, body in project['steps'])
    tools = ''.join(f'<li>{esc(tool)}</li>' for tool in project['tools'])
    extra = project.get('extra')
    extra_link = f'<a class="text-link" href="../{extra["href"]}" target="_blank" rel="noopener">{esc(extra["title"])} ↗</a>' if extra else ''
    previous = PROJECTS[(index - 1) % len(PROJECTS)]
    following = PROJECTS[(index + 1) % len(PROJECTS)]
    related = ''.join(f'<a href="{p["id"]}.html"><img src="../static/assets/works/{p["images"][0]["name"]}-thumb.webp" alt="{esc(p["title"])}" width="240" height="240" loading="lazy"><span>{esc(p["title"])}</span></a>' for p in [PROJECTS[(index + k) % len(PROJECTS)] for k in range(1, 5)])
    content = header('../', categories=True) + f'''<main class="project-page page-width" id="main">
  <h1 class="project-title">{esc(project['title'])}</h1>
  <div class="project-layout">
    <div class="project-media">{''.join(pictures)}</div>
    <aside class="project-info"><p class="eyebrow">{esc(project['subtitle'])}</p><h2>{esc(project['title'])}</h2><p>{esc(project['summary'])}</p><ul class="tool-list">{tools}</ul><p class="project-focus">{esc(project['focus'])}</p>{steps}
    <div class="project-source"><a class="text-link" href="../static/assets/portfolio.pdf#page={project['page']}" target="_blank" rel="noopener">查看作品集原文 ↗</a><p>作品集第 {project['pages']} 页</p>{extra_link}</div></aside>
  </div>
  <nav class="project-pagination" aria-label="相邻作品"><a href="{previous['id']}.html">← 上一件作品<span>{esc(previous['title'])}</span></a><a href="../index.html">全部作品</a><a href="{following['id']}.html">下一件作品 →<span>{esc(following['title'])}</span></a></nav>
  <section class="related"><h2>更多作品</h2><div class="related-grid">{related}</div></section>
</main>
<dialog class="lightbox" aria-label="作品图片大图浏览"><button type="button" class="lightbox-close" autofocus aria-label="关闭大图">×</button><button type="button" class="lightbox-prev" aria-label="上一张图片">‹</button><figure><img class="lightbox-image" alt=""><figcaption class="lightbox-caption"></figcaption></figure><button type="button" class="lightbox-next" aria-label="下一张图片">›</button><p class="lightbox-count" aria-live="polite"></p></dialog>''' + footer('../')
    (project_dir / f'{project["id"]}.html').write_text(document(f'{project["title"]} · tmt 技术美术', content, '../', f'projects/{project["id"]}.html', project['summary']))

resume_source = ROOT / 'contents/resume.html'
if not resume_source.exists():
    # Preserve the existing resume verbatim as the editable content source.
    old = (ROOT / 'cv-contact.html').read_text()
    resume_source.write_text(old[old.index('<h2>个人信息</h2>'):old.index('</body>')].strip() + '\n')
resume = header(active='resume') + f'''<main class="page-width resume-page" id="main">
  <aside class="profile"><img src="static/assets/img/avatar.webp" width="160" height="160" alt="坨媽头的头像"><h1>谭雯文</h1><p>坨媽头 · tmt</p><p class="profile-role">渲染 / 技术美术</p><p>广东深圳</p><a class="text-link" href="mailto:1613552846@qq.com">1613552846@qq.com</a><a class="text-link" href="static/assets/portfolio.pdf" target="_blank" rel="noopener">查看完整作品集 ↗</a><button class="print-button" type="button">打印 / 保存简历 PDF</button></aside>
  <article class="resume-body">{resume_source.read_text()}</article>
</main>''' + footer()
(ROOT / 'cv-contact.html').write_text(document('简历 · 谭雯文 / 技术美术', resume, path='cv-contact.html'))

contact = header(active='contact') + '''<main class="page-width contact-page" id="main">
  <aside class="profile"><img src="static/assets/img/avatar.webp" width="160" height="160" alt="坨媽头的头像"><h1>坨媽头 · tmt</h1><p>谭雯文 · 渲染 / 技术美术</p><a class="text-link" href="mailto:1613552846@qq.com">1613552846@qq.com</a></aside>
  <section class="contact-content"><h2>联系我</h2><p>欢迎交流渲染、材质与程序化美术，也欢迎联系我讨论工作机会。</p><p>直接发送邮件至 <a class="text-link" href="mailto:1613552846@qq.com">1613552846@qq.com</a>，或填写下方内容。</p>
    <form class="contact-form"><label for="contact-email">你的邮箱 <span>（必填）</span></label><input id="contact-email" name="email" type="email" autocomplete="email" required maxlength="254"><label for="contact-name">姓名 <span>（必填）</span></label><input id="contact-name" name="name" autocomplete="name" required maxlength="100"><label for="contact-message">留言 <span>（必填）</span></label><textarea id="contact-message" name="message" rows="8" required maxlength="5000"></textarea><button class="primary-button" type="submit">通过邮件发送</button><p class="form-note">点击后打开你的邮件客户端，由你确认发送。</p><noscript><p>请使用上方邮箱链接发送邮件。</p></noscript></form>
    <section class="social-links"><h2>也可以在这里找到我</h2><a class="text-link" href="https://github.com/tmt2077">GitHub ↗</a><a class="text-link" href="https://www.zhihu.com/people/xiao-wen-zi-ha-ha-45">知乎 ↗</a></section>
  </section>
</main>''' + footer()
(ROOT / 'contact.html').write_text(document('联系 · 坨媽头 tmt', contact, path='contact.html'))

notes = header(active='notes') + '''<main class="page-width notes-page" id="main"><h1>学习笔记</h1>
  <div class="notes-list"><article><h2>水体材质解析</h2><p>水体模块的学习记录，包含法线、焦散、泡沫、菲涅尔和距离场交互。</p><a class="text-link" href="static/assets/learningwatermat.pdf" target="_blank" rel="noopener">阅读笔记 · PDF ↗</a></article>
  <article><h2>游戏场景设计与开发</h2><p>游戏场景设计与开发的读书笔记，整理渲染、光照和场景优化等学习内容。</p><a class="text-link" href="static/assets/learningmay.pdf" target="_blank" rel="noopener">阅读笔记 · PDF ↗</a></article>
  <article><h2>视觉与 UI 设计</h2><p>个人视觉设计作品存档。</p><a class="text-link" href="static/assets/UI.pdf" target="_blank" rel="noopener">查看设计作品 · PDF ↗</a></article></div>
</main>''' + footer()
(ROOT / 'notes.html').write_text(document('学习笔记 · 坨媽头 tmt', notes, path='notes.html'))
print(f'Built homepage, {len(PROJECTS)} project pages, resume, contact and notes.')
