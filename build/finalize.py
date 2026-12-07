#!/usr/bin/env python3
import hashlib
import json
import os
import pathlib
import shutil
import sys
import tarfile

out, bundle = map(pathlib.Path, sys.argv[1:])
for profile in ('docker','no-docker'):
    qemu = json.loads((out/'validation'/f'{profile}-qemu.json').read_text())
    assert qemu['result'] == 'passed'
    assert qemu['build_id'] == os.environ['DUAL_BUILD_ID']
artifacts = out/'firmware'
artifacts.mkdir(exist_ok=True)
for path in (out/'candidates').iterdir():
    shutil.copyfile(path, artifacts/path.name)
shutil.copyfile(out/'build-inputs.json', artifacts/'build-inputs.json')
with tarfile.open(artifacts/'build-source-and-validation.tar.gz', 'w:gz') as t:
    t.add(bundle/'build', arcname='build')
    t.add(out/'validation', arcname='validation')
sums=[]
for path in sorted(artifacts.iterdir()):
    if path.is_file() and path.name != 'sha256sums.txt':
        sums.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name)
(artifacts/'sha256sums.txt').write_text('\n'.join(sums)+'\n')
print('STAGE validated-firmware-exported', artifacts, flush=True)
