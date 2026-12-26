# -*- coding: utf-8 -*-
"""生成干净的 DTB 结构化事实（ynh733 / 0bef205fc7e1.dtb）。"""
import sys, json, struct, re
sys.path.insert(0, 'tools'); import fdt2dts

DTB = sys.argv[1] if len(sys.argv) > 1 else 'out/android/dts/0bef205fc7e1.dtb'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'raw/facts_ynh733.json'
blob = open(DTB, 'rb').read()
root, rsv, info = fdt2dts.parse(blob)

def is_str(v):
    if not v or v[-1] != 0: return False
    return all(32 <= b < 127 for b in v[:-1])
def cells(v):
    if v is None or len(v) % 4: return []
    return list(struct.unpack('>'+('I'*(len(v)//4)), v))
nodes = []; ph = {}
def walk(n, parent, path, en=True):
    p = (path + '/' + n.name) if path else n.name
    pr = dict(n.props)
    if 'phandle' in pr: ph[cells(pr['phandle'])[0]] = p
    st = pr.get('status'); st = st.split(b'\0')[0].decode() if st else 'okay'
    ok = en and st in ('okay', 'ok')
    nodes.append({'path': p, 'node': n, 'props': pr, 'ok': ok, 'status': st, 'parent': parent})
    for c in n.children: walk(c, p, p, ok)
walk(root, None, '')
byp = {r['path']: r for r in nodes}
def prop_text(v):
    return v.rstrip(b'\0').replace(b'\0', b' ').decode('latin1', 'replace').strip() if v is not None else ''
def gpio(v, n=3):
    c = cells(v); out = []
    for i in range(0, len(c)-n+1, n):
        ctrl = ph.get(c[i], 'ph%d' % c[i])
        out.append('%s pin%d flags=%d' % (ctrl, c[i+1], c[i+2]))
    return out
def dval(name, v):
    """返回 (kind, value)"""
    if v is None: return ('none', None)
    if len(v) == 0: return ('flag', True)
    if is_str(v): return ('str', prop_text(v))
    if 'gpio' in name and len(v) % 12 == 0 and len(v) <= 60:
        return ('gpio', gpio(v))
    if len(v) <= 32 and len(v) % 4 == 0:
        c = cells(v)
        if name == 'phandle': return ('phandle', 'ph%d' % c[0])
        return ('cells', c)
    return ('bytes', '%d bytes: %s%s' % (len(v), v[:16].hex(), '...' if len(v) > 16 else ''))

def dump_props(rec, skip=('phandle', 'pinctrl-0', 'pinctrl-1', 'clocks', 'resets', 'assigned-clocks', 'assigned-clock-parents', 'assigned-clock-rates', 'interrupts', 'interrupts-extended', 'pinctrl-names')):
    out = {}
    for k, v in rec['props'].items():
        if k in skip: continue
        kind, val = dval(k, v)
        if kind == 'bytes': continue
        out[k] = val
    return out

res = {}
# 1 root & chosen
rp = root.props if isinstance(root.props, dict) else dict(root.props)
res['root'] = {'model': prop_text(dict(root.props).get('model')), 'compatible': prop_text(dict(root.props).get('compatible'))}
res['chosen'] = {k: prop_text(v) if is_str(v) else cells(v) for k, v in dict(byp['chosen']['props']).items()} if 'chosen' in byp else {}
res['aliases'] = {k: prop_text(v) for k, v in byp['aliases']['props'].items()} if 'aliases' in byp else {}
res['memory'] = [{'path': r['path'], 'reg': cells(r['props'].get('reg'))} for r in nodes if r['path'].split('/')[-1].startswith('memory') and 'reg' in r['props']]
res['reserved_memory'] = []
for r in nodes:
    if r['path'].startswith('reserved-memory/') and r['path'].count('/') == 1 and 'reg' in r['props']:
        res['reserved_memory'].append({'name': r['node'].name, 'compatible': prop_text(r['props'].get('compatible')),
            'reg': [hex(x) for x in cells(r['props']['reg'])], 'no_map': 'no-map' in r['props'], 'reusable': 'reusable' in r['props']})
# 2 regulators
regs = []
for r in nodes:
    pr = r['props']; comp = prop_text(pr.get('compatible'))
    if not (comp.startswith('regulator') or 'regulator-name' in pr or 'regulator-min-microvolt' in pr): continue
    c = lambda k: (cells(pr[k])[0] if k in pr and len(pr[k]) == 4 else None)
    g = None
    if 'gpio' in pr and len(pr['gpio']) == 12: g = gpio(pr['gpio'])[0]
    if 'gpios' in pr and len(pr['gpios']) == 12: g = gpio(pr['gpios'])[0]
    vin = None
    for k, v in pr.items():
        if k in ('vin-supply', 'vdd-supply', 'vcc-supply', 'in-supply', 'parent-supply') and len(v) == 4:
            vin = '%s=%s' % (k, ph.get(cells(v)[0], cells(v)))
    regs.append({'path': r['path'], 'name': prop_text(pr.get('regulator-name')) or r['node'].name, 'compatible': comp,
        'status': r['status'], 'min_uv': c('regulator-min-microvolt'), 'max_uv': c('regulator-max-microvolt'),
        'init_uv': c('regulator-init-microvolt'), 'ramp_delay_us': c('regulator-ramp-delay'),
        'always_on': 'regulator-always-on' in pr, 'boot_on': 'regulator-boot-on' in pr,
        'gpio': g, 'vin': vin, 'enable_active_high': 'enable-active-high' in pr,
        'off_on_delay': c('regulator-off-on-delay-us'), 'startup_delay': c('startup-delay-us')})
res['regulators'] = regs
# 3 supply consumers
cons = []
for r in nodes:
    if not r['ok']: continue
    for k, v in r['props'].items():
        if k.endswith('-supply') and len(v) == 4 and k not in ('vin-supply',):
            cons.append({'consumer': r['path'], 'prop': k, 'regulator': ph.get(cells(v)[0], 'ph%d' % cells(v)[0])})
res['supply_consumers'] = cons
# 4 gpio controllers
res['gpio_controllers'] = [{'path': r['path'], 'compatible': prop_text(r['props'].get('compatible')), 'ok': r['ok'],
    'cells': cells(r['props'].get('#gpio-cells')), 'ranges': r['node'].name} for r in nodes if 'gpio-controller' in r['props'] and r['node'].name.startswith('gpio')]
# 5 gpio-innohi
gi = []
if 'gpio-innohi' in byp:
    for c in byp['gpio-innohi']['node'].children:
        pr = dict(c.props); rec = {'node': c.name}
        for k, v in pr.items():
            if k == 'phandle': continue
            kind, val = dval(k, v)
            if kind in ('gpio', 'cells', 'str', 'flag', 'phandle'): rec[k] = val
            elif k == 'pinctrl-0': rec[k] = [ph.get(cells(v)[i], cells(v)[i]) for i in range(len(cells(v)))]
        gi.append(rec)
res['gpio_innohi'] = gi
# 6 buses
def bus(pat):
    out = []
    for r in nodes:
        if not re.match(pat, r['path'].split('/')[-1]): continue
        if '/' in r['path'] and r['path'].split('/')[0] not in ('i2c@fd880000','i2c@fea90000','i2c@fec80000','i2c@fec90000','i2c@feca0000','i2c@feaa0000','i2c@feab0000','i2c@feac0000','i2c@fec50000','spi@feb20000','spi@fe2b0000','serial@feb50000','serial@febb0000','serial@feca0000','serial@fec90000','serial@fe2c0000','i2c@feac0000','spi@feb30000'):
            # only top-level buses (or cec/other i2c inside?) keep any depth 0
            if '/' in r['path']: continue
        kids = []
        for c in r['node'].children:
            cp = dict(c.props)
            krec = {'name': c.name, 'compatible': prop_text(cp.get('compatible')), 'reg': cells(cp.get('reg')), 'status': (cp.get('status', b'okay').split(b'\0')[0].decode() if 'status' in cp else 'okay')}
            if krec['compatible']:
                for k, v in cp.items():
                    if k in ('compatible', 'reg', 'status', 'phandle', 'pinctrl-0', 'pinctrl-names', 'clocks', 'clock-names', 'interrupts', 'interrupt-parent', 'resets', 'reset-names', 'power-domains', 'io-channels', 'io-channel-names'): continue
                    kind, val = dval(k, v)
                    if kind != 'bytes' and not (isinstance(val, str) and len(val) > 160): krec[k] = val
            kids.append(krec)
        out.append({'path': r['path'], 'ok': r['ok'], 'compatible': prop_text(r['props'].get('compatible')), 'reg': cells(r['props'].get('reg')), 'properties': {k: v for k, v in dump_props(r).items() if k not in ('compatible','reg','status')}, 'children': kids})
    return out
res['i2c'] = bus(r'^i2c@')
res['spi'] = bus(r'^spi@')
res['uart'] = bus(r'^serial@')
# 7 all enabled devices w/ compatible
devs = []
for r in nodes:
    if not r['ok']: continue
    comp = prop_text(r['props'].get('compatible'))
    if not comp: continue
    devs.append({'path': r['path'], 'compatible': comp})
res['devices'] = devs
# 8 display subtree
disp = {}
for key, path in [('lcd_param', 'lcd_param'), ('backlight0', 'backlight0'), ('backlight1', 'backlight1'), ('backlight2', 'backlight2'), ('backlight3', 'backlight3'), ('panel_dsi0', 'dsi@fde20000/panel@0'), ('panel_dsi1', 'dsi@fde30000/panel@0'), ('dsi0', 'dsi@fde20000'), ('dsi1', 'dsi@fde30000'), ('dsi2', 'dsi@fde40000'), ('dsi3', 'dsi@fde50000'), ('vop', 'vop@fdd90000'), ('hdmi0', 'hdmi@fde80000'), ('hdmi1', 'hdmi@fdea0000'), ('dp0', 'dp@fde60000'), ('dp0_in', 'dp@fde60000/in@fde60000'), ('edp0', 'edp@fdea0000'), ('edp1', 'edp@fdee0000'), ('hdmirx', 'hdmirx-controller@fdee0000')]:
    if path not in byp: continue
    r = byp[path]; rec = {'ok': r['ok'], 'compatible': prop_text(r['props'].get('compatible')), 'props': dump_props(r, skip=('phandle',))}
    rec['children'] = []
    for c in r['node'].children:
        cpr = dict(c.props); crec = {'name': c.name, 'compatible': prop_text(cpr.get('compatible')), 'props': {}}
        for k, v in cpr.items():
            if k == 'phandle': continue
            kind, val = dval(k, v)
            if kind == 'cells' and k in ('source','bridge','backlight','target','remote-endpoint') and len(val) == 1:
                val = ph.get(val[0], val)
            if kind != 'bytes': crec['props'][k] = val
        if 'dev_name' in crec['props']: crec['props']['dev_name'] = crec['props']['dev_name'].rstrip('\0')
        rec['children'].append(crec)
    disp[key] = rec
# panels anywhere
pn = []
for r in nodes:
    if 'panel' in r['node'].name or 'panel' in prop_text(r['props'].get('compatible')):
        if r['props']:
            pn.append({'path': r['path'], 'ok': r['ok'], 'compatible': prop_text(r['props'].get('compatible')), 'props': {k: v for k, v in dump_props(r, skip=()).items() if k not in ('panel-init-sequence', 'panel-exit-sequence')}})
res['panels'] = pn
res['display'] = disp
# backlight pwm & pwm nodes
res['pwm_nodes'] = [{'path': r['path'], 'ok': r['ok'], 'compatible': prop_text(r['props'].get('compatible')), 'props': dump_props(r)} for r in nodes if r['path'].split('/')[-1].startswith(('pwm@', 'pwm')) or 'pwm' in r['node'].name]
# 9 audio
audio = []
for r in nodes:
    p = r['path']; comp = prop_text(r['props'].get('compatible'))
    if any(x in p for x in ('sound', 'es8388', 'i2s@', 'spdif', 'pdm', 'acodec', 'rockchip,rk', 'hdmi1-sound', 'hdmiin-sound')) or any(x in comp for x in ('sound', 'codec', 'i2s', 'es8388')):
        if any(x in p.split('/')[-1] for x in ('sound', 'es8388', 'i2s@', 'spdif', 'pdm', 'acodec')):
            rec = {'path': p, 'ok': r['ok'], 'compatible': comp, 'props': {}}
            for k, v in dump_props(r, skip=('phandle','pinctrl-0')).items():
                rec['props'][k] = v
            if 'rockchip,audio-routing' in r['props']:
                rec['props']['rockchip,audio-routing'] = [s.decode('latin1') for s in r['props']['rockchip,audio-routing'].split(b'\0') if s]
            # resolve refs
            for k in ('rockchip,cpu', 'rockchip,codec', 'backlight', 'bridge', 'source'):
                if k in rec['props'] and isinstance(rec['props'][k], list) and len(rec['props'][k]) == 1:
                    rec['props'][k] = ph.get(rec['props'][k][0], rec['props'][k])
            audio.append(rec)
res['audio'] = audio
# 10 camera
cam = []
for r in nodes:
    p = r['path']; comp = prop_text(r['props'].get('compatible'))
    if any(x in p.lower() for x in ('gc2053', 'gc2093', 'gc2', 'csi2', 'mipi', 'rkisp', 'isp@', 'cif', 'rkcif', 'dphy', 'camera', 'ov')) or any(x in comp.lower() for x in ('gc2053', 'gc2093', 'camera', 'video', 'isp', 'csi')):
        if r['path'].count('/') >= 1 and ('panel' in p or 'dsi' in p): continue
        rec = {'path': p, 'ok': r['ok'], 'compatible': comp}
        rec['props'] = {k: v for k, v in dump_props(r, skip=('phandle','pinctrl-0','pinctrl-names','clocks','clock-names','resets','reset-names','power-domains','iommus','phys','phy-names','interrupts','interrupt-parent')).items() if not (isinstance(v, str) and len(v) > 120)}
        cam.append(rec)
res['camera'] = cam
# 11 wireless
wl = {}
for k in ('wireless-wlan', 'wireless-bluetooth', 'sdio-pwrseq', 'mmc@fe2c0000', 'mmc@fe2d0000', 'mmc@fe2e0000', 'pinctrl/wireless-wlan/wifi-host-wake-irq', 'pinctrl/wireless-bluetooth/bt-reset-gpio', 'pinctrl/wireless-bluetooth/bt-wake-gpio', 'pinctrl/wireless-bluetooth/bt-irq-gpio', 'pinctrl/wireless-bluetooth/uart9-gpios', 'pinctrl/sdio-pwrseq/wifi-enable-h'):
    if k not in byp: continue
    r = byp[k]
    rec = {'ok': r['ok'], 'compatible': prop_text(r['props'].get('compatible'))}
    if k.startswith('pinctrl/'):
        rec['props'] = {'rockchip,pins': cells(r['props'].get('rockchip,pins'))}
    else:
        rec['props'] = {kk: vv for kk, vv in dump_props(r).items()}
        if 'rockchip,pins' in r['props']: rec['props']['rockchip,pins'] = cells(r['props']['rockchip,pins'])
        if 'mmc-pwrseq' in r['props']: rec['props']['mmc-pwrseq'] = ph.get(cells(r['props']['mmc-pwrseq'])[0], '?')
        if 'reset-gpios' in r['props']: rec['props']['reset-gpios'] = gpio(r['props']['reset-gpios'])
        if 'clocks' in r['props']: rec['props']['clocks'] = [ph.get(x, x) for x in cells(r['props']['clocks'])]
    wl[k] = rec
res['wireless'] = wl
# 12 usb/pcie/sata/storage
hs = []
for r in nodes:
    p = r['path']; comp = prop_text(r['props'].get('compatible'))
    if re.search(r'(usb|typec|tcpm|fusb|dwc3|xhci|ehci|ohci|udc|combphy|pcie|sata|ahci|nvme|mmc@|sdhci|rockchip,rk3588-sata|snps,dwc3)', p + ' ' + comp, re.I):
        if p.count('/') >= 2: continue
        rec = {'path': p, 'ok': r['ok'], 'compatible': comp}
        rec['props'] = {k: v for k, v in dump_props(r, skip=('phandle',)).items() if not (isinstance(v, str) and len(v) > 100)}
        hs.append(rec)
res['usb_pcie_storage'] = hs
# 13 mcu / pmic / misc controllers
miscn = []
for r in nodes:
    p = r['path']; comp = prop_text(r['props'].get('compatible'))
    if 'mcu_s105' in p or 'rk806' in p or 'rk860' in p or 'pcf8563' in p or 'gt9xx' in p or 'es8388' in p or 'gm8775' in p or 'fan' in p or 'watchdog' in p or 'saradc' in p or 'rtc' in p.lower() or 'ipc' in p or 'mailbox' in p or 'wk2xxx' in p:
        if p.endswith('/regulators'): continue
        rec = {'path': p, 'ok': r['ok'], 'compatible': comp, 'props': dump_props(r)}
        miscn.append(rec)
res['misc_devices'] = miscn
# 14 thermal
th = []
for r in nodes:
    if r['path'].startswith('thermal-zones/') and r['path'].count('/') == 1:
        trips = []; cmaps = []
        for sub in r['node'].children:
            if sub.name == 'trips':
                for c in sub.children:
                    cp = dict(c.props)
                    trips.append({'name': c.name, 'type': prop_text(cp.get('type')), 'temp_mc': cells(cp.get('temperature'))[0] if 'temperature' in cp else None,
                                  'hyst': cells(cp.get('hysteresis'))[0] if 'hysteresis' in cp else None})
            if sub.name == 'cooling-maps':
                for c in sub.children:
                    cp = dict(c.props)
                    cm = {k: prop_text(v) for k, v in cp.items() if is_str(v)}
                    for k, v in cp.items():
                        if k == 'cooling-device':
                            cc = cells(v); cm[k] = [ph.get(x, x) if x in ph else x for x in cc]
                    cmaps.append(cm)
        th.append({'zone': r['node'].name, 'polling': cells(r['props'].get('polling-delay'))[0] if 'polling-delay' in r['props'] else None,
                   'sustainable_power': cells(r['props'].get('sustainable-power'))[0] if 'sustainable-power' in r['props'] else None,
                   'trips': trips, 'cooling_maps': cmaps})
res['thermal_zones'] = th
opp = []
for r in nodes:
    if 'opp-table' in r['node'].name:
        ent = []
        for c in r['node'].children:
            cp = dict(c.props)
            e = {'name': c.name, 'hz': cells(cp.get('opp-hz')), 'uv': cells(cp.get('opp-microvolt')), 'opp': cells(cp.get('opp-supported-hw'))}
            ent.append(e)
        opp.append({'name': r['node'].name, 'path': r['path'], 'entries': ent})
res['opp_tables'] = opp
# 15 pinctrl
res['pinctrl'] = {'groups': len([r for r in nodes if r['path'].startswith('pinctrl/') and r['path'].count('/') == 1]),
    'buses': [r['node'].name for r in nodes if r['path'].startswith('pinctrl/') and r['path'].count('/') == 1]}
# 16 enabled top-level
res['top_nodes'] = [{'name': r['node'].name, 'compatible': prop_text(r['props'].get('compatible')), 'ok': r['ok']} for r in nodes if '/' not in r['path'] and r['path'] != '']
def _def(o):
    return o.decode('latin1') if isinstance(o, bytes) else str(o)
json.dump(res, open(OUT, 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=_def)
print('written', OUT)
for k in res: print(' ', k, len(res[k]) if hasattr(res[k], '__len__') else '')
