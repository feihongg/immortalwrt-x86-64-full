#!/usr/bin/env python3
"""Exercise the actual firmware AWK renderer with saved/global/IPv6 fixtures."""
import pathlib
import subprocess
import sys

renderer = pathlib.Path(__file__).with_name("management-guard.awk")

def render(config, addresses="192.168.5.1/32, 240e:1234::1/128"):
    return subprocess.run(["awk", "-v", f"addresses={addresses}", "-f", str(renderer)],
                          input=config, text=True, capture_output=True)

old = """global { lan_interface: br-lan }
dns { upstream { local: 'udp://127.0.0.1:53' } routing { request { fallback: local } } }
routing {
    l4proto(tcp, udp) -> proxy # doona: outbound mode
    dip(geoip:private) -> direct
    domain(regex: 'example\\{a\\}#test') -> proxy
    fallback: direct
}
"""
first = render(old)
assert first.returncode == 0, first.stderr
assert first.stdout.index("# local-build:management-begin") > first.stdout.index("\nrouting {")
assert first.stdout.index("pname(dnsmasq)") < first.stdout.index("# doona: outbound mode")
assert "240e:1234::1/128" in first.stdout
assert "&& !dport(53) -> direct(must)" in first.stdout
assert "dns { upstream" in first.stdout
assert render(first.stdout).stdout == first.stdout, "renderer must be idempotent"
changed = render(first.stdout, "192.168.1.1/32, fd12:3456::1/128")
assert changed.returncode == 0
assert "192.168.5.1/32" not in changed.stdout and "fd12:3456::1/128" in changed.stdout
assert render("routing { fallback: direct }\n").returncode == 0
for broken in ["dns { routing { request {} } }\n", "routing {\n", "routing {}\nrouting {}\n"]:
    assert render(broken).returncode != 0
print("PASS: old config, global prefix, nested DNS, IPv4/IPv6 changes, idempotence, malformed-input rejection")
