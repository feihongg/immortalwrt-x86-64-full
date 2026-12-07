#!/usr/bin/env python3
"""Build-time UI adapter for RTL8125/r8125 hosts lacking HW flow offload."""
import pathlib
import sys

def replace_once(text, old, new):
    if old not in text and new in text:
        return text
    assert text.count(old) == 1, old
    return text.replace(old, new)

def firewall(path):
    s = path.read_text()
    if 'local-build:software-offload-only' in s:
        return
    lines = s.splitlines(keepends=True)
    hardware = [x for x in lines if 'o.value(\'2\'' in x and 'Hardware flow offloading' in x]
    assert len(hardware) == 1
    s = s.replace(hardware[0], '\t\t\t// local-build:software-offload-only (RTL8125/r8125)\n')
    s = replace_once(s, "? (flow_offloading_hw === '1' ? '2' : '1')", "? '1'")
    s = replace_once(s, "uci.set('firewall', section_id, 'flow_offloading_hw', value === '2' ? '1' : null);",
                     "uci.unset('firewall', section_id, 'flow_offloading_hw');\n\t\t\t\tuci.unset('firewall', section_id, 'flow_offloading_hw_ipv6');")
    path.write_text(s)

def turbo(path):
    s = path.read_text()
    if 'local-build:software-offload-only' in s:
        return
    start = s.index('\t\t/* Netfilter flow offload support */')
    end = s.index('\t\t/* Shortcut-FE */', start)
    replacement = '''\t\t/* local-build:software-offload-only (RTL8125/r8125) */
\t\tconst hasOffloading = L.hasSystemFeature('offloading');
\t\tif (hasOffloading) {
\t\t\ts = m.section(form.TypedSection, 'defaults', _('Routing/NAT Offloading'),
\t\t\t\t_('Not fully compatible with QoS/SQM.'));
\t\t\ts.anonymous = true;
\t\t\ts.addremove = false;
\t\t\to = s.option(form.RichListValue, 'offloading_type', _('Flow offloading type'));
\t\t\to.value('0', _('None'));
\t\t\to.value('1', _('Software flow offloading'), _('Software based offloading for routing/NAT.'));
\t\t\to.optional = false;
\t\t\to.load = function(section_id) {
\t\t\t\treturn uci.get('firewall', section_id, 'flow_offloading') === '1' ? '1' : '0';
\t\t\t};
\t\t\to.write = function(section_id, value) {
\t\t\t\tuci.set('firewall', section_id, 'flow_offloading', value === '1' ? '1' : '0');
\t\t\t\tuci.unset('firewall', section_id, 'flow_offloading_hw');
\t\t\t\tuci.unset('firewall', section_id, 'flow_offloading_hw_ipv6');
\t\t\t};
\t\t}

'''
    s = s[:start] + replacement + s[end:]
    s = s.replace("_('Open source flow offloading engine (fast path or hardware NAT).')", "_('Software flow offloading')")
    assert 'Hardware flow offloading' not in s
    assert 'Hardware offloading protocols' not in s
    path.write_text(s)

if __name__ == '__main__':
    firewall(pathlib.Path(sys.argv[1]))
    turbo(pathlib.Path(sys.argv[2]))
    print('PASS: hardware flow offload controls removed from firewall and TurboACC; software controls retained')
