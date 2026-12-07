#!/bin/sh
# Called before HONK starts and by netifd when local addresses change.
set -eu
target=${1:-/etc/honk/config.dae}
[ -f "$target" ] && [ ! -L "$target" ] || exit 1
lock=/var/run/honk-management-guard.lock
tries=0
until mkdir "$lock" 2>/dev/null; do
    tries=$((tries+1)); [ "$tries" -lt 5 ] || exit 75
    sleep 1
done
tmp="$(dirname "$target")/.management-guard-$$.dae"
cleanup() { rm -f "$tmp"; rmdir "$lock" 2>/dev/null || :; }
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
umask 077
addresses=$(ip -o address show | awk '
    $3=="inet" { split($4,a,"/"); if(a[1]!="0.0.0.0") print a[1] "/32" }
    $3=="inet6" { split($4,a,"/"); if(a[1]!="::") print a[1] "/128" }
' | LC_ALL=C sort -u | awk 'BEGIN { sep="" } { printf "%s%s",sep,$0; sep=", " }')
case "$addresses" in *[!0-9a-fA-F:.,/\ ]*) exit 1 ;; esac
[ -n "$addresses" ] || exit 1
( set -C; : > "$tmp" ) || exit 1
cp -p "$target" "$tmp"
awk -v addresses="$addresses" -f /usr/share/honk/management-guard.awk "$target" > "$tmp"
if cmp -s "$target" "$tmp"; then echo unchanged; exit 0; fi
# Includes still resolve beside the real file; never print the private config.
/usr/bin/honk-core config validate --config "$tmp" >/dev/null 2>&1 || exit 1
backup="$(dirname "$target")/.before-management-guard.dae"
if [ ! -e "$backup" ]; then cp -p "$target" "$backup"; chmod 0600 "$backup"; fi
mv -f "$tmp" "$target"
echo changed
