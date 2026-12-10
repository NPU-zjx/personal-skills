"""Validate the portable skill collection without running desktop or experiment code."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import ast
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    errors = []
    catalog = json.loads((ROOT / 'catalog.json').read_text(encoding='utf-8'))
    entries = catalog['skills']
    discovered = {p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md')}
    names = [s['name'] for s in entries]
    if len(names) != len(set(names)) or set(names) != discovered:
        errors.append('catalog.json must list every skill exactly once')
    for skill in entries:
        path = ROOT / skill['path']
        if not path.is_file():
            errors.append(f"Missing skill: {skill['path']}")
            continue
        text = path.read_text(encoding='utf-8-sig')
        front = re.match(r'\A---\s*\n(.*?)\n---', text, re.S)
        metadata = dict(re.findall(r'^(name|description):\s*(.+)$', front[1], re.M)) if front else {}
        if metadata.get('name') != skill['name'] or not metadata.get('description'):
            errors.append(f'Invalid skill frontmatter: {skill["path"]}')
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', skill['name']):
            errors.append(f'Invalid skill name: {skill["name"]}')
        if metadata.get('description') != skill.get('description'):
            errors.append(f'Catalog description is stale: {skill["name"]}')
        if skill['path'] not in (ROOT / 'README.md').read_text(encoding='utf-8'):
            errors.append(f'README is missing {skill["name"]}')
    excluded = {'.git', '__pycache__', '.pytest_cache', '.venv'}
    files = [p for p in ROOT.rglob('*') if p.is_file() and not excluded.intersection(p.relative_to(ROOT).parts)]
    forbidden_names = {'.env', 'server.json', 'mcp_config.json', 'id_rsa', 'id_ed25519'}
    secret = re.compile(r'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}')
    for path in files:
        rel = path.relative_to(ROOT)
        if path.name in forbidden_names or '__MACOSX' in rel.parts or '.git' in rel.parts or '.bak' in path.name:
            errors.append(f'Unexpected private/cache/backup file: {rel}')
        if path.suffix.lower() not in {'.md', '.py', '.ps1', '.json', '.yaml', '.yml', '.txt'}:
            continue
        text = path.read_text(encoding='utf-8-sig')
        if secret.search(text):
            errors.append(f'Possible credential in {rel}; inspect locally without printing the value')
        if path.suffix == '.py':
            try:
                ast.parse(text, filename=str(rel))
            except SyntaxError as exc:
                errors.append(f'Python syntax error: {rel}:{exc.lineno}')
        if path.suffix != '.md':
            continue
        prose = re.sub(r'```.*?```', '', text, flags=re.S)
        for link in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', prose):
            link = link.strip().split(' "', 1)[0].strip('<>')
            if not link or link.startswith('#') or urlsplit(link).scheme or any(c in link for c in '<>{}'):
                continue
            target = (path.parent / unquote(link.split('#', 1)[0])).resolve()
            if not target.exists():
                errors.append(f'Broken relative link in {rel}: {link}')
    if errors:
        print('\n'.join(errors))
        return 1
    print(f'PASS: {len(entries)} skills; {len(files)} files; metadata, catalog, links, Python syntax and credential-pattern checks')
    print('Runtime desktop, Word rendering and GPU experiments were not executed by this check.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
