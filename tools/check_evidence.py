"""Verify tracked local Markdown paths and fixed evidence, not remote links or disclosure rights."""
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SKIP = {'.git', '.venv', 'outputs', '__pycache__', '.ruff_cache', '.pytest_cache'}


def main():
    links = 0
    for p in ROOT.rglob('*.md'):
        if SKIP.intersection(p.relative_to(ROOT).parts):
            continue
        text = re.sub(r'(?ms)^ *\x60{3,}.*?^ *\x60{3,}[^\n]*', '', p.read_text())
        for link in re.findall(r'\]\(([^)\s]+)\)', text):
            if re.match(r'[a-zA-Z][a-zA-Z0-9+.-]*:|#|//', link):
                continue
            target = (p.parent / unquote(link.split('#',1)[0])).resolve()
            if not target.is_relative_to(ROOT) or not target.exists():
                raise ValueError(f'Broken local link: {p.relative_to(ROOT)} {link}')
            links += 1
    snapshot = json.loads((ROOT / 'evidence/source-snapshot.json').read_text())
    for path, digest in snapshot['fixed_evidence_sha256'].items():
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f'Fixed evidence digest mismatch: {path}')
    print(json.dumps({'local_paths_checked':links,'fixed_evidence_checked':len(snapshot['fixed_evidence_sha256'])}))


if __name__ == '__main__':
    main()
