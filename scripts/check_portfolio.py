"""网站集成检查。先启动 python -m http.server 3000。
检查内容资源、首页分类、交错布局、AI 素材边界、媒体浏览、手机和打印。
环境需已安装 Playwright 与 Chromium；本脚本不会发送邮件。
"""
import json
import os
import shutil
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlencode, urlsplit

from playwright.sync_api import expect, sync_playwright

from project_data import load_projects, project_order

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get('PORTFOLIO_URL', 'http://127.0.0.1:3000').rstrip('/')
CHROMIUM = os.environ.get('CHROMIUM_PATH') or shutil.which('chromium')
PROJECTS = load_projects()
ACTIVE_PROJECTS = sorted([p for p in PROJECTS if not p['home'].get('hidden')], key=project_order)
NORMAL_PROJECTS = [p for p in ACTIVE_PROJECTS if not p['home'].get('category_only')]
HIDDEN_IDS = {p['id'] for p in PROJECTS if p['home'].get('hidden')}
SITE = json.loads((ROOT / 'contents/site.json').read_text())
PAGES = [ROOT / name for name in ['index.html', 'cv-contact.html', 'contact.html', 'notes.html']]
PAGES += sorted((ROOT / 'projects').glob('*.html'))

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = []
    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        for key in ['src', 'href', 'poster', 'data-preview-src', 'data-path']:
            if values.get(key):
                self.references.append(values[key])
        if tag == 'img':
            assert 'alt' in values, '图片需要替代文字'

for path in PAGES:
    parser = Links()
    parser.feed(path.read_text())
    for reference in parser.references:
        url = urlsplit(reference)
        if url.scheme or url.netloc or not url.path:
            continue
        target = (path.parent / unquote(url.path)).resolve()
        assert target.is_relative_to(ROOT), (path, reference)
        assert target.exists(), f'缺少资源：{path}: {reference}'
for project in PROJECTS:
    assert 'placeholders/' not in project['cover']
    assert 'placeholders/' not in (ROOT / f'projects/{project["id"]}.html').read_text()
assert [item['id'] for item in SITE['categories']] == ['all', 'environment', 'procedural', 'ai']
print(f'PASS: {len(PAGES)} 页面资源、四个分类、无旧版占位图引用。', flush=True)

with sync_playwright() as runtime:
    browser = runtime.chromium.launch(executable_path=CHROMIUM, headless=True, args=['--no-sandbox'])
    context = browser.new_context(viewport={'width': 1440, 'height': 1000})
    page = context.new_page()
    errors, failed = [], []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('response', lambda response: failed.append(response.url) if response.status >= 400 else None)
    def load(path=''):
        response = page.goto(f'{BASE}/{path}', wait_until='networkidle')
        assert response.status == 200, path
    def decode_images():
        page.eval_on_selector_all('img', '(images) => images.forEach(i => i.loading = "eager")')
        page.evaluate('Promise.all(Array.from(document.images).filter(i=>i.src).map(i=>i.decode()))')

    load()
    expect(page.locator('.work-entry')).to_have_count(len(NORMAL_PROJECTS))
    assert page.locator('.work-entry').evaluate_all('(cards)=>cards.map(c=>c.dataset.project)') == [p['id'] for p in NORMAL_PROJECTS]
    assert not set(page.locator('.work-entry').evaluate_all('(cards)=>cards.map(c=>c.dataset.project)')) & HIDDEN_IDS
    for project in NORMAL_PROJECTS:
        if not project['home'].get('collage'):
            continue
        collage = page.locator(f'[data-project="{project["id"]}"] .entry-media--collage')
        expect(collage.locator('img')).to_have_count(5)
        boxes = [item.bounding_box() for item in collage.locator('img').all()]
        assert all(boxes[i]['x'] < boxes[i+1]['x'] for i in range(4))
        assert max(box['y'] for box in boxes) - min(box['y'] for box in boxes) < 1
        assert collage.bounding_box()['height'] <= 301
    assert not page.locator('#portfolio img[src*="placeholders"]').count()
    assert page.locator('body').evaluate('(e)=>getComputedStyle(e).backgroundImage') == 'none'
    for selector in ['body', '.site-header', '.category-bar', '.hero--home']:
        assert page.locator(selector).evaluate('(e)=>getComputedStyle(e).backgroundColor') == 'rgb(255, 252, 254)', selector
    expect(page.locator('.hero-characters')).to_be_visible()
    expect(page.locator('.hero-window, .window-bar, .hero-description, .hero-tags, .hero-topic, .entry-topline, .entry-number, .entry-category')).to_have_count(0)
    assert page.locator('.hero-art').evaluate('(e)=>getComputedStyle(e).filter') == 'saturate(0.75)'
    decode_images()
    assert page.locator('.hero-characters').evaluate('im => { const c=document.createElement("canvas"); c.width=im.naturalWidth; c.height=im.naturalHeight; const x=c.getContext("2d"); x.drawImage(im,0,0); const d=x.getImageData(0,0,c.width,c.height).data; return d[3]===0 && d.some((v,i)=>i%4===3 && v===255); }')
    first, second = [page.locator('.work-entry').nth(i) for i in range(2)]
    a = first.locator('.entry-media').bounding_box()
    b = second.locator('.entry-media').bounding_box()
    assert a['x'] < b['x'], '首页应保持左右交错'
    r1, r2 = first.bounding_box(), second.bounding_box()
    assert a['width'] >= r1['width'] * .4, '封面应填满图片列，避免压缩高度后缩成窄图'
    assert 16 <= r2['y'] - r1['y'] - r1['height'] <= 30, '卡片间距过大'
    title = first.locator('h3')
    title_size = title.evaluate('(e)=>parseFloat(getComputedStyle(e).fontSize)')
    subtitle_size = first.locator('.entry-subtitle').evaluate('(e)=>parseFloat(getComputedStyle(e).fontSize)')
    body_size = first.locator('.entry-summary').evaluate('(e)=>parseFloat(getComputedStyle(e).fontSize)')
    assert title_size > subtitle_size > body_size
    assert not first.locator('.entry-media h3').count()
    first.locator('.entry-media').hover()
    expect(page.locator('.entry-open')).to_have_count(0)
    assert first.locator('.entry-link').evaluate('(e)=>getComputedStyle(e).textDecorationLine') == 'none'
    label_style = first.locator('.link-label').evaluate('(e)=>({line:getComputedStyle(e).borderBottomStyle,width:getComputedStyle(e).borderBottomWidth})')
    assert label_style == {'line': 'solid', 'width': '1px'}
    assert first.locator('.link-arrow').evaluate('(e)=>getComputedStyle(e).textDecorationLine') == 'none'
    assert first.locator('.link-arrow').evaluate('(e)=>getComputedStyle(e).borderBottomWidth') == '0px'
    page.evaluate('document.fonts.ready')
    assert page.evaluate('document.fonts.check("300 16px Mulish")')
    expect(page.locator('.load-more, .more-projects, .more-actions')).to_have_count(0)
    assert first.evaluate('(e)=>getComputedStyle(e).borderBottomWidth') == '2px'
    assert title.evaluate('(e)=>getComputedStyle(e).fontWeight') == '500'
    assert first.locator('.entry-summary').evaluate('(e)=>getComputedStyle(e).color') == 'rgb(127, 23, 105)'
    assert page.locator('body').evaluate('(e)=>getComputedStyle(e).color') != 'rgb(127, 23, 105)'
    page.locator('.work-entry').last.scroll_into_view_if_needed()
    expect(page.locator('.work-entry').last).to_be_visible()
    print(f'PASS: 连续 {len(NORMAL_PROJECTS)} 项作品、无展开按钮、分隔线、卡片字体层级与透明人物 75% 饱和度。', flush=True)

    page.locator('[data-filter="ai"]').click()
    ai_projects = [p for p in ACTIVE_PROJECTS if 'ai' in p['categories']]
    ai_ids = [p['id'] for p in ai_projects]
    expect(page.locator('.work-entry')).to_have_count(len(ai_projects))
    assert page.locator('.work-entry').evaluate_all('(cards)=>cards.map(c=>c.dataset.project)') == ai_ids
    expect(page.locator('.placeholder-badge')).to_have_count(0)
    ai = next(p for p in PROJECTS if p['id'] == 'ai-workflow')
    for project in ai_projects:
        card = page.locator(f'.work-entry[data-project="{project["id"]}"]')
        card_title = project['home'].get('title') or project['title']
        revision = project.get('media_revision')
        query = '?' + urlencode({'v': revision}) if revision else ''
        expect(card.locator('img')).to_have_attribute('src', project['cover'] + query)
        expect(card.locator('h3')).to_have_text(card_title)
        expect(card.locator('img')).to_have_attribute('alt', card_title)
    if {'ai-workflow', 'ai-architecture'} <= set(ai_ids):
        assert ai_ids.index('ai-architecture') == ai_ids.index('ai-workflow') + 1
    page.locator('[data-filter="procedural"]').click()
    expect(page.locator('.work-entry')).to_have_count(sum('procedural' in p['categories'] for p in PROJECTS if not p['home'].get('hidden')))
    page.go_back(wait_until='networkidle')
    expect(page.locator('.work-entry')).to_have_count(len(ai_projects))
    page.reload(wait_until='networkidle')
    expect(page.locator('.work-entry')).to_have_count(len(ai_projects))
    assert page.locator('.work-entry').evaluate_all('(cards)=>cards.map(c=>c.dataset.project)') == ai_ids
    page.locator('[data-filter="environment"]').click()
    expect(page.locator('.work-entry')).to_have_count(sum('environment' in p['categories'] for p in PROJECTS if not p['home'].get('hidden')))
    print('PASS: AI 独立分类、其他分类、地址刷新和浏览器返回。', flush=True)

    for width in [360, 390, 600, 768, 1024, 1440, 2048]:
        page.set_viewport_size({'width': width, 'height': 900})
        load()
        decode_images()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
    page.set_viewport_size({'width': 390, 'height': 844})
    load()
    expect(page.locator('.site-nav')).to_be_hidden()
    page.locator('.menu-toggle').click()
    expect(page.locator('.site-nav')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.locator('.site-nav')).to_be_hidden()
    print('PASS: 七种视口无横向溢出，手机菜单正常。', flush=True)

    page.set_viewport_size({'width': 1440, 'height': 1000})
    for project in PROJECTS:
        load(f'projects/{project["id"]}.html')
        decode_images()
        expect(page.locator('h1')).to_have_text(project['title'])
        text = page.locator('.project-heading').inner_text()
        assert text.index(project['title']) < text.index(project['subtitle']) < text.index(project['summary'])
        title_box = page.locator('.project-title').bounding_box()
        summary_box = page.locator('.project-summary').bounding_box()
        assert summary_box['x'] > title_box['x'] + title_box['width'], project['id']
        assert abs(summary_box['y'] - title_box['y']) < 10, project['id']
        if project.get('show_tools', True) and project.get('tools'):
            expect(page.locator('.project-intro .tool-list li')).to_have_text(project['tools'])
        else:
            expect(page.locator('.project-intro .tool-list')).to_have_count(0)
        if project.get('focus') or project.get('steps') or project.get('source'):
            description = page.locator('.project-intro .project-description')
            expect(description).to_have_count(1)
            expect(page.locator('.project-description')).to_have_count(1)
            if project.get('focus'):
                expect(description.locator('.project-focus')).to_have_text(project['focus'])
            else:
                expect(description.locator('.project-focus')).to_have_count(0)
            expect(description.locator('.project-steps h3')).to_have_text([step[0] for step in project.get('steps', [])])
            expect(description.locator('.project-steps p')).to_have_text([step[1] for step in project.get('steps', [])])
        else:
            expect(page.locator('.project-description')).to_have_count(0)
        intro_box = page.locator('.project-intro').bounding_box()
        media_box = page.locator('.project-media').bounding_box()
        gap = 40 if project.get('focus') else 22
        assert media_box['y'] >= intro_box['y'] + intro_box['height'] + gap, project['id']
        expect(page.locator('.related, .related-grid')).to_have_count(0)
        expected_navigation = ['全部作品'] if project['home'].get('hidden') else ['← 上一件作品', '全部作品', '下一件作品 →']
        expect(page.locator('.project-pagination a')).to_have_text(expected_navigation)
        expect(page.locator('.project-pagination span, .project-pagination img')).to_have_count(0)
        assert not any(page.locator(f'.project-pagination a[href="{project_id}.html"]').count() for project_id in HIDDEN_IDS)
        figures = page.locator('.project-figure')
        for figure in figures.all():
            box = figure.bounding_box()
            parent_box = figure.locator('..').bounding_box()
            assert abs(box['width'] - parent_box['width']) < 1, project['id']
        image_count = sum(item['type'] == 'image' for item in project['media'])
        image_count += sum(2 * len(item['items']) for item in project['media'] if item['type'] == 'pairs')
        image_count += sum(len(g['images']) for item in project['media'] if item['type'] == 'gallery' for g in item['groups'])
        expect(page.locator('[data-lightbox]')).to_have_count(image_count)
        if image_count:
            # 联动图组初始显示花店，文档中的第一个链接可能在隐藏的图组。
            picture = page.locator('[data-lightbox]:visible').first
            start_index = picture.evaluate("el => [...document.querySelectorAll('[data-lightbox]')].indexOf(el)")
            assert 0 <= start_index < image_count
            picture.click()
            expect(page.locator('.lightbox')).to_be_visible()
            if image_count > 1:
                page.keyboard.press('ArrowRight')
                expect(page.locator('.lightbox-count')).to_have_text(f'{(start_index + 1) % image_count + 1} / {image_count}')
            page.keyboard.press('Escape')
            expect(page.locator('.lightbox')).not_to_be_visible()
            expect(picture).to_be_focused()
            page.wait_for_function('!document.body.classList.contains("has-lightbox")')
        video_count = sum(item['type'] == 'video' and bool(item.get('src')) and not item.get('placeholder') for item in project['media'])
        expect(page.locator('.project-media video')).to_have_count(video_count)
        for video in page.locator('.project-media video').all():
            expect(video).to_have_attribute('controls', '')
        if project.get('media_sections'):
            expect(page.locator('.project-media-section > h2')).to_have_text([section['title'] for section in project['media_sections']])
    load('projects/ai-workflow.html')
    expect(page.locator('.project-status, .video-placeholder, .media-placeholder')).to_have_count(0)
    expect(page.locator('.comparison')).to_have_count(2)
    expect(page.locator('.compare-pairs figure')).to_have_count(5)
    assert not page.locator('img[src*="-4k"]').count()
    for figure, count in zip(page.locator('.comparison').all(), (9, 8)):
        expect(figure.locator('[data-view]')).to_have_count(count)
        figure.locator('[data-view="front"]').click()
        expect(figure.locator('[aria-current]')).to_have_attribute('data-view', 'front')
        assert all('/front-' in url for url in figure.locator('.compare-side img').evaluate_all('(imgs)=>imgs.map(i=>i.src)'))
        slider = figure.locator('.compare-range')
        slider.press('ArrowRight')
        expect(slider).to_have_value('51')
        figure.locator('.compare-zoom').click()
        expect(figure.locator('.compare-left img')).to_have_js_property('naturalWidth', 3840)
        expect(figure.locator('.compare-right img')).to_have_js_property('naturalWidth', 3840)
        figure.locator('.compare-zoom').click()
        expect(figure.locator('.compare-left img')).to_have_js_property('naturalWidth', 1600)
    stone = page.locator('.comparison').last
    stone.locator('select').first.select_option('4712-white')
    expect(stone.locator('.compare-left img')).to_have_attribute('src', '../static/assets/works/rock/stone/front-4712-white.webp')
    expect(stone.locator('.compare-right img')).to_have_attribute('src', '../static/assets/works/rock/stone/front-4712.webp')
    page.locator('.project-pagination a[rel="next"]').click()
    ai_index = ACTIVE_PROJECTS.index(ai)
    following = ACTIVE_PROJECTS[(ai_index + 1) % len(ACTIVE_PROJECTS)]
    page.wait_for_url(f'**/projects/{following["id"]}.html')
    page.locator('.project-pagination a[rel="prev"]').click()
    page.wait_for_url('**/projects/ai-workflow.html')
    print(f'PASS: {len(PROJECTS)} 项目页说明、完整视频、媒体整行、导航切换、大图和岩石减面对比。', flush=True)

    load('projects/ai-architecture.html')
    expect(page.locator('.comparison')).to_have_count(2)
    architecture = next(p for p in PROJECTS if p['id'] == 'ai-architecture')
    query = '?' + urlencode({'v': architecture['media_revision']})
    triangles = architecture['media'][1]['triangles']
    quads = architecture['media'][1]['quads']
    def tally(key, mode):
        assert 2 * quads[key][mode] == triangles[key][mode]
        return f'{quads[key][mode]:,} 四边面 UE {triangles[key][mode]:,} 三角面'
    reference, topology = page.locator('.comparison').all()
    assert architecture['cover'].endswith('/flower-shop.jpg')
    for figure in (reference, topology):
        expect(figure.locator('.compare-view')).to_have_text('花店')
    expect(topology.locator('.compare-count').last).to_have_text(tally('greenhouse', 'wire'))
    expect(reference.locator('.compare-count, .thumb-count')).to_have_count(0)
    expect(topology.locator('.thumb-count')).to_have_text([f'{row["wire"]:,} 四边面' for row in quads.values()])
    for section in (reference, topology):
        expect(section.locator('[data-view]')).to_have_count(6)
    assert not page.locator('img[src*="-4k"]').count()
    expect(reference.locator('select').first.locator('option')).to_have_text(['原画参考', 'UE 5.8 实拍'])
    reference.locator('.compare-range').press('ArrowLeft')
    for thumb in reference.locator('[data-view]').all():
        key = thumb.get_attribute('data-view')
        thumb.click()
        for section in (reference, topology):
            expect(section.locator('[aria-current]')).to_have_attribute('data-view', key)
        expect(topology.locator('.compare-count').last).to_have_text(tally(key, 'wire'))
        for image, kind in zip(page.locator('.compare-side img').all(), ['art', 'lit', 'lit', 'wire']):
            expect(image).to_have_attribute('src', f'../static/assets/works/millhaven/buildings/{key}-{kind}.webp{query}')
    viewer = page.locator('[data-orbit-viewer]')
    expect(viewer).to_have_count(1)
    assert viewer.evaluate("el => el.previousElementSibling.querySelector('.compare-count') !== null")
    expect(viewer.locator('[data-building]')).to_have_count(6)
    expect(viewer.locator('[data-building="foundry"]')).to_have_attribute('aria-pressed', 'true')
    for b in viewer.locator('[data-building]').all():
        key = b.get_attribute('data-building')
        assert int(b.get_attribute('data-quads')) == quads[key]['wire']
        expect(b).to_have_attribute('data-path', f'../static/assets/works/millhaven/orbit/{key}.js{query}')
    for section, size in [('#assembly', 4), ('#uv-maps', 6)]:
        panel = page.locator(section)
        expect(panel.locator('[data-model]')).to_have_count(6)
        expect(panel.locator('[aria-pressed=true]')).to_have_attribute('data-model','foundry')
        expect(panel.locator('.gallery-panel:visible img')).to_have_count(size)
        panel.locator('[data-model=woodfire]').click()
        expect(viewer.locator('[data-building=woodfire]')).to_have_attribute('aria-pressed','true')
        panel.locator('[data-model=foundry]').click()
    expect(page.locator('[src*="millhaven/detail/"]')).to_have_count(0)
    expect(reference.locator('.compare-view')).to_have_text('厂房')
    expect(reference.locator('.compare-range')).to_have_value('49')
    expect(topology.locator('.compare-range')).to_have_value('50')
    topology.locator('.compare-prev').click()
    expect(reference.locator('.compare-view')).to_have_text('酒窖')
    topology.locator('select').last.select_option('all')
    expect(topology.locator('.compare-count').last).to_have_text(tally('cellars', 'all'))
    expect(topology.locator('.thumb-count')).to_have_text([f'{row["all"]:,} 四边面' for row in quads.values()])
    expect(topology.locator('.compare-right img')).to_have_attribute('src', '../static/assets/works/millhaven/buildings/cellars-all.webp' + query)
    topology.locator('select').last.select_option('trim')
    expect(topology.locator('.compare-count').last).to_have_text(tally('cellars', 'trim'))
    trim_image = topology.locator('.compare-right img')
    expect(trim_image).to_have_attribute('src', '../static/assets/works/millhaven/buildings/cellars-trim.webp' + query)
    topology.locator('.compare-zoom').click()
    expect(trim_image).to_have_attribute('src', '../static/assets/works/millhaven/buildings/cellars-trim-4k.webp' + query)
    expect(trim_image).to_have_js_property('naturalWidth', 3840)
    topology.locator('.compare-zoom').click()
    reference.locator('.compare-zoom').click()
    expect(reference.locator('.compare-left img')).to_have_js_property('naturalWidth', 1904)
    expect(reference.locator('.compare-right img')).to_have_js_property('naturalWidth', 3840)
    for controls in page.locator('.gallery-switch').all():
        for button in controls.locator('button').all():
            button.click()
            expect(button).to_have_attribute('aria-pressed', 'true')
            expect(controls.locator('..').locator('.gallery-panel:visible')).to_have_count(1)
    print('PASS: 六栋建筑对比联动、原画与 4K 截图、布线切换和制作过程。', flush=True)

    for route in ['cv-contact.html', 'contact.html', 'notes.html', 'projects/ai-workflow.html', 'projects/ai-architecture.html', 'projects/ink-world.html']:
        page.set_viewport_size({'width': 390, 'height': 844})
        load(route)
        decode_images()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), route
        assert page.locator('body').evaluate('(e)=>getComputedStyle(e).backgroundColor') == 'rgb(255, 252, 254)', route
        if route.startswith('projects/'):
            title_box = page.locator('.project-title').bounding_box()
            summary_box = page.locator('.project-summary').bounding_box()
            assert summary_box['y'] > title_box['y'] + title_box['height'], route
    load('contact.html')
    expect(page.locator('form, input, textarea, button[type=submit]')).to_have_count(0)
    expect(page.locator('.contact-details a[href="mailto:1613552846@qq.com"]')).to_be_visible()
    expect(page.locator('.contact-details > div')).to_have_count(3)
    load('cv-contact.html')
    expect(page.locator('a[href="static/assets/resume-202612.pdf"]')).to_be_visible()
    page.emulate_media(media='print')
    expect(page.locator('.hero')).to_be_hidden()
    expect(page.locator('.resume-body')).to_be_visible()
    print('PASS: 简历下载、笔记、联系、移动项目页和打印。', flush=True)

    no_js = browser.new_context(java_script_enabled=False, viewport={'width': 390, 'height': 844})
    fallback = no_js.new_page()
    fallback.goto(BASE, wait_until='networkidle')
    expect(fallback.locator('.work-entry:visible')).to_have_count(len(NORMAL_PROJECTS))
    expect(fallback.locator('.more-projects, .load-more')).to_have_count(0)
    expect(fallback.locator('[data-filter="ai"]')).to_have_attribute('href', 'projects/ai-workflow.html')
    fallback.goto(f'{BASE}/projects/ai-workflow.html', wait_until='networkidle')
    expect(fallback.locator('.compare-side img:visible')).to_have_count(4)
    expect(fallback.locator('.compare-tools:visible')).to_have_count(0)
    fallback.goto(f'{BASE}/projects/ai-architecture.html', wait_until='networkidle')
    expect(fallback.locator('.compare-side img:visible')).to_have_count(4)
    expect(fallback.locator('.gallery-panel:visible')).to_have_count(sum(len(row['groups']) for row in architecture['media'] if row['type'] == 'gallery'))
    expect(fallback.locator('.orbit-fallback:visible')).to_have_count(1)
    expect(fallback.locator('.orbit button:visible')).to_have_count(0)
    no_js.close()
    assert not errors, errors
    assert not failed, failed
    print('PASS: 无 JS 时连续展示作品和进入 AI 项目；无浏览器错误或失败请求。', flush=True)
    browser.close()
