#!/bin/bash
set -euo pipefail
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export LC_ALL=C.UTF-8 TZ=Asia/Shanghai
test "$(id -u)" = 0
test "$(uname -m)" = x86_64
grep -qi microsoft /proc/sys/kernel/osrelease
getent passwd owbuild >/dev/null
bundle=$(cd -- "$(dirname -- "$0")" && pwd)
cd "$bundle"
sha256sum -c bundle.sha256 >/dev/null
out=/mnt/e/ImmortalWrt-Build/dual-20261207
mkdir -p "$out"
exec > >(tee -a "$out/build.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$out/build.exit"' EXIT
printf 'STAGE local-preflight %s\n' "$(date -Iseconds)"
missing=()
for package in gawk squashfs-tools fdisk qemu-system-x86 qemu-utils ovmf python3 meson ninja-build rsync; do
  dpkg-query -W -f='${Status}' "$package" 2>/dev/null | grep -qx 'install ok installed' || missing+=("$package")
done
if ((${#missing[@]})); then
  export DEBIAN_FRONTEND=noninteractive
  apt-get -o Acquire::Retries=3 update
  apt-get -o Acquire::Retries=3 install -y --no-install-recommends "${missing[@]}"
fi
chown owbuild:owbuild "$out"
test "$(getent passwd owbuild | cut -d: -f6)" = /home/owbuild
runuser -u owbuild -- /bin/bash "$bundle/run-local-user.sh" "$bundle" "$out"
