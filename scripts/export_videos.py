"""按作品与批次剪辑用户原视频。依赖 ffmpeg / ffprobe，不改绘视频内容。

python scripts/export_videos.py --source /path/to/2025作品集.mp4
python scripts/export_videos.py --source /path/to/2025作品集.mp4 --batch tools
时间段、输出分类与选择说明统一保存在 contents/video-clips.json。
"""
import argparse
import hashlib
import json
import math
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / 'contents/video-clips.json').read_text())


def run(*args):
    subprocess.run(list(map(str, args)), check=True)


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def probe(path):
    result = subprocess.check_output(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(path)])
    return json.loads(result)


# 01 根据源时间段编码；首页短片重复原段到 5 秒，详情仅拼接相关内容。
def encode(source, ranges, target, width, duration=None):
    spans = list(ranges)
    keep_audio = duration is None and any(stream['codec_type'] == 'audio' for stream in probe(source)['streams'])
    if duration:
        available = sum(end - start for start, end in spans)
        spans *= math.ceil(duration / available)
    command = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-filter_complex_threads', '1']
    for start, end in spans:
        command += ['-ss', str(start), '-t', str(end - start), '-i', str(source)]
    chains = []
    for i in range(len(spans)):
        chains.append(f'[{i}:v]setpts=PTS-STARTPTS,fps=30,scale={width}:-2,setsar=1[v{i}]')
        if keep_audio:
            chains.append(f'[{i}:a]asetpts=PTS-STARTPTS[a{i}]')
    if len(spans) > 1:
        inputs = ''.join(f'[v{i}][a{i}]' if keep_audio else f'[v{i}]' for i in range(len(spans)))
        chains.append(inputs + f'concat=n={len(spans)}:v=1:a={int(keep_audio)}[out]' + ('[audio]' if keep_audio else ''))
    else:
        chains.append('[v0]null[out]')
        if keep_audio:
            chains.append('[a0]anull[audio]')
    command += ['-filter_complex', ';'.join(chains), '-map', '[out]']
    command += ['-map', '[audio]', '-c:a', 'aac', '-b:a', '128k'] if keep_audio else ['-an']
    command += ['-map_metadata', '-1']
    if duration:
        command += ['-t', str(duration), '-frames:v', str(round(duration * 30))]
    command += ['-c:v', 'libx264', '-profile:v', 'main', '-level:v', '3.1', '-pix_fmt', 'yuv420p', '-crf', '24', '-preset', 'medium', '-threads', '2', '-movflags', '+faststart', str(target)]
    run(*command)


def clock(seconds):
    minutes, rest = divmod(seconds, 60)
    return f'{int(minutes):02d}:{rest:05.2f}'


# 02 输出说明：按文件夹找到所属作品；不在页面脚本里维护剪辑时间。
def write_inventory():
    rows = []
    projects = {p['id']: p for p in json.loads((ROOT / 'contents/projects.json').read_text())['projects']}
    for clip in MANIFEST['clips']:
        folder = f'static/assets/videos/{clip["batch"]}/{clip["project"]}'
        ranges = '、'.join(f'{clock(a)}–{clock(b)}' for a, b in clip['detail_ranges'])
        start, end = clip['preview']
        consumers = clip.get('home_consumers', [clip['project']])
        active = [projects[key]['title'] for key in consumers if not projects[key]['home'].get('hidden') and projects[key]['home'].get('preview')]
        state = ' / '.join(active) if active else '不作首页预览'
        rows.append(f'| {clip["title"]} | {MANIFEST["batches"][clip["batch"]]} | {state} | {clock(start)}–{clock(end)} | {ranges} | `{folder}/` |')
    (ROOT / 'docs/VIDEO_CLIPS.md').write_text(
        '# 作品视频剪辑清单\n\n'
        '原素材：用户上传的 `2025作品集.mp4`，1280 × 720，约 2 分 19 秒。源文件保留在 `static/assets/videos/source/portfolio-2025.mp4`。\n\n'
        '每个作品文件夹包含 `preview.mp4`（首页固定 5 秒、静音循环）、`detail.mp4`（详情完整相关片段，保留原音轨）和 `poster.webp`（静态回退封面）。时长不足 5 秒的演示原速重复，详情不补帧、不延长。\n\n'
        '| 作品 | 素材分类 | 首页状态 | 预览原片时间 | 详情原片时间 | 文件夹 |\n| --- | --- | --- | --- | --- | --- |\n' + '\n'.join(rows) + '\n\n'
        '时间段与选择依据在 `contents/video-clips.json`，作品接入位置在 `contents/projects.json` 的 `home.preview` 和 `media`。\n\n'
        '批次命令：`python scripts/export_videos.py --source /path/to/2025作品集.mp4 --batch tools`；分类可选 `tools`、`rendering`、`interaction`，默认全部处理。\n\n'
        '直接更新时，可替换对应目录中的 MP4 与封面；保留文件名即可沿用页面配置。新增主题时同时更新剪辑清单与作品数据，然后重新生成页面。\n'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--batch', choices=['all', *MANIFEST['batches']], default='all')
    args = parser.parse_args()
    source = args.source.resolve()
    if sha256(source) != MANIFEST['source']['sha256']:
        raise SystemExit('原视频校验失败：请先确认输入视频，并同步更新剪辑清单。')
    source_duration = float(probe(source)['format']['duration'])
    public_source = ROOT / MANIFEST['source']['public_path']
    public_source.parent.mkdir(parents=True, exist_ok=True)
    if source != public_source and (not public_source.exists() or sha256(public_source) != MANIFEST['source']['sha256']):
        shutil.copy2(source, public_source)
    for clip in MANIFEST['clips']:
        if args.batch != 'all' and clip['batch'] != args.batch:
            continue
        for start, end in [clip['preview'], *clip['detail_ranges']]:
            assert 0 <= start < end <= source_duration, (clip['project'], start, end)
        folder = ROOT / f'static/assets/videos/{clip["batch"]}/{clip["project"]}'
        folder.mkdir(parents=True, exist_ok=True)
        print(f'[{MANIFEST["batches"][clip["batch"]]}] {clip["title"]}', flush=True)
        encode(source, [clip['preview']], folder / 'preview.mp4', 960, duration=5)
        encode(source, clip['detail_ranges'], folder / 'detail.mp4', 1280)
        run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', clip['poster_time'], '-i', folder / 'preview.mp4', '-frames:v', '1', '-c:v', 'libwebp', '-quality', '82', folder / 'poster.webp')
        preview = probe(folder / 'preview.mp4')
        assert abs(float(preview['format']['duration']) - 5) < .04
        assert len(preview['streams']) == 1 and preview['streams'][0]['codec_type'] == 'video'
    write_inventory()


if __name__ == '__main__':
    main()
