"""网站静态生成入口。先修改 contents/ 内容，再执行 python scripts/build_portfolio.py。

职责：读取内容 → 调用 templates/ 结构 → 输出 HTML。
这里不存放作品文案。样式在 static/css/portfolio.css，交互在 static/js/portfolio.js。
"""
import html
import json
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]
SITE = json.loads((ROOT / 'contents/site.json').read_text())
PROJECTS = json.loads((ROOT / 'contents/projects.json').read_text())['projects']
NOTES = json.loads((ROOT / 'contents/notes.json').read_text())
VERSION = (ROOT / 'VERSION').read_text().strip()


def esc(value):
    return html.escape(str(value), quote=True)


def asset(path, prefix=''):
    """相对资源路径支持首页和 projects/ 下的页面，不修改外部链接。"""
    if not path or path.startswith(('http://', 'https://', 'mailto:', '#')):
        return esc(path)
    return esc(prefix + path)


def template(template_path, **values):
    return Template((ROOT / 'templates' / template_path).read_text()).substitute(values)


# ── 01 公共区域：导航 / 顶部背景 / 分类 / 页脚 ──────────────────────────
def header(prefix='', active='home'):
    links = []
    for item in SITE['nav']:
        current = ' aria-current="page"' if item['id'] == active else ''
        links.append(f'<a href="{asset(item["href"], prefix)}"{current}>{esc(item["label"])}</a>')
    return template('partials/header.html', prefix=prefix, name=esc(SITE['name']), name_en=esc(SITE['name_en']), links=''.join(links))


def hero(prefix='', full=False):
    source = SITE['hero']
    if full:
        return template('partials/hero.html', saturation=esc(source['saturation']), title=esc(source['title']), subtitle=esc(source['subtitle']), description=esc(source['description']), topic_label=esc(source['topic_label']), topic_text=esc(source['topic_text']), tags=''.join(f'<span>{esc(tag)}</span>' for tag in source['tags']), characters=asset(source['characters'], prefix), characters_width=source['characters_width'], characters_height=source['characters_height'], preview_left=asset(source['previews'][0], prefix), preview_right=asset(source['previews'][1], prefix))
    return f'<div class="hero hero--compact" style="--hero-saturation:{esc(source["saturation"])}" aria-hidden="true"><img class="hero-compact-art" src="{asset(source["characters"], prefix)}" width="{source["characters_width"]}" height="{source["characters_height"]}" alt=""></div>'


def filters(prefix=''):
    links = []
    for item in SITE['categories']:
        active = ' aria-current="true"' if item['id'] == 'all' and not prefix else ''
        special = ' class="category-ai"' if item['id'] == 'ai' else ''
        target = item.get('href', f'index.html#category={item["id"]}')
        links.append(f'<a href="{asset(target, prefix)}" data-filter="{esc(item["id"])}"{special}{active}>{esc(item["label"])}</a>')
    return '<nav class="category-bar" aria-label="作品分类"><div class="category-links">' + ''.join(links) + '</div></nav>'


def footer():
    links = ''.join(f'<a href="{esc(item["href"])}">{esc(item["label"])}</a>' for item in SITE['footer']['links'])
    return f'<footer class="site-footer content-width"><a href="#top">返回顶部 ↑</a><p>{esc(SITE["footer"]["copyright"])}</p><div class="footer-links">{links}</div></footer>'


def document(title, content, prefix='', path='', description=None):
    rendered = template('base.html', title=esc(title), description=esc(description or SITE['home']['about']), author=esc(SITE['full_name']), version=esc(VERSION), prefix=prefix, path=esc(path), content=content)
    return '\n'.join(line.rstrip() for line in rendered.splitlines()) + '\n'


def write(path, title, content, prefix='', description=None):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(document(title, content, prefix, '' if path == 'index.html' else path, description))


# ── 02 首页：紧凑卡片连续排列；AI 占位仍只在对应分类中显示 ──────────────────
def home_entry(project, number):
    info = project['home']
    badge = '<span class="placeholder-badge">AI 占位 · 待替换</span>' if project.get('status') else ''
    cover = f'<a class="entry-media" href="projects/{esc(project["id"])}.html" style="--cover-aspect:{esc(info["aspect"])};--cover-position:{esc(info["position"])}" aria-label="查看{esc(project["title"])}"><img src="{asset(project["cover"])}" width="1200" height="900" alt="{esc(project["title"])}" loading="lazy" decoding="async">{badge}<span class="entry-open" aria-hidden="true">↗</span></a>'
    # 首页文案按参考站层级：标题 → 副标题 → 简短介绍；技术细目留在详情页。
    copy = f'<div class="entry-copy"><div class="entry-topline"><span class="entry-number">{number:02d}</span><span class="entry-category">{esc(project["label"])}</span></div><h3><a href="projects/{esc(project["id"])}.html">{esc(project["title"])}</a></h3><p class="entry-subtitle">{esc(project["subtitle"])}</p><p class="entry-summary">{esc(project["summary"])}</p><a class="text-link entry-link" href="projects/{esc(project["id"])}.html">查看项目 <span aria-hidden="true">↗</span></a></div>'
    cats = ' '.join(project['categories'])
    return f'<article class="work-entry" data-categories="{esc(cats)}" data-category-only="{str(info.get("category_only", False)).lower()}" data-project="{esc(project["id"])}">{cover}{copy}</article>'


ordered = sorted(PROJECTS, key=lambda p: p['home']['order'])
entries = ''.join(home_entry(p, i + 1) for i, p in enumerate(ordered) if not p['home'].get('category_only'))
entries += '<div hidden id="category-storage">' + ''.join(home_entry(p, i + 1) for i, p in enumerate(ordered) if p['home'].get('category_only')) + '</div>'
copy = SITE['home']
home = template('home.html', header=header(), hero=hero(full=True), filters=filters(), entries=entries, footer=footer(), email=esc(SITE['email']), **{key: esc(copy[key]) for key in ['eyebrow', 'about_title', 'about', 'contact_title', 'contact_note']}, portfolio_title=esc(copy['title']))
write('index.html', f'{SITE["name"]} {SITE["name_en"]} · {SITE["role"]}作品集', home)


# ── 03 项目媒体：图片 / 视频 / 待替换占位，均由 media 数组配置 ───────────────
def render_media(item, first=False):
    prefix = '../'
    caption = esc(item['caption'])
    layout = 'media-full' if item.get('layout') == 'full' else 'media-half'
    placeholder = ' media-placeholder' if item.get('placeholder') else ''
    dimensions = f'width="{int(item.get("width", 1600))}" height="{int(item.get("height", 900))}"'
    if item['type'] == 'video':
        if item.get('src') and not item.get('placeholder'):
            poster = f' poster="{asset(item["poster"], prefix)}"' if item.get('poster') else ''
            body = f'<video controls playsinline preload="metadata"{poster} {dimensions} aria-label="{caption}"><source src="{asset(item["src"], prefix)}" type="{esc(item.get("mime", "video/mp4"))}">浏览器不支持视频。<a href="{asset(item["src"], prefix)}">下载视频</a></video>'
        else:
            body = f'<div class="video-placeholder"><img src="{asset(item["poster"], prefix)}" {dimensions} alt="视频占位海报" loading="lazy"><div><span>VIDEO / 待替换</span><p>演示视频待添加</p></div></div>'
    else:
        loading = 'fetchpriority="high"' if first else 'loading="lazy"'
        body = f'<a href="{asset(item["src"], prefix)}" data-lightbox data-caption="{caption}" aria-label="放大：{caption}"><img src="{asset(item["src"], prefix)}" {dimensions} alt="{caption}" {loading} decoding="async"></a>'
        if item.get('placeholder'):
            body += '<span class="media-placeholder-label">AI 生成占位 · 待替换</span>'
    return f'<figure class="project-figure {layout}{placeholder}">{body}<figcaption>{caption}</figcaption></figure>'


LIGHTBOX = '''<dialog class="lightbox" aria-label="作品图片大图浏览"><button type="button" class="lightbox-close" autofocus aria-label="关闭大图">×</button><button type="button" class="lightbox-prev" aria-label="上一张图片">‹</button><figure><img class="lightbox-image" alt=""><figcaption class="lightbox-caption"></figcaption></figure><button type="button" class="lightbox-next" aria-label="下一张图片">›</button><p class="lightbox-count" aria-live="polite"></p></dialog>'''
for i, project in enumerate(PROJECTS):
    tools = ''.join(f'<li>{esc(tool)}</li>' for tool in project['tools'])
    steps = ''.join(f'<section><h3>{esc(title)}</h3><p>{esc(body)}</p></section>' for title, body in project['steps'])
    source = project['source']
    source_link = f'<a class="text-link" href="{asset(source["href"], "../")}" target="_blank" rel="noopener">{esc(source["label"])} ↗</a><p class="source-note">{esc(source["note"])}</p>'
    if project.get('extra'):
        extra = project['extra']
        source_link += f'<a class="text-link" href="{asset(extra["href"], "../")}" target="_blank" rel="noopener">{esc(extra["title"])} ↗</a>'
    status = f'<aside class="project-status"><strong>{esc(project["status"])}</strong><p>{esc(project["status_note"])}</p></aside>' if project.get('status') else ''
    previous = PROJECTS[(i - 1) % len(PROJECTS)]
    following = PROJECTS[(i + 1) % len(PROJECTS)]
    pagination = f'<a href="{previous["id"]}.html">← 上一件作品<span>{esc(previous["title"])}</span></a><a href="../index.html">全部作品</a><a href="{following["id"]}.html">下一件作品 →<span>{esc(following["title"])}</span></a>'
    # AI 占位封面只用于 AI 栏目，不出现在其他作品的推荐缩略图里。
    candidates = PROJECTS[i + 1:] + PROJECTS[:i]
    related_projects = [p for p in candidates if 'ai' not in p['categories']][:2]
    related = ''.join(f'<a href="{p["id"]}.html"><img src="{asset(p["cover"], "../")}" alt="{esc(p["title"])}" width="600" height="450" loading="lazy"><span>{esc(p["title"])} ↗</span></a>' for p in related_projects)
    lead_count = min(project.get('lead_count', 1), len(project['media']))
    lead = ''.join(render_media(item, first=n == 0) for n, item in enumerate(project['media'][:lead_count]))
    content = template('project.html', header=header('../'), hero=hero('../'), project_title=esc(project['title']), subtitle=esc(project['subtitle']), summary=esc(project['summary']), tools=tools, status=status, lead=lead, focus=esc(project['focus']), source=source_link, steps=steps, media=''.join(render_media(item) for item in project['media'][lead_count:]), pagination=pagination, related=related, lightbox=LIGHTBOX, footer=footer())
    write(f'projects/{project["id"]}.html', f'{project["title"]} · {SITE["name"]}', content, '../', project['summary'])


# ── 04 简历：HTML 正文独立保存；最新版 PDF 按原文件提供下载 ─────────────────
profile = {key: esc(SITE[key]) for key in ['name', 'name_en', 'full_name', 'role', 'email', 'location']}
resume = template('resume.html', header=header(active='resume'), hero=hero(), footer=footer(), resume_pdf=asset(SITE['resume']['pdf']), resume_label=esc(SITE['resume']['pdf_label']), resume_body=(ROOT / 'contents/resume.html').read_text(), **profile)
write('cv-contact.html', f'简历 · {SITE["full_name"]}', resume)

# ── 05 联系：通用信息在 site.json，表单字段布局在 contact.html 模板 ───────────
contact_data = SITE['contact']
social = ''.join(f'<a class="text-link" href="{esc(item["href"])}">{esc(item["label"])} ↗</a>' for item in contact_data['social'])
contact = template('contact.html', header=header(active='contact'), hero=hero(), footer=footer(), contact_title=esc(contact_data['title']), contact_intro=esc(contact_data['intro']), social=social, **{key: value for key, value in profile.items() if key != 'location'})
write('contact.html', f'联系 · {SITE["name"]}', contact)

# ── 06 学习笔记：缩略图、文案、PDF 链接集中在 notes.json ────────────────────
notes_items = []
for item in NOTES['items']:
    notes_items.append(f'<article class="note-entry"><a class="note-image" href="{asset(item["href"])}" target="_blank" rel="noopener"><img src="{asset(item["image"])}" width="800" height="500" alt="{esc(item["title"])}预览" loading="lazy"></a><div><p class="eyebrow">{esc(item["label"])}</p><h2>{esc(item["title"])}</h2><p>{esc(item["summary"])}</p><a class="text-link" href="{asset(item["href"])}" target="_blank" rel="noopener">阅读文档 · PDF ↗</a></div></article>')
notes = template('notes.html', header=header(active='notes'), hero=hero(), footer=footer(), notes_title=esc(NOTES['title']), notes_intro=esc(NOTES['intro']), notes=''.join(notes_items))
write('notes.html', f'{NOTES["title"]} · {SITE["name"]}', notes)
print(f'v{VERSION}: generated homepage, {len(PROJECTS)} projects, resume, contact and notes.')
