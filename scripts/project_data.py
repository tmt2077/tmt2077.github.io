"""构建和检查脚本共用的作品读取逻辑。"""
import json
import tomllib
from pathlib import Path

CONTENTS = Path(__file__).resolve().parents[1] / 'contents'


def load_projects():
    projects = json.loads((CONTENTS / 'projects.json').read_text())['projects']
    modes = tomllib.loads((CONTENTS / 'visibility.toml').read_text())
    ids = {p['id'] for p in projects}
    if len(ids) != len(projects):
        raise ValueError('projects.json 中存在重复的作品 id')
    if unknown := modes.keys() - ids:
        raise ValueError(f'visibility.toml 中找不到对应作品的 id: {sorted(unknown)}')

    for project in projects:
        key = project['id']
        home = project['home']
        # 新项目默认展示。旧字段只在未指定独立配置时生效。
        mode = modes.get(key)
        if mode is None:
            continue
        if mode not in ('显示', '隐藏', '仅分类'):
            raise ValueError(f'visibility.toml 的 {key} 应填写「显示」「隐藏」或「仅分类」')
        home['hidden'] = mode == '隐藏'
        home['category_only'] = mode == '仅分类'
    # 合集复用原始媒体，旧项目的详情链接和单独显隐设置保持独立。
    media_by_id = {p['id']: list(p['media']) for p in projects}
    for project in projects:
        for section in project.get('media_sections', []):
            if source := section.get('project'):
                project['media'].extend(dict(item, section=section['id']) for item in media_by_id[source])
    return projects


def project_order(project):
    """置顶优先，其次是视频预览，组内按 order 排列。"""
    home = project['home']
    return (not home.get('pinned'), not home.get('preview'), home['order'])
