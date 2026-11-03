"""Verify that later candidates did not rewrite earlier published results."""
import hashlib
import json
from pathlib import Path


def verify(root):
    manifest = json.loads((root / 'evaluation/preserved-before-v3.json').read_text())
    for name, expected in manifest['files_sha256'].items():
        path = (root / name).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError('Preservation path outside repository')
        actual = hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
        if actual != expected:
            raise ValueError('Earlier published result changed: ' + name)
    return {'source_revision': manifest['source_revision'],
            'prior_result_files_verified': len(manifest['files_sha256'])}


if __name__ == '__main__':
    print(json.dumps(verify(Path(__file__).parent), indent=2))
