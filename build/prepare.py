#!/usr/bin/env python3
"""Update the existing, verified local build tree without discarding its cache."""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tarfile

BUNDLE = pathlib.Path(__file__).resolve().parent.parent
HERE = BUNDLE / "build"
ROOT = pathlib.Path('/home/owbuild/immortalwrt-full').resolve()
SRC = ROOT / 'openwrt'
OUT = pathlib.Path(os.environ['DUAL_BUILD_OUT'])
BASE_COMMIT = '7e9c221aed5a738a24d2665dc80184a84c9ec595'
FEEDS = {
    'packages': '3f37537ae8f410bd300852330a0e540d71c70a95',
    'luci': '289da3f6a822befafe96cf2142215219db9f42ae',
    'routing': 'bfe1c696846e6c5bf69df97d155f639879cf9729',
    'telephony': 'c58ec5a6703966dcccb53d0919698c8aba3a9ef5',
    'video': '094bf58da6682f895255a35a84349a79dab4bf95',
}
ASSETS = {
    'honk-2026.12.04.3.tar.gz': 'db70a6cfc977f94ea5dfbb9a945aa0aeb5cfee4725b3ffde1a239ee2bce3c004',
    'tailscale-1.106.4.tar.gz': '6bfa4ff98d97323bce5d6628b02263f6aa01ca9e956bcea1483ac8f68165a66b',
    'dae209-offline.tar.gz': '7906769a1c4a4b57205f95ba95462d2109e51ccde6a681cf9b22d93dd1c732ee',
    'bandix-core-0.12.12.tar.gz': '4aee3e01b97441a7594ef3686ed4eab3fa9f1334a2f0e7aeb9dedc8306d044d6',
    'bandix-luci-0.12.12-r5.tar.gz': '89b8c592e0a7ac565e4ca986ea6b775acea7fe458b94a1f8a58ee620be5f09c7',
    'turboacc-ae412f5.tar.gz': '99b709cad87cf65e26d3e9290bc07d3657024e88d91992a6a46abc251171a845',
}

def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)

def rev(path):
    return subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'], text=True).strip()

def replace(path, old, new, count=1):
    text = path.read_text()
    if old not in text:
        if new in text:
            return
        raise RuntimeError(f'Unexpected source layout: {path}')
    assert text.count(old) == count, (path, old, text.count(old))
    path.write_text(text.replace(old, new))

def install(source, target, executable=False):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    target.chmod(0o755 if executable else 0o644)

def checked_target(path):
    assert path.resolve().is_relative_to(SRC), path

def ensure_owned_directory(path):
    """Preserve a pre-existing package before taking ownership of its path."""
    checked_target(path)
    marker = path / '.dual-local-owner'
    if path.exists():
        if path.is_symlink() or not path.is_dir():
            raise RuntimeError(f'Expected a real package directory: {path}')
        owned = (marker.is_file() and not marker.is_symlink()
                 and marker.read_text() == 'dual-20261207\n')
        if not owned:
            backup_root = ROOT / 'dual-backups-20261207'
            assert backup_root.resolve().is_relative_to(ROOT)
            assert not backup_root.resolve().is_relative_to(SRC)
            backup_root.mkdir(exist_ok=True)
            backup = backup_root / path.name
            sequence = 0
            while backup.exists() or backup.is_symlink():
                sequence += 1
                backup = backup_root / f'{path.name}.legacy-{sequence:03d}'
            path.rename(backup)
            print('STAGE preserved-existing-package', path.name, backup, flush=True)
    path.mkdir(exist_ok=True)
    marker.write_text('dual-20261207\n')
    return path

def archive(name):
    p = BUNDLE / 'downloads' / name
    assert hashlib.sha256(p.read_bytes()).hexdigest() == ASSETS[name], name
    dest = ROOT / 'dual-sources-20261207' / name.removesuffix('.tar.gz')
    if not dest.exists():
        dest.mkdir(parents=True)
        with tarfile.open(p) as t:
            t.extractall(dest, filter='data')
    children = list(dest.iterdir())
    assert len(children) == 1 and children[0].is_dir(), name
    return children[0]

def replace_package(source, name):
    dest = SRC / 'package' / 'custom-apps' / name
    checked_target(dest)
    backup = ROOT / 'dual-backups-20261207' / name
    if dest.exists() or dest.is_symlink():
        if not backup.exists():
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(dest), str(backup))
        else:
            # Only replace a directory installed by this exact build bundle.
            marker = dest / '.dual-local-owner'
            assert marker.is_file(), f'Unowned package directory: {dest}'
            shutil.rmtree(dest)
    shutil.copytree(source, dest)
    (dest / '.dual-local-owner').write_text('dual-20261207\n')
    return dest

def main():
    assert os.geteuid() != 0, 'Compile as owbuild, not root'
    assert rev(SRC) == BASE_COMMIT, 'Cached ImmortalWrt revision differs from the verified build'
    for feed, sha in FEEDS.items():
        assert rev(SRC / 'feeds' / feed) == sha, f'Feed changed: {feed}'
    backup = ROOT / 'dual-backups-20261207'
    backup.mkdir(exist_ok=True)
    if not (backup / 'original.config').exists():
        shutil.copyfile(SRC / '.config', backup / 'original.config')

    # The package supplies pinned, checksum-verified upstream HONK and Doona builds.
    honk = replace_package(archive('honk-2026.12.04.3.tar.gz'), 'openwrt-honk')
    hf = honk / 'honk'
    for name in ['management-guard.sh', 'management-guard.awk']:
        install(HERE / name, hf / 'files' / name, name.endswith('.sh'))
    install(HERE / '95-honk-management.hotplug', hf / 'files' / '95-honk-management', True)
    replace(hf / 'Makefile', 'PKG_RELEASE:=1', 'PKG_RELEASE:=2')
    anchor = '\t$(INSTALL_BIN) $(CURDIR)/files/control.sh $(1)/usr/share/honk/control.sh'
    addition = anchor + '''
\t$(INSTALL_BIN) $(CURDIR)/files/management-guard.sh $(1)/usr/share/honk/management-guard.sh
\t$(INSTALL_DATA) $(CURDIR)/files/management-guard.awk $(1)/usr/share/honk/management-guard.awk
\t$(INSTALL_DIR) $(1)/etc/hotplug.d/iface
\t$(INSTALL_BIN) $(CURDIR)/files/95-honk-management $(1)/etc/hotplug.d/iface/95-honk-management'''
    replace(hf / 'Makefile', anchor, addition)
    replace(hf / 'files' / 'control.sh', '\tensure_runtime_ready || return 1',
            '\tensure_runtime_ready || return 1\n\t/usr/share/honk/management-guard.sh /etc/honk/config.dae >/dev/null || return 1')
    template = hf / 'files' / 'config.dae'
    rendered = subprocess.check_output(['awk', '-v', 'addresses=', '-f', str(HERE / 'management-guard.awk'), str(template)], text=True)
    template.write_text(rendered)

    # Keep the previous Lucky integration patches; verify it is the current source.
    lucky = SRC / 'package/custom-apps/luci-app-lucky'
    assert rev(lucky) == 'b07f65c28bb5fa3da1fea4b8af5ce24a1488e79a'
    lm = lucky / 'lucky/Makefile'
    assert 'PKG_VERSION:=3.5.0' in lm.read_text()
    replace(lm, 'PKG_HASH:=skip', 'PKG_HASH:=51de79d5ccac4f22fc0b3b311f7f6641b92d6469066dc135e73bb717f843b816')

    tm = SRC / 'feeds/packages/net/tailscale/Makefile'
    replace(tm, 'PKG_VERSION:=1.104.1', 'PKG_VERSION:=1.106.4')
    replace(tm, 'PKG_HASH:=bf868b2b1a46b9485d55bcda12c2d7573279ce4474bc6d607f42f1495db36ed8',
            'PKG_HASH:=6bfa4ff98d97323bce5d6628b02263f6aa01ca9e956bcea1483ac8f68165a66b')
    assert (SRC / 'feeds/luci/applications/luci-app-tailscale-community/Makefile').is_file()

    replace_package(archive('bandix-core-0.12.12.tar.gz') / 'openwrt-bandix', 'bandix')
    replace_package(archive('bandix-luci-0.12.12-r5.tar.gz') / 'luci-app-bandix', 'luci-app-bandix')
    turbo = replace_package(archive('turboacc-ae412f5.tar.gz') / 'custom/luci-app-turboacc', 'luci-app-turboacc')
    # ImmortalWrt uses its own fw4: apply CCA through this init hook too.
    ti = turbo / 'root/etc/init.d/turboacc'
    replace(ti, 'if [ ! -x "/sbin/fw4" ]; then', 'if true; then')
    replace(ti, '[ -x "/sbin/fw4" ] || procd_add_reload_trigger "firewall"', 'procd_add_reload_trigger "firewall"')
    run(sys.executable, str(HERE / 'hide-hardware-offload.py'),
        str(SRC / 'feeds/luci/applications/luci-app-firewall/htdocs/luci-static/resources/view/firewall/zones.js'),
        str(turbo / 'htdocs/luci-static/resources/view/turboacc.js'))

    ds = ensure_owned_directory(SRC / 'package/custom-apps/daestudio-local')
    install(HERE / 'daestudio.Makefile', ds / 'Makefile')
    for source, target in {
        'daed-next.init': 'daed-next.init', 'dae-next.init': 'dae-next.init',
        'dae-next.config': 'dae-next.config', 'dae-next-config.dae': 'config.dae',
        'daestudio-menu.json': 'menu.json', 'daestudio-acl.json': 'acl.json',
        'daestudio-view.js': 'view.js',
    }.items():
        install(HERE / source, ds / 'files' / target, target.endswith('.init'))

    dl = SRC / 'dl'
    dl.mkdir(exist_ok=True)
    for source, target in [('tailscale-1.106.4.tar.gz', 'tailscale-1.106.4.tar.gz'),
                           ('dae209-offline.tar.gz', 'daed-next-offline-x86_64.tar.gz')]:
        p = BUNDLE / 'downloads' / source
        assert hashlib.sha256(p.read_bytes()).hexdigest() == ASSETS[source]
        shutil.copyfile(p, dl / target)

    # Apply compatible fresh-install defaults after upstream defaults have run.
    defaults = SRC / 'files/etc/uci-defaults/zz-local-bandix-compat'
    defaults.parent.mkdir(parents=True, exist_ok=True)
    defaults.write_text('''#!/bin/sh
uci -q set 'firewall.@defaults[0].flow_offloading=0'
uci -q delete 'firewall.@defaults[0].flow_offloading_hw'
uci -q delete 'firewall.@defaults[0].flow_offloading_hw_ipv6'
uci -q set 'turboacc.config.fastpath=disabled'
uci -q commit firewall
uci -q commit turboacc
exit 0
''')
    defaults.chmod(0o755)

    OUT.mkdir(parents=True, exist_ok=True)
    provenance = {'method': 'local WSL source build with cached toolchain', 'base_commit': BASE_COMMIT,
                  'feeds': FEEDS, 'input_sha256': ASSETS, 'honk_package': '2026.12.04.3-r2 (local guard)',
                  'honk_core_commit': 'f7415d0ac505e330cf22bda562719d396e6b9a26',
                  'doona': '0.1.0-rc.8', 'lucky': '3.5.0', 'tailscale': '1.106.4',
                  'daestudio': '2.0.9', 'dae_for_daestudio': '2.1.3', 'qemu_ga': '10.1.2',
                  'bandix_core': '0.12.12', 'bandix_luci': '0.12.12-r5',
                  'turboacc_commit': 'ae412f5dffb2199bdd6c0a02a7bcba31ae0e544e',
                  'flow_offloading_default': False, 'hardware_flow_offload_ui': False}
    (OUT / 'build-inputs.json').write_text(json.dumps(provenance, indent=2) + '\n')
    run(str(SRC / 'scripts/feeds'), 'update', 'custom', cwd=SRC)
    run(str(SRC / 'scripts/feeds'), 'install', '-a', '-p', 'custom', cwd=SRC)
    print('STAGE sources-and-guards-prepared', flush=True)

if __name__ == '__main__':
    main()
