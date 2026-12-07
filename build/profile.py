#!/usr/bin/env python3
import pathlib
import re
import sys

src = pathlib.Path('/home/owbuild/immortalwrt-full/openwrt')
base = pathlib.Path(__file__).with_name('base.config').read_text()
profile = sys.argv[1]
assert profile in ('docker', 'no-docker')
settings = {
    'PACKAGE_honk': 'y', 'PACKAGE_luci-app-honk': 'y', 'PACKAGE_lucky': 'y',
    'PACKAGE_luci-app-lucky': 'y', 'PACKAGE_tailscale': 'y',
    'PACKAGE_luci-app-tailscale-community': 'y', 'PACKAGE_luci-i18n-tailscale-community-zh-cn': 'y',
    'PACKAGE_luci-app-daed-next': 'y', 'PACKAGE_qemu-ga': 'y',
    'PACKAGE_virtio-console-helper': 'y', 'PACKAGE_bandix': 'y',
    'PACKAGE_luci-app-bandix': 'y', 'PACKAGE_luci-i18n-bandix-zh-cn': 'y',
    'PACKAGE_luci-app-turboacc': 'y', 'PACKAGE_luci-i18n-turboacc-zh-cn': 'y',
    'PACKAGE_TURBOACC_INCLUDE_FLOW_OFFLOADING': 'y',
    'PACKAGE_TURBOACC_INCLUDE_FAST_CLASSIFIER': 'n',
    'PACKAGE_TURBOACC_INCLUDE_SHORTCUT_FE_CM': 'n',
    'PACKAGE_TURBOACC_INCLUDE_BBR_CCA': 'y',
    'PACKAGE_TURBOACC_INCLUDE_FULLCONE': 'n',
    'TARGET_ROOTFS_PARTSIZE': '1024',
}
docker = ('containerd', 'docker', 'docker-compose', 'dockerd', 'runc',
          'luci-app-dockerman', 'luci-i18n-dockerman-zh-cn')
settings.update({'PACKAGE_' + p: 'y' if profile == 'docker' else 'n' for p in docker})
for key, value in settings.items():
    base = re.sub(rf'^(?:CONFIG_{re.escape(key)}=.*|# CONFIG_{re.escape(key)} is not set)\n?', '', base, flags=re.M)
    base += f'# CONFIG_{key} is not set\n' if value == 'n' else f'CONFIG_{key}={value}\n'
(src / '.config').write_text(base)
print('STAGE configured-profile', profile, flush=True)
