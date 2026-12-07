#!/usr/bin/env python3
import hashlib
import pathlib
import time
import urllib.request
from prepare import ASSETS

urls = {
    'honk-2026.12.04.3.tar.gz':'https://codeload.github.com/kenzok8/openwrt-honk/tar.gz/refs/tags/v2026.12.04.3',
    'tailscale-1.106.4.tar.gz':'https://codeload.github.com/tailscale/tailscale/tar.gz/v1.106.4',
    'dae209-offline.tar.gz':'https://github.com/skylink9119/DaeStudio/releases/download/v2.0.9/daed-next-offline-x86_64.tar.gz',
    'bandix-core-0.12.12.tar.gz':'https://codeload.github.com/timsaya/openwrt-bandix/tar.gz/refs/tags/v0.12.12',
    'bandix-luci-0.12.12-r5.tar.gz':'https://codeload.github.com/timsaya/luci-app-bandix/tar.gz/refs/tags/v0.12.12-r5',
    'turboacc-ae412f5.tar.gz':'https://codeload.github.com/mufeng05/turboacc/tar.gz/ae412f5dffb2199bdd6c0a02a7bcba31ae0e544e',
}
assert urls.keys() == ASSETS.keys()
dest = pathlib.Path(__file__).resolve().parent.parent / 'downloads'
dest.mkdir(exist_ok=True)
for name, url in urls.items():
    p = dest / name
    if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == ASSETS[name]:
        continue
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent':'local-immortalwrt-build'})
            with urllib.request.urlopen(req, timeout=120) as response:
                data = response.read()
            assert hashlib.sha256(data).hexdigest() == ASSETS[name], f'SHA256 mismatch: {name}'
            temp = p.with_suffix('.part')
            temp.write_bytes(data)
            temp.replace(p)
            break
        except Exception:
            if attempt == 2: raise
            time.sleep(2)
    print('Verified input:', name, flush=True)
