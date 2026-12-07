#!/usr/bin/env python3
"""Regression checks for an existing, unmarked DaeStudio package directory."""
import contextlib
import importlib.util
import io
import os
import pathlib
import tempfile

with tempfile.TemporaryDirectory(prefix='dual-prepare-test-') as directory:
    root = pathlib.Path(directory).resolve()
    os.environ['DUAL_BUILD_OUT'] = str(root / 'output')
    spec = importlib.util.spec_from_file_location('dual_prepare', pathlib.Path(__file__).with_name('prepare.py'))
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    prepare.ROOT = root
    prepare.SRC = root / 'openwrt'
    target = prepare.SRC / 'package/custom-apps/daestudio-local'
    target.mkdir(parents=True)
    original = target / 'Makefile'
    original.write_bytes(b'original locally prepared DaeStudio\n')
    with contextlib.redirect_stdout(io.StringIO()):
        prepare.ensure_owned_directory(target)
    backups = root / 'dual-backups-20261207'
    assert (backups / 'daestudio-local/Makefile').read_bytes() == b'original locally prepared DaeStudio\n'
    assert not (target / 'Makefile').exists()
    assert (target / '.dual-local-owner').read_text() == 'dual-20261207\n'
    (target / 'Makefile').write_bytes(b'new build package\n')
    prepare.ensure_owned_directory(target)
    assert (target / 'Makefile').read_bytes() == b'new build package\n'
    assert len(list(backups.iterdir())) == 1
    (target / '.dual-local-owner').unlink()
    with contextlib.redirect_stdout(io.StringIO()):
        prepare.ensure_owned_directory(target)
    assert (backups / 'daestudio-local.legacy-001/Makefile').read_bytes() == b'new build package\n'
    assert (backups / 'daestudio-local/Makefile').read_bytes() == b'original locally prepared DaeStudio\n'
    outside = root / 'outside'
    outside.mkdir()
    try:
        prepare.ensure_owned_directory(outside)
    except AssertionError:
        pass
    else:
        raise AssertionError('Paths outside the source tree must be refused')
    file_target = prepare.SRC / 'package/custom-apps/not-a-directory'
    file_target.write_bytes(b'preserve this file')
    try:
        prepare.ensure_owned_directory(file_target)
    except RuntimeError:
        pass
    else:
        raise AssertionError('A non-directory package target must be refused')
    assert file_target.read_bytes() == b'preserve this file'
print('PASS: existing DaeStudio preserved, rerun is idempotent, earlier backups retained, invalid paths refused')
