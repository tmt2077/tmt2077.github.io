"""将交互白模与紧邻的四边面线框使用同一套建筑名称、数量和面数。"""
import base64
import hashlib
import json
import gzip
import re
import struct
from pathlib import Path
from string import Template
from html import escape as esc

ROOT = Path(__file__).resolve().parents[1]


def check_data(file, expected):
    source = file.read_text(encoding='ascii')
    match = re.fullmatch(r'document\.currentScript\.dispatchEvent\(new CustomEvent\("quad-data",\{detail:"([a-zA-Z0-9+/=]+)"\}\)\);\n', source)
    if not match:
        raise ValueError(f'{file.name} 的网格数据封装不正确')
    raw = gzip.decompress(base64.b64decode(match[1], validate=True))
    magic, vertices, faces, side = struct.unpack_from('<4sIII', raw)
    if (magic != b'MHQ1' or expected != faces or not 0 < vertices < 200000 or side != 256
            or len(raw) != 44 + 6 * vertices + 21 * faces + side ** 2):
        raise ValueError(f'{file.name} 与相邻线框不匹配')


def orbit(item, query=''):
    source = item['geometry']
    title = esc(item['caption'])
    group = source['sync']
    initial = source['initial']
    plans = json.loads((ROOT / 'contents/millhaven-assembly.json').read_text(encoding='utf8'))
    controls = []
    views = source['views']
    if set(views) != set(item['angles']):
        raise ValueError('每栋建筑都需要设置展示角度')
    for k, label in views.items():
        if not re.fullmatch('[a-z0-9-]+', k):
            raise ValueError(k)
        file = ROOT / item['folder'] / (k + '.js')
        count = source['quads'][k]['wire']
        check_data(file, count)
        plan = plans[k]
        parts, runs = plan['parts'], plan['runs']
        if hashlib.sha256(file.read_bytes()).hexdigest() != plan['sha256']:
            raise ValueError(k + ' 的构件与白模版本不一致')
        if not (all(len(m) == 4 and 1 <= m[3] <= 4 and all(abs(t) <= 32767 for t in m) for m in parts)
                and [v[0] for v in runs] == sorted({v[0] for v in runs})
                and {v[1] for v in runs} == set(range(len(parts))) and runs[-1][0] == count):
            raise ValueError(k + ' 的拼装顺序有误')
        data = esc(json.dumps([parts, runs], separators=(',', ':')))
        angle = float(item['angles'][k])
        active = ' aria-pressed="true"' if k == initial else ' aria-pressed="false"'
        path = esc(item['folder'] + '/' + k)
        controls.append(f'<button type="button" data-building="{k}" data-path="../{path}.js{query}" '
                        f'data-kit="{data}" data-quads="{count}" data-azimuth="{angle}"{active}>{esc(label)}</button>')
    tpl = (ROOT / 'templates/partials/orbit.html').read_text(encoding='utf8')
    return Template(tpl).substitute(title=title, sync=esc(group), buttons=''.join(controls),
                                    folder='../' + esc(source['folder']), initial=esc(initial),
                                    label=esc(views[initial]), query=query, count=f"{source['quads'][initial]['wire']:,}")
