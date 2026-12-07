#!/usr/bin/env python3
"""Boot each image in an isolated local UEFI guest; never touch live routers."""
import base64
import json
import os
import pathlib
import shutil
import socket
import struct
import subprocess
import sys
import time
import urllib.request

profile, output = sys.argv[1:]
out = pathlib.Path(output)
work = pathlib.Path('/home/owbuild/immortalwrt-full/dual-verification') / os.environ['DUAL_BUILD_ID'] / profile
ga = work / 'qga.sock'
serial = work / 'serial.log'
ovmf = pathlib.Path('/usr/share/OVMF')
code = ovmf / 'OVMF_CODE_4M.fd'
vars_template = ovmf / 'OVMF_VARS_4M.fd'
assert code.is_file() and vars_template.is_file()
shutil.copyfile(vars_template, work / 'OVMF_VARS.fd')
subprocess.run(['qemu-img','create','-q','-f','qcow2','-F','raw','-b',str(work/'image.img'),str(work/'smoke.qcow2')], check=True)
cmd = ['qemu-system-x86_64','-machine','q35,accel=tcg','-cpu','max','-smp','2','-m','1024',
       '-display','none','-monitor','none','-serial',f'file:{serial}',
       '-drive',f'if=pflash,format=raw,readonly=on,file={code}',
       '-drive',f'if=pflash,format=raw,file={work/"OVMF_VARS.fd"}',
       '-drive',f'if=virtio,format=qcow2,file={work/"smoke.qcow2"}',
       '-netdev','user,id=lan,net=192.168.1.0/24,host=192.168.1.2,dhcpstart=192.168.1.100,hostfwd=tcp:127.0.0.1:18080-192.168.1.1:80,hostfwd=tcp:127.0.0.1:12024-192.168.1.1:2024,hostfwd=udp:127.0.0.1:1053-192.168.1.1:53',
       '-device','virtio-net-pci,netdev=lan',
       '-netdev','user,id=wan','-device','virtio-net-pci,netdev=wan',
       '-device','virtio-serial-pci','-chardev',f'socket,path={ga},server=on,wait=off,id=qga',
       '-device','virtserialport,chardev=qga,name=org.qemu.guest_agent.0']
log = (work / 'qemu.log').open('w')
process = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
proof = {'profile':profile, 'build_id':os.environ['DUAL_BUILD_ID'], 'uefi':True, 'network':'QEMU user networking; localhost forwards only', 'checks':[]}

def request(command, arguments=None):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(5)
        sock.connect(str(ga))
        message = {'execute':command,'id':'local-test'}
        if arguments is not None: message['arguments'] = arguments
        sock.sendall(json.dumps(message).encode() + b'\n')
        f = sock.makefile('rb')
        while True:
            data = f.readline().lstrip(b'\xff')
            if not data: raise RuntimeError('guest agent disconnected')
            value = json.loads(data)
            if value.get('id') == 'local-test':
                assert 'error' not in value, value
                return value['return']

def guest(script):
    result = request('guest-exec', {'path':'/bin/sh','arg':['-c',script],'capture-output':True})
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        status = request('guest-exec-status', {'pid':result['pid']})
        if status.get('exited'):
            stdout = base64.b64decode(status.get('out-data','')).decode(errors='replace')
            stderr = base64.b64decode(status.get('err-data','')).decode(errors='replace')
            assert status.get('exitcode') == 0, (stdout, stderr)
            return stdout
        time.sleep(1)
    raise TimeoutError('guest command timed out')

def http(port):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    response = opener.open(f'http://127.0.0.1:{port}/', timeout=15)
    assert response.status == 200
    return len(response.read())

def dns():
    # A local name exercises HONK's LAN DNS admission and dnsmasq backend.
    query = struct.pack('!HHHHHH', 0x5a31,0x100,1,0,0,0) + b'\x09localhost\x00' + struct.pack('!HH',1,1)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(8)
        sock.sendto(query, ('127.0.0.1',1053))
        response = sock.recv(8192)
    identifier, flags = struct.unpack('!HH',response[:4])
    assert identifier == 0x5a31 and flags & 0x8000
    assert flags & 15 in (0,3), f'DNS SERVFAIL or refused: {flags & 15}'
    return flags & 15

try:
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        if process.poll() is not None: raise RuntimeError('QEMU exited: ' + (work/'qemu.log').read_text())
        try:
            request('guest-ping')
            break
        except (OSError, ValueError, AssertionError):
            time.sleep(2)
    else: raise TimeoutError('UEFI guest did not start its guest agent')
    proof['checks'].append('UEFI boot and QEMU guest-ping')
    summary = guest('''set -e
test -s /sys/kernel/btf/vmlinux
test -z "$(uci -q get 'firewall.@defaults[0].flow_offloading_hw')"
test "$(uci -q get 'firewall.@defaults[0].flow_offloading')" = 0
pidof honk-core >/dev/null
/usr/sbin/tailscale version | head -n 1
/usr/bin/qemu-ga --version | head -n 1
echo GUARD=$(/usr/share/honk/management-guard.sh)
''')
    assert '1.106.4' in summary and '10.1.2' in summary and 'GUARD=unchanged' in summary, summary
    proof['checks'].append('BTF, running HONK, Tailscale/QGA versions, compatible defaults, idempotent guard')
    http(18080)
    http(12024)
    dns()
    proof['checks'].append('LuCI, DaeStudio HTTP and LAN DNS')
    # Model a retained old Global-mode file, then exercise the real hotplug hook.
    guest('''set -e
cp -p /etc/honk/config.dae /etc/honk/test-before.dae
sed -i '/# local-build:management-begin/,/# local-build:management-end/d' /etc/honk/config.dae
sed -i '/^routing {/a\\    l4proto(tcp, udp) -> proxy # saved global mode test' /etc/honk/config.dae
ip addr add 192.168.77.1/24 dev br-lan
ip -6 addr add fd12:3456:789a::1/64 dev br-lan
ACTION=ifupdate INTERFACE=lan /etc/hotplug.d/iface/95-honk-management
grep -Fq '192.168.77.1/32' /etc/honk/config.dae
grep -Fq 'fd12:3456:789a::1/128' /etc/honk/config.dae
awk '/# local-build:management-begin/ {guard=NR} /saved global mode test/ {if(!guard || guard>=NR) exit 1; seen=1} END {if(!seen) exit 1}' /etc/honk/config.dae
''')
    time.sleep(3)
    http(18080)
    dns()
    proof['checks'].append('retained Global config, first-rule management guard, changing LAN IPv4/IPv6, LuCI/DNS still reachable')
    guest('''set -e
mv /etc/honk/test-before.dae /etc/honk/config.dae
/usr/share/honk/management-guard.sh >/dev/null
honk-core reload >/dev/null
uci set bandix.general.iface=br-lan
uci set bandix.traffic.enabled=1
/etc/init.d/bandix restart
''')
    time.sleep(5)
    guest('pidof honk-core >/dev/null && pidof bandix >/dev/null')
    http(18080)
    dns()
    proof['checks'].append('Bandix traffic monitoring coexists with HONK for management and DNS tests')
    proof['summary'] = summary
    proof['result'] = 'passed'
    (out/'validation'/f'{profile}-qemu.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('STAGE UEFI-smoke-passed', profile, flush=True)
finally:
    process.terminate()
    try: process.wait(timeout=15)
    except subprocess.TimeoutExpired:
        process.kill(); process.wait()
    log.close()
    if serial.exists(): shutil.copyfile(serial, out/'validation'/f'{profile}-serial.log')
    shutil.copyfile(work/'qemu.log', out/'validation'/f'{profile}-qemu.log')
