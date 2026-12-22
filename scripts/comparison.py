"""按同一机位、不同模型生成可切换的对比图，另支持静态图对和制作图组。"""
import json
from html import escape as esc
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]


def comparison(item, first, query=''):
    folder = item['folder']
    models, views = item['models'], item['views']
    left, right = list(models)[:2]
    current = item['initial']
    # 原画等只有一个原生尺寸的素材，在放大时复用同一张图。
    native = item.get('native', [])
    details = item.get('details', {})
    counts = item.get('triangles', {})
    quads = item.get('quads', {})
    if quads and not counts:
        raise ValueError('四边面数需要对应的运行时三角面数')
    if counts:
        modes = set(counts[current])
        if set(counts) != set(views) or right not in modes or not modes <= models.keys():
            raise ValueError('三角面数缺少视角或显示模式')
        if any(set(row) != modes or any(type(n) is not int or n < 0 for n in row.values())
               for row in counts.values()):
            raise ValueError('各视角应为相同的显示模式提供非负整数面数')
        if quads and (set(quads) != set(counts) or any(
            set(row) != modes or any(type(q) is not int or 2 * q != counts[view][key]
                                     for key, q in row.items())
            for view, row in quads.items()
        )):
            raise ValueError('建筑源四边面与 UE 三角面必须逐项对应')
        details = {
            view: ' · '.join(['LOD 0'] + [f'{models[key]} {n:,} {"四边面" if quads else "三角面"}' for key, n in row.items()]
                             + ([details[view]] if view in details else []))
            for view, row in (quads or counts).items()
        }
    attributes = ''
    if not set(native) <= models.keys():
        raise ValueError(f'未定义的原生尺寸选项：{native}')
    if native:
        attributes += f' data-native="{esc(" ".join(native))}"'
    if group := item.get('sync'):
        attributes += f' data-sync="{esc(group)}"'
    footnote = ''
    if details:
        footnote += f'<span class="compare-detail">{esc(details[current])}</span>'
    if credit := item.get('credit'):
        footnote += (f'<a href="{esc(credit["href"])}" target="_blank" rel="noopener" '
                     f'class="text-link">{esc(credit["label"])} ↗</a>')
    if note := item.get('note'):
        footnote += f'<span>{esc(note)}</span>'
    if footnote:
        footnote = f'\n  <div class="compare-footnote">{footnote}</div>'
    selectors = []
    for side, key in [('左', left), ('右', right)]:
        options = ''.join(
            f'<option value="{esc(model)}"{" selected" if model == key else ""}>{esc(label)}</option>'
            for model, label in models.items()
        )
        tally = ''
        if counts:
            value = counts[current].get(key)
            number = f'{value:,} 三角面' if value is not None else ''
            if quads and value is not None:
                number = f'{quads[current][key]:,} 四边面\nUE {number}'
            tally = f'<small class="compare-count" aria-live="polite">{number}</small>'
        selectors.append(
            f'<label><span>{esc(models[key])}</span>{tally}'
            f'<select aria-label="{esc(item["caption"])}{side}图" disabled>{options}</select></label>'
        )

    thumbs = []
    for view, label in views.items():
        # 先检查所有组合，避免只在切换机位或放大时才发现缺图。
        thumb = ROOT / folder / f'{view}-thumb.webp'
        if not thumb.is_file():
            raise FileNotFoundError(thumb)
        for model in models:
            suffixes = ('',) if model in native else ('', '-4k')
            for suffix in suffixes:
                path = ROOT / folder / f'{view}-{model}{suffix}.webp'
                if not path.is_file():
                    raise FileNotFoundError(path)
        active = ' aria-current="true"' if view == current else ''
        prefix = f'../{esc(folder)}/{esc(view)}'
        detail = f' data-detail="{esc(details[view])}"' if details else ''
        tally = ''
        if counts:
            detail += f' data-triangles="{esc(json.dumps(counts[view]))}"'
            if quads:
                detail += f' data-quads="{esc(json.dumps(quads[view]))}"'
            value = (quads or counts)[view][right]
            unit = '四边面' if quads else '面'
            tally = f'<small class="thumb-count">{value:,} {unit}</small>'
        suffix = '' if right in native else '-4k'
        thumbs.append(
            f'<a href="{prefix}-{esc(right)}{suffix}.webp{query}" data-view="{esc(view)}"{detail}{active}>'
            f'<img src="{prefix}-thumb.webp{query}" width="320" height="180" loading="lazy" alt="">'
            f'<span>{esc(label)}</span>{tally}</a>'
        )
    template = Template((ROOT / 'templates/partials/comparison.html').read_text(encoding='utf-8'))
    return template.substitute(
        attributes=attributes, footnote=footnote, unit=esc(item.get('unit', '视角')),
        group_label=esc(item.get('group_label', '视角')),
        title=esc(item['caption']), folder='../' + esc(folder), view=esc(views[current]),
        left_src=f'../{esc(folder)}/{esc(current)}-{esc(left)}.webp{query}', left_label=esc(models[left]),
        right_src=f'../{esc(folder)}/{esc(current)}-{esc(right)}.webp{query}', right_label=esc(models[right]),
        loading='fetchpriority="high"' if first else 'loading="lazy"',
        selectors=''.join(selectors), count=len(views), thumbs=''.join(thumbs)
    )


def pairs(item):
    figures = []
    for pair in item['items']:
        name, label = esc(pair['name']), esc(pair['label'])
        links = []
        for key, state in [('before', '原始高模'), ('after', '减面后')]:
            src = '../' + esc(pair[key])
            caption = f'{name} · {state}（{label}）'
            links.append(
                f'<a href="{src}" data-lightbox data-caption="{caption}">'
                f'<img src="{src}" width="480" height="480" alt="{caption}" loading="lazy"></a>'
            )
        figures.append(f'<figure>{"".join(links)}<figcaption>{name}<span>{label}</span></figcaption></figure>')
    return (f'<section class="compare-pairs"><h2>{esc(item["caption"])}</h2>'
            f'<div>{"".join(figures)}</div></section>')


def gallery(item, query=''):
    """按工序或材质切换图组。无需脚本也能打开每张图片。"""
    folder = item['folder']
    width, height = int(item['width']), int(item['height'])
    groups = item['groups']
    layout = 'gallery-images' + (' gallery-images--strip' if item.get('strip') else '')
    if item.get('assembly'):
        layout += ' gallery-images--assembly'
    heading = esc(item['caption'])
    attrs = ''
    if item.get('id'):
        attrs += f' id="{esc(item["id"])}"'
    if item.get('sync'):
        attrs += f' data-gallery-sync="{esc(item["sync"])}"'
    options, panels = [], []
    for group in groups:
        label = esc(group['label'])
        link_key = f' data-model="{esc(group["view"])}"' if 'view' in group else ''
        options.append(f'<button type="button"{link_key}>{label}</button>')
        pictures = []
        for key, description in group['images'].items():
            name = esc(description)
            full = f'{folder}/{key}{item.get("full_suffix", "")}.webp'
            preview = f'{folder}/{key}{item.get("preview_suffix", "")}.webp'
            for path in [full, preview]:
                if not (ROOT / path).is_file():
                    raise FileNotFoundError(path)
            caption = f'{label} · {name}'
            pictures.append(
                f'<a data-lightbox data-caption="{caption}" aria-label="{caption}" href="../{esc(full)}{query}">'
                f'<img src="../{esc(preview)}{query}" width="{width}" height="{height}" '
                f'loading="lazy" decoding="async" alt="{caption}"><span>{name}</span></a>'
            )
        source = ''
        if link := group.get('source'):
            source = (f' <a class="text-link" href="{esc(link["href"])}" target="_blank" '
                      f'rel="noopener">{esc(link["label"])} ↗</a>')
        panels.append(
            f'<figure class="gallery-panel"><figcaption><b>{label}</b>'
            f'{esc(group.get("note", ""))}{source}</figcaption>'
            f'<div class="{layout}">{"".join(pictures)}</div></figure>'
        )
    switch = ''
    if len(groups) > 1:
        switch = (f'<div class="gallery-switch" role="group" aria-label="{heading}" hidden>'
                  f'{"".join(options)}</div>')
    note = f'<p>{esc(item["note"])}</p>' if item.get('note') else ''
    return (
        f'<section class="process-gallery"{attrs} aria-label="{heading}"><h2>{heading}</h2>{note}'
        f'{switch}{"".join(panels)}</section>'
    )
