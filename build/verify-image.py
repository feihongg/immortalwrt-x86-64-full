#!/usr/bin/env python3
import gzip
import hashlib
import json
import os
import pathlib
import shutil
import struct
import subprocess
import sys

profile, output = sys.argv[1:]
out = pathlib.Path(output)
src = pathlib.Path('/home/owbuild/immortalwrt-full/openwrt')
target = src / 'bin/targets/x86/64'
images = list(target.glob('*-squashfs-combined-efi.img.gz'))
assert len(images) == 1, images
manifest = target / 'immortalwrt-x86-64-generic.manifest'
packages = dict(line.split(' - ', 1) for line in manifest.read_text().splitlines() if ' - ' in line)
for name, version in {'honk':'2026.12.04.3', 'lucky':'3.5.0', 'tailscale':'1.106.4',
                      'luci-app-daed-next':'2.0.9', 'qemu-ga':'10.1.2', 'bandix':'0.12.12',
                      'luci-app-bandix':'0.12.12', 'luci-app-turboacc':'',
                      'luci-app-tailscale-community':'', 'luci-app-openclash':'0.48.002'}.items():
    assert name in packages and packages[name].startswith(version), (name, packages.get(name))
docker = ('containerd', 'docker', 'docker-compose', 'dockerd', 'runc', 'luci-app-dockerman')
for name in docker:
    assert (name in packages) == (profile == 'docker'), (profile, name)
work = pathlib.Path('/home/owbuild/immortalwrt-full/dual-verification') / os.environ['DUAL_BUILD_ID'] / profile
assert not work.exists(), f'Keep previous results and use a new output directory: {work}'
work.mkdir(parents=True)
raw = work / 'image.img'
with gzip.open(images[0], 'rb') as compressed, raw.open('wb') as expanded:
    shutil.copyfileobj(compressed, expanded)
partition_info = json.loads(subprocess.check_output(['sfdisk', '--json', str(raw)], text=True))
table = partition_info['partitiontable']
assert table['label'] == 'gpt'
rootpart = table['partitions'][1]
assert rootpart['size'] * table.get('sectorsize', 512) == 1024 * 1024 * 1024
offset = rootpart['start'] * table.get('sectorsize', 512)
squash = work / 'rootfs.squashfs'
with raw.open('rb') as f:
    f.seek(offset)
    header = f.read(96)
    assert header[:4] == b'hsqs'
    used = struct.unpack_from('<Q', header, 40)[0]
    assert used < rootpart['size'] * 512
    f.seek(offset)
    squash.write_bytes(f.read((used + 4095) // 4096 * 4096))
rootfs = work / 'rootfs'
# Static checks need normal files only. Extracting /dev/console would require
# root, while the full unmodified image is boot-tested separately in QEMU.
subprocess.run(['unsquashfs', '-no-progress', '-no-xattrs', '-d', str(rootfs),
                str(squash), 'etc', 'usr', 'www'], check=True, stdout=subprocess.DEVNULL)
assert not (rootfs / 'dev').exists(), 'Device nodes must not be extracted for static checks'
for path in ('usr/share/honk/management-guard.sh', 'usr/share/honk/management-guard.awk',
             'etc/hotplug.d/iface/95-honk-management', 'usr/bin/daed-next', 'usr/bin/dae-next',
             'usr/bin/qemu-ga', 'usr/bin/bandix', 'usr/sbin/tailscale'):
    assert (rootfs / path).exists(), path
daestudio_hash = hashlib.sha256((rootfs / 'usr/bin/daed-next').read_bytes()).hexdigest()
assert daestudio_hash == 'ab8db0691c08551d26defb2ea7f78c3c11a605f54bfecc062c5f1db270192ce7', ('DaeStudio binary hash mismatch', daestudio_hash)
for path in ('www/luci-static/resources/view/firewall/zones.js',
             'www/luci-static/resources/view/turboacc.js'):
    text = (rootfs / path).read_text()
    assert 'local-build:software-offload-only' in text, path
    assert 'Hardware flow offloading' not in text, path
    assert 'Hardware offloading protocols' not in text, path
    assert 'Software flow offloading' in text, path
config = (rootfs / 'etc/honk/config.dae').read_text()
assert 'pname(dnsmasq) && l4proto(tcp, udp)' in config
assert config.index('local-build:management-begin') < config.index('fallback: proxy', config.index('\nrouting {'))
if profile == 'no-docker':
    for path in ('usr/bin/docker', 'usr/bin/dockerd', 'usr/sbin/dockerd',
                 'usr/share/luci/menu.d/luci-app-dockerman.json'):
        assert not (rootfs / path).exists(), path
name = f'immortalwrt-25.12.2-x86-64-uefi-{profile}-20261207.img.gz'
candidate = out / 'candidates' / name
shutil.copyfile(images[0], candidate)
shutil.copyfile(manifest, out / 'candidates' / f'{profile}.manifest')
shutil.copyfile(src / '.config', out / 'candidates' / f'{profile}.config')
facts = {'profile':profile, 'build_id':os.environ['DUAL_BUILD_ID'], 'image':name, 'sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),
         'size':candidate.stat().st_size, 'packages':packages, 'partitions':partition_info,
         'static_checks':'passed', 'rootfs_squashfs_bytes':used}
(out / 'validation' / f'{profile}-static.json').write_text(json.dumps(facts, indent=2) + '\n')
print(f'STAGE static-image-verified {profile} {facts["size"]} bytes', flush=True)
