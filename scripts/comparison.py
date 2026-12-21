"""按同一机位、不同模型生成可切换的对比图，另支持静态图对。"""
from html import escape as esc
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]


def comparison(item, first):
    folder = item['folder']
    models, views = item['models'], item['views']
    left, right = list(models)[:2]
    current = item['initial']
    selectors = []
    for side, key in [('左', left), ('右', right)]:
        options = ''.join(
            f'<option value="{esc(model)}"{" selected" if model == key else ""}>{esc(label)}</option>'
            for model, label in models.items()
        )
        selectors.append(
            f'<label><span>{esc(models[key])}</span>'
            f'<select aria-label="{esc(item["caption"])}{side}图" disabled>{options}</select></label>'
        )

    thumbs = []
    for view, label in views.items():
        # 先检查所有组合，避免只在切换机位或放大时才发现缺图。
        for model in models:
            for suffix in ('', '-4k'):
                path = ROOT / folder / f'{view}-{model}{suffix}.webp'
                if not path.is_file():
                    raise FileNotFoundError(path)
        active = ' aria-current="true"' if view == current else ''
        prefix = f'../{esc(folder)}/{esc(view)}'
        thumbs.append(
            f'<a href="{prefix}-{esc(right)}-4k.webp" data-view="{esc(view)}"{active}>'
            f'<img src="{prefix}-thumb.webp" width="320" height="180" loading="lazy" alt="">'
            f'<span>{esc(label)}</span></a>'
        )
    template = Template((ROOT / 'templates/partials/comparison.html').read_text(encoding='utf-8'))
    return template.substitute(
        title=esc(item['caption']), folder='../' + esc(folder), view=esc(views[current]),
        left_src=f'../{esc(folder)}/{esc(current)}-{esc(left)}.webp', left_label=esc(models[left]),
        right_src=f'../{esc(folder)}/{esc(current)}-{esc(right)}.webp', right_label=esc(models[right]),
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
