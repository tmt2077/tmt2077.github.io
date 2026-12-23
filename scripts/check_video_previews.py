"""视频与卡片回退检查：需启动网站并安装 Playwright、Chromium、ffprobe。"""
import asyncio
import json
import os
import shutil
import struct
import subprocess
from pathlib import Path
from urllib.parse import urlencode, urlsplit

from playwright.async_api import async_playwright, expect

from project_data import load_projects

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get('PORTFOLIO_URL', 'http://127.0.0.1:3000').rstrip('/')
MANIFEST = json.loads((ROOT / 'contents/video-clips.json').read_text())
PROJECTS = load_projects()
PREVIEWS = [p for p in PROJECTS if p['home'].get('preview') and not p['home'].get('hidden') and not p['home'].get('category_only')]
ACTIVE_PREVIEWS = len(PREVIEWS)
if PREVIEWS:
    PREVIEW_ID = PREVIEWS[0]['id']
    home = PREVIEWS[0]['home']
    revision = home.get('media_revision') or PREVIEWS[0].get('media_revision')
    query = '?' + urlencode({'v': revision}) if revision else ''
    PREVIEW_URL = home['preview']['src'] + query
    PREVIEW_CARD = f'.work-entry[data-project="{PREVIEW_ID}"]'


def metadata(path):
    return json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(path)]))


def atom_order(path):
    result = []
    with path.open('rb') as stream:
        while header := stream.read(8):
            size, kind = struct.unpack('>I4s', header)
            if size == 1:
                size = struct.unpack('>Q', stream.read(8))[0]
                header_size = 16
            else:
                header_size = 8
            result.append(kind)
            if not size:
                break
            stream.seek(size - header_size, 1)
    return result


for clip in MANIFEST['clips']:
    folder = ROOT / f'static/assets/videos/{clip["batch"]}/{clip["project"]}'
    preview = metadata(folder / 'preview.mp4')
    assert abs(float(preview['format']['duration']) - 5) < .04, clip['project']
    assert len(preview['streams']) == 1
    stream = preview['streams'][0]
    assert stream['codec_name'] == 'h264' and stream['pix_fmt'] == 'yuv420p'
    assert int(stream['nb_frames']) == 150
    detail = metadata(folder / 'detail.mp4')
    expected = sum(b - a for a, b in clip['detail_ranges'])
    assert abs(float(detail['format']['duration']) - expected) < .1, (clip['project'], expected, detail['format']['duration'])
    for name in ['preview.mp4', 'detail.mp4']:
        atoms = atom_order(folder / name)
        assert atoms.index(b'moov') < atoms.index(b'mdat'), (clip['project'], name)
    assert (folder / 'poster.webp').exists()
print(f'PASS: {len(MANIFEST["clips"])} 组预览均为 5 秒 / 150 帧、无音轨，详情时间段正确，支持快速起播。', flush=True)


for project in PREVIEWS:
    if not project['home'].get('play'):
        continue
    path = ROOT / project['home']['preview']['src']
    info = metadata(path)
    assert abs(float(info['format']['duration']) - 5) < .04
    assert len(info['streams']) == 1
    stream = info['streams'][0]
    assert stream['codec_name'] == 'h264' and stream['pix_fmt'] == 'yuv420p'
    assert int(stream['nb_frames']) == 150
    atoms = atom_order(path)
    assert atoms.index(b'moov') < atoms.index(b'mdat')
    assert (ROOT / project['cover']).is_file()


async def click_preview(page, card):
    link = card.locator('.entry-media')
    if PREVIEWS[0]['home'].get('play'):
        # 验证点击目标，不实际加载外部游戏。
        destination = PREVIEWS[0]['source']['href']
        assert await link.get_attribute('href') == destination
        await page.route(destination.split('#', 1)[0] + '*',
                         lambda route: route.fulfill(content_type='text/html', body='<title>Play</title>'))
        await link.click()
        assert page.url == destination
    else:
        await link.click()
        await page.wait_for_url(f'**/projects/{PREVIEW_ID}.html')


async def open_first(page, suffix=''):
    await page.goto(BASE + '/' + suffix, wait_until='networkidle')
    card = page.locator(PREVIEW_CARD)
    await card.scroll_into_view_if_needed()
    return card, card.locator('video')


async def playing(card):
    await expect(card.locator('.entry-media')).to_have_class('entry-media is-playing')
    await expect(card.locator('video')).to_have_js_property('paused', False)


async def check_ink(page):
    await page.goto(BASE + '/projects/ink-series.html')
    videos = page.locator('.project-media video[controls]')
    await expect(videos).to_have_count(4)
    for video in await videos.all():
        await video.evaluate('(v)=>{v.muted=true;return v.play()}')
        await expect(video).to_have_js_property('paused', False)
        await video.evaluate('(v)=>v.pause()')


async def main():
    async with async_playwright() as runtime:
        browser = await runtime.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'), headless=True, args=['--no-sandbox'])
        context = await browser.new_context(viewport={'width':1440, 'height':1000})
        page = await context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        if not ACTIVE_PREVIEWS:
            await page.goto(BASE, wait_until='networkidle')
            await expect(page.locator('.entry-video')).to_have_count(0)
            await check_ink(page)
            await browser.close()
            print('PASS: 首页静态拼图与四组水墨详情视频播放。')
            return
        card, video = await open_first(page)
        await playing(card)
        await expect(video).to_have_attribute('data-preview-src', PREVIEW_URL)
        await expect(card.locator('img')).to_have_attribute('src', PREVIEWS[0]['cover'] + query)
        assert await video.evaluate('(v)=>v.muted && v.loop && v.playsInline && !v.controls && v.duration===5')
        await video.evaluate('(v)=>v.dispatchEvent(new Event("stalled"))')
        await playing(card)
        assert await page.locator('.entry-video:not([src])').count() >= ACTIVE_PREVIEWS - 3, '不应同时加载全部视频'
        selector = PREVIEW_CARD + ' .entry-video'
        await page.wait_for_function('(selector)=>document.querySelector(selector).currentTime > 4.4', arg=selector)
        await page.wait_for_function('(selector)=>document.querySelector(selector).currentTime < 1', arg=selector)
        await page.locator('.about-section').scroll_into_view_if_needed()
        await expect(video).to_have_js_property('paused', True)
        await card.scroll_into_view_if_needed()
        await playing(card)
        video_handle = await video.element_handle()
        await page.locator('[data-filter="ai"]').click()
        await expect(page.locator('.entry-video')).to_have_count(0)
        assert await video_handle.evaluate('(v)=>v.paused')
        await page.locator('[data-filter="all"]').click()
        await card.scroll_into_view_if_needed()
        await playing(card)
        # 后台切换事件同样暂停，回到前台后只恢复可见卡片。
        await page.evaluate('Object.defineProperty(document,"hidden",{configurable:true,get:()=>true});document.dispatchEvent(new Event("visibilitychange"))')
        await expect(video).to_have_js_property('paused', True)
        await page.evaluate('delete document.hidden;document.dispatchEvent(new Event("visibilitychange"))')
        await playing(card)
        print('PASS: 实际播放、5 秒循环、按需加载、离屏/后台暂停及分类往返恢复。', flush=True)
        await context.close()

        # 加载中的封面不能消失；放行视频后再切换至真实画面。
        context = await browser.new_context(viewport={'width':1440, 'height':1000})
        page = await context.new_page()
        gate = asyncio.Event()
        async def delayed(route):
            await gate.wait()
            await route.continue_()
        await page.route('**/' + PREVIEW_URL, delayed)
        await page.goto(BASE, wait_until='domcontentloaded')
        card = page.locator(PREVIEW_CARD)
        await card.scroll_into_view_if_needed()
        await expect(card.locator('img')).to_be_visible()
        assert not await card.locator('.entry-media').evaluate('(e)=>e.classList.contains("is-playing")')
        gate.set()
        await playing(card)
        await context.close()

        context = await browser.new_context(viewport={'width':1440, 'height':1000})
        page = await context.new_page()
        await page.route('**/' + PREVIEW_URL, lambda route: route.abort())
        card, video = await open_first(page)
        await page.wait_for_function('(selector)=>document.querySelector(selector).error !== null', arg=selector)
        assert await video.evaluate('(v)=>getComputedStyle(v).opacity') == '0'
        await expect(card.locator('img')).to_be_visible()
        await click_preview(page, card)
        await context.close()

        context = await browser.new_context(viewport={'width':1440, 'height':1000})
        page = await context.new_page()
        await page.add_init_script('HTMLMediaElement.prototype.play=function(){return Promise.reject(new DOMException("Autoplay blocked","NotAllowedError"))}')
        card, video = await open_first(page)
        assert await video.evaluate('(v)=>v.paused && getComputedStyle(v).opacity === "0"')
        await expect(card.locator('img')).to_be_visible()
        await context.close()
        print('PASS: 慢网、视频错误和自动播放拒绝时保留静态封面，封面点击有效。', flush=True)

        for mode in ['reduce', 'save-data', 'no-js']:
            context = await browser.new_context(viewport={'width':390, 'height':844}, reduced_motion='reduce' if mode=='reduce' else 'no-preference', java_script_enabled=mode!='no-js')
            page = await context.new_page()
            if mode == 'save-data':
                await page.add_init_script('Object.defineProperty(navigator,"connection",{value:{saveData:true}})')
            requests = []
            page.on('request', lambda request: requests.append(request.url) if urlsplit(request.url).path.endswith('/preview.mp4') else None)
            await page.goto(BASE, wait_until='networkidle')
            await page.locator(PREVIEW_CARD).scroll_into_view_if_needed()
            assert not requests, mode
            assert await page.locator('.entry-video[src]').count() == 0, mode
            await expect(page.locator('.work-entry').first.locator('img')).to_be_visible()
            await context.close()

        context = await browser.new_context(viewport={'width':390, 'height':844})
        page = await context.new_page()
        await page.goto(BASE + '/#category=procedural', wait_until='networkidle')
        await page.locator('[data-filter="all"]').click()
        card = page.locator(PREVIEW_CARD)
        await card.scroll_into_view_if_needed()
        await playing(card)
        await click_preview(page, card)
        if PREVIEWS[0]['home'].get('play'):
            await check_ink(page)
        else:
            detail = page.locator('.project-media video')
            await expect(detail).to_have_attribute('controls', '')
            await detail.scroll_into_view_if_needed()
            await detail.evaluate('(v)=>{v.muted=true;return v.play()}')
            await expect(detail).to_have_js_property('paused', False)
            assert await detail.evaluate('(v)=>v.duration > 5 && !v.loop')
        assert not errors, errors
        await context.close()
        await browser.close()
        print('PASS: 减少动态、省流量、无 JS 静态回退；手机分类初始加载和详情完整视频。', flush=True)


asyncio.run(main())
