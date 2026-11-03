"""Check original study artifacts against the pre-revision Git snapshot."""
import hashlib
import json
from pathlib import Path


def check(root,manifest):
    root=root.resolve()
    if not manifest['files']:
        raise ValueError('Empty preservation manifest')
    for entry in manifest['files']:
        path=(root/entry['path']).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Preservation path outside repository')
        if not path.is_file():
            raise ValueError(f"Original file missing: {entry['path']}")
        checksum=hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        if checksum!=entry['sha256_lf']:
            raise ValueError(f"Original file changed: {entry['path']}")
    return {'baseline_revision':manifest['baseline_revision'],'original_files_verified':len(manifest['files']),
            'scope':'LF-normalized original code, configurations, fixtures and published results; separate frozen checks retain raw-byte provenance.'}


if __name__=='__main__':
    root=Path(__file__).parent
    print(json.dumps(check(root,json.loads((root/'evaluation/preserved-v1.json').read_text())),indent=2))
