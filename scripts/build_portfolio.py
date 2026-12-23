"""网站静态生成入口。先修改 contents/ 内容，再执行 python scripts/build_portfolio.py。

职责：读取内容 → 调用 templates/ 结构 → 输出 HTML。
这里不存放作品文案。样式在 static/css/portfolio.css，交互在 static/js/portfolio.js。
"""
import html
import json
from pathlib import Path
from string import Template
from urllib.parse import urlencode

from comparison import comparison, gallery, pairs
from orbit import orbit
from project_data import load_projects, project_order

ROOT = Path(__file__).resolve().parents[1]
SITE = json.loads((ROOT / 'contents/site.json').read_text())
PROJECTS = load_projects()
NOTES = json.loads((ROOT / 'contents/notes.json').read_text())
VERSION = (ROOT / 'VERSION').read_text().strip()


def esc(value):
    return html.escape(str(value), quote=True)


def arrow_text(value):
    """文字与箭头分开渲染，仅文字保留下划线。"""
    return f'<span class="link-label">{esc(value)}</span><span class="link-arrow" aria-hidden="true">↗</span>'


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
        return template('partials/hero.html', saturation=esc(source['saturation']), title=esc(source['title']), subtitle=esc(source['subtitle']), characters=asset(source['characters'], prefix), characters_width=source['characters_width'], characters_height=source['characters_height'])
    return f'<div class="hero hero--compact" style="--hero-saturation:{esc(source["saturation"])}" aria-hidden="true"><img class="hero-compact-art" src="{asset(source["characters"], prefix)}" width="{source["characters_width"]}" height="{source["characters_height"]}" alt=""></div>'


def filters(prefix=''):
    links = []
    # 隐藏作品后，不保留通往该详情页的分类直链。
    hidden_links = {f'projects/{p["id"]}.html' for p in PROJECTS if p['home'].get('hidden')}
    for item in SITE['categories']:
        if item.get('href') in hidden_links:
            if not any(item['id'] in p['categories'] for p in ordered):
                continue
            item = {'id': item['id'], 'label': item['label']}
        active = ' aria-current="true"' if item['id'] == 'all' and not prefix else ''
        special = ' class="category-ai"' if item['id'] == 'ai' else ''
        target = item.get('href', f'index.html#category={item["id"]}')
        links.append(f'<a href="{asset(target, prefix)}" data-filter="{esc(item["id"])}"{special}{active}>{esc(item["label"])}</a>')
    return '<nav class="category-bar" aria-label="作品分类"><div class="category-links">' + ''.join(links) + '</div></nav>'


def footer():
    links = ''.join(f'<a href="{esc(item["href"])}">{esc(item["label"])}</a>' for item in SITE['footer']['links'])
    return f'<footer class="site-footer content-width"><a href="#top">返回顶部 ↑</a><p>{esc(SITE["footer"]["copyright"])}</p><div class="footer-links">{links}</div></footer>'


def document(title, content, prefix='', path='', description=None, comparison_cover=None):
    page_assets = ''
    if comparison_cover:
        page_assets = (f'\n  <link rel="stylesheet" href="{prefix}static/css/comparison.css?v={esc(VERSION)}">'
                       f'\n  <script src="{prefix}static/js/comparison.js?v={esc(VERSION)}" defer></script>')
    if 'data-orbit-viewer' in content:
        from hashlib import sha256
        orbit_rev = sha256(b''.join((ROOT / path).read_bytes().replace(b'\r\n', b'\n') for path in ('static/js/orbit.js', 'static/css/orbit.css'))).hexdigest()[:12]
        page_assets += (f'\n  <link rel="stylesheet" href="{prefix}static/css/orbit.css?v={orbit_rev}">'
                        f'\n  <script src="{prefix}static/js/orbit.js?v={orbit_rev}" defer></script>')
    rendered = template('base.html', page_assets=page_assets, share_image=esc(comparison_cover or 'static/assets/works/temple-wide.webp'), title=esc(title), description=esc(description or SITE['home']['about']), author=esc(SITE['full_name']), version=esc(VERSION), prefix=prefix, path=esc(path), content=content)
    return '\n'.join(line.rstrip() for line in rendered.splitlines()) + '\n'


def write(path, title, content, prefix='', description=None, comparison_cover=None):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(document(title, content, prefix, '' if path == 'index.html' else path, description, comparison_cover))


# ── 02 首页：紧凑卡片连续排列；仅分类的作品通过筛选显示 ──────────────────
def media_query(project):
    """单个项目替换同名图片时，同时刷新封面、对比图和图集缓存。"""
    revision = project.get('media_revision')
    return '?' + urlencode({'v': revision}) if revision else ''


def home_entry(project):
    info = project['home']
    card_title = esc(info.get('title') or project['title'])
    badge = '<span class="placeholder-badge">AI 占位 · 待替换</span>' if project.get('status') else ''
    # 静态封面始终保留在视频下方；视频成功播放后再显示，失败或无 JS 时仍可浏览。
    query = media_query(info) or media_query(project)
    preview = info.get('preview')
    video = ''
    if preview:
        fit = preview.get('fit', 'contain')
        if fit not in ('contain', 'cover'):
            raise ValueError(f'无效的预览 fit: {project["id"]}')
        video = f'<video class="entry-video" data-preview-src="{asset(preview["src"])}{query}" data-duration="{esc(preview["duration"])}" style="--preview-fit:{fit}" width="960" height="540" muted loop playsinline preload="none" disablepictureinpicture tabindex="-1" aria-hidden="true"></video>'
    image_fit = info.get('image_fit', 'cover')
    if image_fit not in ('contain', 'cover'):
        raise ValueError(f'无效的封面 image_fit: {project["id"]}')
    media_class = 'entry-media'
    visual = f'<img src="{asset(project["cover"])}{query}" width="1200" height="900" alt="{card_title}" loading="lazy" decoding="async">{video}'
    if info.get('collage'):
        media_class += ' entry-media--collage'
        visual = ''.join(f'<img class="entry-collage-image" src="{asset(item["src"])}" width="{int(item["width"])}" height="{int(item["height"])}" alt="{esc(item["alt"])}" style="object-position:{esc(item.get("position", "center"))}" loading="lazy" decoding="async">' for item in info['collage'])
    detail_url = f'projects/{esc(project["id"])}.html'
    main_url = asset(project['source']['href']) if info.get('play') else detail_url
    primary_label = '进入试玩' if info.get('play') else '查看项目'
    cover = f'<a class="{media_class}" href="{main_url}" style="--cover-aspect:{esc(info["aspect"])};--cover-position:{esc(info["position"])};--cover-fit:{image_fit}" aria-label="{primary_label} · {card_title}">{visual}{badge}</a>'
    # 首页文字层级：标题 → 副标题 → 简短介绍；技术细目留在详情页。
    summary = f'<p class="entry-summary">{esc(info.get("summary", project["summary"]))}</p>'
    process_link = f'<a class="text-link process-link" href="{detail_url}">查看流程</a>' if info.get('play') else ''
    copy = f'<div class="entry-copy"><h3><a href="{main_url}">{card_title}</a></h3><p class="entry-subtitle">{esc(project["subtitle"])}</p>{summary}<a class="text-link entry-link arrow-link" href="{main_url}">{arrow_text(primary_label)}</a>{process_link}</div>'
    cats = ' '.join(project['categories'])
    return f'<article class="work-entry" data-categories="{esc(cats)}" data-category-only="{str(info.get("category_only", False)).lower()}" data-project="{esc(project["id"])}">{cover}{copy}</article>'


# 置顶作品优先，其次是有 5 秒预览的作品，同组内再按 home.order 排列；分类与详情导航复用该顺序。
ordered = [p for p in sorted(PROJECTS, key=project_order) if not p['home'].get('hidden')]
entries = ''.join(home_entry(p) for p in ordered if not p['home'].get('category_only'))
entries += '<div hidden id="category-storage">' + ''.join(home_entry(p) for p in ordered if p['home'].get('category_only')) + '</div>'
copy = SITE['home']
home = template('home.html', header=header(), hero=hero(full=True), filters=filters(), entries=entries, footer=footer(), email=esc(SITE['email']), **{key: esc(copy[key]) for key in ['eyebrow', 'about_title', 'about', 'contact_title', 'contact_note']}, portfolio_title=esc(copy['title']))
write('index.html', f'{SITE["name"]} {SITE["name_en"]} · {SITE["role"]}作品集', home)


# ── 03 项目媒体：图片 / 视频 / 待替换占位，均由 media 数组配置 ───────────────
def render_media(item, first=False, query=''):
    if item['type'] == 'comparison':
        return comparison(item, first, query)
    if item['type'] == 'gallery':
        return gallery(item, query)
    if item['type'] == 'pairs':
        return pairs(item)
    prefix = '../'
    caption = esc(item['caption'])
    # 详情媒体统一整行，含视频占位；旧内容中的 half 配置也不会产生并排。
    layout = 'media-full'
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


def project_media(project):
    """工具集按分区排列视频或截图；普通项目继续按 media 数组排列。"""
    sections = project.get('media_sections')
    if not sections:
        query = media_query(project)
        panels = []
        for n, item in enumerate(project['media']):
            if item['type'] == 'orbit':
                if not n or not project['media'][n - 1].get('quads'):
                    raise ValueError('3D 展示需紧跟四边面线框')
                panels.append(orbit(dict(item, geometry=project['media'][n - 1]), query))
            else:
                panels.append(render_media(item, first=n == 0, query=query))
        return ''.join(panels)
    rendered = []
    for section in sections:
        items = [item for item in project['media'] if item.get('section') == section['id']]
        figures = ''.join(render_media(item) for item in items)
        rendered.append(f'<section class="project-media-section" id="{esc(section["id"])}"><h2>{esc(section["title"])}</h2><p>{esc(section["summary"])}</p><div class="media-grid">{figures}</div></section>')
    return ''.join(rendered)


LIGHTBOX = '''<dialog class="lightbox" aria-label="作品图片大图浏览"><button type="button" class="lightbox-close" autofocus aria-label="关闭大图">×</button><button type="button" class="lightbox-prev" aria-label="上一张图片">‹</button><figure><img class="lightbox-image" alt=""><figcaption class="lightbox-caption"></figcaption></figure><button type="button" class="lightbox-next" aria-label="下一张图片">›</button><p class="lightbox-count" aria-live="polite"></p></dialog>'''
BROWSABLE = ordered
for project in PROJECTS:
    focus = f'<p class="project-focus">{esc(project["focus"])}</p>' if project.get('focus') else ''
    tools = ''
    if project.get('show_tools', True) and project.get('tools'):
        items = ''.join(f'<li>{esc(tool)}</li>' for tool in project['tools'])
        tools = f'<ul class="tool-list">{items}</ul>'
    steps = ''.join(f'<section><h3>{esc(title)}</h3><p>{esc(body)}</p></section>' for title, body in project.get('steps', []))
    source_link = ''
    if source := project.get('source'):
        source_link = f'<a class="text-link arrow-link" href="{asset(source["href"], "../")}" target="_blank" rel="noopener">{arrow_text(source["label"])}</a><p class="source-note">{esc(source["note"])}</p>'
    if project.get('extra'):
        extra = project['extra']
        source_link += f'<a class="text-link arrow-link" href="{asset(extra["href"], "../")}" target="_blank" rel="noopener">{arrow_text(extra["title"])}</a>'
    if project.get('extra_video_source'):
        original = project['extra_video_source']
        source_link += f'<a class="text-link arrow-link" href="{asset(original["href"], "../")}" target="_blank" rel="noopener">{arrow_text(original["label"])}</a>'
    status = f'<aside class="project-status"><strong>{esc(project["status"])}</strong><p>{esc(project["status_note"])}</p></aside>' if project.get('status') else ''
    # 底部只显示切换文字，不显示相邻作品名称或推荐封面。
    if project['home'].get('hidden'):
        pagination = '<a href="../index.html">全部作品</a>'
    else:
        current = BROWSABLE.index(project)
        previous = BROWSABLE[(current - 1) % len(BROWSABLE)]
        following = BROWSABLE[(current + 1) % len(BROWSABLE)]
        pagination = f'<a href="{previous["id"]}.html" rel="prev">← 上一件作品</a><a href="../index.html">全部作品</a><a href="{following["id"]}.html" rel="next">下一件作品 →</a>'
    # 项目说明集中在顶部，全部媒体在其下连续展示，第一项图片优先加载。
    media = project_media(project)
    comparison_cover = project['cover'] + media_query(project) if any(item['type'] in ('comparison', 'pairs', 'gallery') for item in project['media']) else None
    if project.get('focus') or steps or source_link:
        description = template('partials/description.html', focus=focus, tools=tools, steps=steps, source=source_link).strip()
    else:
        description = tools
    content = template('project.html', header=header('../'), project_id=esc(project['id']), project_title=esc(project['title']), subtitle=esc(project['subtitle']), summary=esc(project['summary']), status=status, description=description, media=media, pagination=pagination, lightbox=LIGHTBOX, footer=footer())
    write(f'projects/{project["id"]}.html', f'{project["title"]} · {SITE["name"]}', content, '../', project['summary'], comparison_cover)


# ── 04 简历：HTML 正文独立保存；最新版 PDF 按原文件提供下载 ─────────────────
profile = {key: esc(SITE[key]) for key in ['name', 'name_en', 'full_name', 'role', 'email', 'location']}
resume = template('resume.html', header=header(active='resume'), hero=hero(), footer=footer(), resume_pdf=asset(SITE['resume']['pdf']), resume_label=esc(SITE['resume']['pdf_label']), resume_body=(ROOT / 'contents/resume.html').read_text(), **profile)
write('cv-contact.html', f'简历 · {SITE["full_name"]}', resume)

# ── 05 联系：只展示邮箱和社交链接，不包含留言表单或发送逻辑 ──────────────────
contact_data = SITE['contact']
rows = [f'<div><dt>邮箱</dt><dd><a class="text-link" href="mailto:{esc(SITE["email"])}">{esc(SITE["email"])}</a></dd></div>']
for item in contact_data['social']:
    value = item['href'].removeprefix('https://').removeprefix('http://')
    rows.append(f'<div><dt>{esc(item["label"])}</dt><dd><a class="text-link arrow-link" href="{esc(item["href"])}">{arrow_text(value)}</a></dd></div>')
contact = template('contact.html', header=header(active='contact'), hero=hero(), footer=footer(), contact_title=esc(contact_data['title']), contact_rows=''.join(rows), **{key: value for key, value in profile.items() if key != 'location'})
write('contact.html', f'联系 · {SITE["name"]}', contact)

# ── 06 学习笔记：缩略图、文案、PDF 链接集中在 notes.json ────────────────────
notes_items = []
for item in NOTES['items']:
    notes_items.append(f'<article class="note-entry"><a class="note-image" href="{asset(item["href"])}" target="_blank" rel="noopener"><img src="{asset(item["image"])}" width="800" height="500" alt="{esc(item["title"])}预览" loading="lazy"></a><div><p class="eyebrow">{esc(item["label"])}</p><h2>{esc(item["title"])}</h2><p>{esc(item["summary"])}</p><a class="text-link arrow-link" href="{asset(item["href"])}" target="_blank" rel="noopener">{arrow_text("阅读文档 · PDF")}</a></div></article>')
notes = template('notes.html', header=header(active='notes'), hero=hero(), footer=footer(), notes_title=esc(NOTES['title']), notes_intro=esc(NOTES['intro']), notes=''.join(notes_items))
write('notes.html', f'{NOTES["title"]} · {SITE["name"]}', notes)
print(f'v{VERSION}: generated homepage, {len(PROJECTS)} projects, resume, contact and notes.')
