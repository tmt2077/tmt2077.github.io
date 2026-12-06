"""生成可上传至宝塔网站根目录的 ZIP，不包含 Git 历史和临时文件。"""
import argparse
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_URL = 'https://tmt2077.github.io/'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--base-url', default=SOURCE_URL)
    args = parser.parse_args()
    url = urlsplit(args.base_url)
    if url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password or url.path not in ('', '/') or url.query or url.fragment:
        raise SystemExit('base-url 请填写网站根域名，例如 https://tmt2077.cn')
    base_url = args.base_url.rstrip('/') + '/'
    files = [ROOT / name for name in ['index.html', 'contact.html', 'cv-contact.html', 'notes.html', 'README.md', 'CHANGELOG.md', 'VERSION', 'LICENSE']]
    for folder in ['projects', 'static', 'contents', 'templates', 'scripts', 'docs']:
        files.extend(path for path in (ROOT / folder).rglob('*') if path.is_file() and '__pycache__' not in path.parts and path.suffix not in ('.pyc', '.pyo'))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.output, 'w', compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(files):
            relative = path.relative_to(ROOT)
            if path.suffix == '.html':
                archive.writestr(str(relative), path.read_text().replace(SOURCE_URL, base_url))
            else:
                archive.write(path, relative)
    print(f'{args.output.resolve()} ({args.output.stat().st_size / 1024 / 1024:.1f} MiB)')


if __name__ == '__main__':
    main()
