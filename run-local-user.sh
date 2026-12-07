#!/bin/bash
set -euo pipefail
umask 022
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export LC_ALL=C.UTF-8 TZ=Asia/Shanghai
test "$(id -u)" != 0
root=/home/owbuild/immortalwrt-full
source_bundle=$1
export DUAL_BUILD_OUT=$2
test "$(findmnt -T "$root" -no FSTYPE)" = ext4
exec 9>"$root/.dual-build.lock"
flock -n 9 || { echo 'Another local dual build is running'; exit 65; }
stamp=$(date +%Y%m%d-%H%M%S)
export DUAL_BUILD_ID="$stamp"
bundle="$root/local-bundles/dual-$stamp"
mkdir -p "$bundle"
rsync -rlt --chmod=Du=rwx,Dgo=rx,Fu=rw,Fgo=r "$source_bundle/" "$bundle/"
cd "$bundle"
sha256sum -c bundle.sha256 >/dev/null
python3 build/test-guard.py
python3 build/test-prepare.py
python3 build/fetch-inputs.py
python3 build/prepare.py
cd "$root/openwrt"
jobs=6
if [ "$(awk '/MemTotal/ {print $2}' /proc/meminfo)" -lt 8000000 ]; then jobs=2; fi
mkdir -p "$DUAL_BUILD_OUT/candidates" "$DUAL_BUILD_OUT/validation"
for profile in docker no-docker; do
  printf '\nSTAGE build-%s %s\n' "$profile" "$(date -Iseconds)"
  python3 "$bundle/build/profile.py" "$profile"
  make defconfig
  for package in honk luci-app-honk lucky tailscale luci-app-tailscale-community qemu-ga bandix luci-app-bandix luci-app-turboacc luci-app-daed-next; do
    grep -Fx "CONFIG_PACKAGE_$package=y" .config >/dev/null || { echo "Required package not selected: $package"; exit 1; }
  done
  if [ "$profile" = no-docker ]; then
    ! grep -Eq '^CONFIG_PACKAGE_(docker|dockerd|docker-compose|containerd|runc|luci-app-dockerman)=y$' .config
  fi
  make download -j"$jobs"
  if ! make -j"$jobs"; then make -j1 V=s; fi
  python3 "$bundle/build/verify-image.py" "$profile" "$DUAL_BUILD_OUT"
  python3 "$bundle/build/smoke-qemu.py" "$profile" "$DUAL_BUILD_OUT"
done
python3 "$bundle/build/finalize.py" "$DUAL_BUILD_OUT" "$bundle"
printf 'STAGE complete-both-profiles %s\n' "$(date -Iseconds)"
