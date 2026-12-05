"""Check the served static site. Requires Playwright and a local Chromium binary.

Start `python -m http.server 3000` first. Override PORTFOLIO_URL or CHROMIUM_PATH
when using another local server/browser. This check never sends email.
"""
import json
import os
import shutil
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get('PORTFOLIO_URL', 'http://127.0.0.1:3000').rstrip('/')
CHROMIUM = os.environ.get('CHROMIUM_PATH') or shutil.which('chromium')
PROJECTS = json.loads((ROOT / 'contents/projects.json').read_text())
PAGES = [ROOT / name for name in ['index.html', 'cv-contact.html', 'contact.html', 'notes.html']]
PAGES += sorted((ROOT / 'projects').glob('*.html'))


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        for key in ['src', 'href']:
            if key in values:
                self.references.append(values[key])
        if tag == 'img':
            assert 'alt' in values, 'Image must have an accessible description'


for path in PAGES:
    parser = Links()
    parser.feed(path.read_text())
    for reference in parser.references:
        url = urlsplit(reference)
        if url.scheme or url.netloc or not url.path:
            continue
        target = (path.parent / unquote(url.path)).resolve()
        assert target.is_relative_to(ROOT), f'Link escapes repository: {path}: {reference}'
        assert target.exists(), f'Missing local resource: {path}: {reference}'
print(f'PASS: {len(PAGES)} pages have valid local links and image descriptions.')

with sync_playwright() as runtime:
    browser = runtime.chromium.launch(executable_path=CHROMIUM, headless=True, args=['--no-sandbox'])
    context = browser.new_context(viewport={'width': 2048, 'height': 1100})
    page = context.new_page()
    errors = []
    failed = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('response', lambda response: failed.append(response.url) if response.status >= 400 else None)

    def load(path=''):
        response = page.goto(f'{BASE}/{path}', wait_until='networkidle')
        assert response.status == 200, f'Could not load {path}'

    def images_loaded():
        page.eval_on_selector_all('img', '(images) => images.forEach(image => image.loading = "eager")')
        page.wait_for_function('Array.from(document.images).filter(i => !i.classList.contains("lightbox-image")).every(i => i.complete && i.naturalWidth > 0)')

    load()
    expect(page.locator('.work-card')).to_have_count(len(PROJECTS) + 1)
    geometry = page.locator('.work-card').first.evaluate('(e) => {const r=e.getBoundingClientRect();return {y:r.y,ratio:r.width/r.height}}')
    assert geometry['y'] == 258, geometry
    assert abs(geometry['ratio'] - 16 / 9) < .01, geometry
    assert page.locator('.gallery-row').nth(0).locator('.work-card').count() == 4
    assert page.locator('.gallery-row').nth(1).locator('.work-card').count() == 5
    first = page.locator('.work-card').first
    expect(first.locator('.work-caption')).to_have_css('opacity', '0')
    first.hover()
    expect(first.locator('.work-caption')).to_have_css('opacity', '1')
    print('PASS: desktop reference geometry, row proportions and hover titles.')

    page.locator('[data-filter="water"]').click()
    expect(page.locator('.work-card')).to_have_count(1)
    expect(page.locator('.work-card')).to_have_attribute('href', 'projects/lake-water.html')
    page.locator('[data-filter="procedural"]').click()
    expect(page.locator('.work-card')).to_have_count(2)
    page.go_back(wait_until='networkidle')
    expect(page.locator('.work-card')).to_have_count(1)
    page.reload(wait_until='networkidle')
    expect(page.locator('.work-card')).to_have_count(1)
    page.locator('[data-filter="all"]').click()
    expect(page.locator('.work-card')).to_have_count(len(PROJECTS) + 1)
    for category in ['environment', 'water', 'procedural', 'shaders', 'stylized', 'vfx', 'interactive']:
        page.locator(f'[data-filter="{category}"]').click()
        assert page.locator('.work-card').count() > 0, f'Empty category: {category}'
    print('PASS: all categories, shareable URLs, reload and browser back.')

    for width in [360, 390, 600, 768, 1024, 1440, 2048]:
        page.set_viewport_size({'width': width, 'height': 900})
        load()
        images_loaded()
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), f'Horizontal overflow at {width}px'
        cards = page.locator('.work-card').evaluate_all('(items) => items.map(e => {const r=e.getBoundingClientRect();return [r.width,r.height]})')
        assert all(width > 0 and height > 0 for width, height in cards)
    page.set_viewport_size({'width': 390, 'height': 844})
    load()
    expect(page.locator('.site-nav')).to_be_hidden()
    page.locator('.menu-toggle').click()
    expect(page.locator('.site-nav')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.locator('.site-nav')).to_be_hidden()
    print('PASS: seven viewport sizes, loaded images, no page overflow, mobile menu and Escape.')

    page.set_viewport_size({'width': 1440, 'height': 1000})
    for project in PROJECTS:
        load(f'projects/{project["id"]}.html')
        images_loaded()
        expect(page.locator('h1')).to_have_text(project['title'])
        expect(page.locator('[data-lightbox]')).to_have_count(len(project['images']))
        assert page.locator('.project-pagination a').count() == 3
        assert page.locator('.related-grid a').count() == 4
        picture = page.locator('[data-lightbox]').first
        picture.click()
        expect(page.locator('.lightbox')).to_be_visible()
        expect(page.locator('.lightbox-prev')).to_be_disabled()
        if len(project['images']) > 1:
            page.keyboard.press('ArrowRight')
            expect(page.locator('.lightbox-count')).to_have_text(f'2 / {len(project["images"])}')
            page.keyboard.press('ArrowLeft')
        else:
            expect(page.locator('.lightbox-next')).to_be_disabled()
        page.keyboard.press('Escape')
        expect(page.locator('.lightbox')).not_to_be_visible()
        expect(picture).to_be_focused()
        page.wait_for_function('!document.body.classList.contains("has-lightbox")')
    print('PASS: all ten project routes, full images, keyboard lightbox and focus restoration.')

    for route in ['cv-contact.html', 'contact.html', 'notes.html']:
        page.set_viewport_size({'width': 390, 'height': 844})
        load(route)
        images_loaded()
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), f'Overflow: {route}'
    load('contact.html')
    assert not page.locator('.contact-form').evaluate('(form)=>form.checkValidity()')
    expect(page.locator('.form-note')).to_contain_text('打开你的邮件客户端')
    load('cv-contact.html')
    page.emulate_media(media='print')
    expect(page.locator('.site-header')).to_be_hidden()
    expect(page.locator('.resume-body')).to_be_visible()
    assert page.locator('.resume-body').inner_text().count('水体') > 0
    print('PASS: resume, notes, contact validation and print layout.')

    no_js = browser.new_context(java_script_enabled=False, viewport={'width': 390, 'height': 844})
    fallback = no_js.new_page()
    fallback.goto(BASE, wait_until='networkidle')
    expect(fallback.locator('.work-card')).to_have_count(len(PROJECTS) + 1)
    expect(fallback.locator('.site-nav')).to_be_visible()
    fallback.goto(f'{BASE}/projects/temple.html', wait_until='networkidle')
    expect(fallback.locator('.project-media figure')).to_have_count(3)
    no_js.close()
    assert not errors, errors
    assert not failed, failed
    print('PASS: no-JavaScript browsing, no browser errors or failed HTTP requests.')
    browser.close()
