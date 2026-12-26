# -*- coding: utf-8 -*-
"""校验 u-boot.itb 内各 image 的 sha256 与 FIT hash 节点一致，并提取版本字符串。"""
import struct, hashlib, json, re, sys
sys.path.insert(0, 'tools'); import fdt2dts
itb = open('out/u-boot/u-boot.itb', 'rb').read()
root, rsv, info = fdt2dts.parse(itb)
res = {'itb_size': len(itb), 'images': {}, 'configurations': {}}
def props(n): return dict(n.props)
for n in root.children:
    if n.name == 'images':
        for im in n.children:
            p = props(im)
            pos = struct.unpack('>I', p['data-position'])[0]
            sz = struct.unpack('>I', p['data-size'])[0]
            data = itb[pos:pos+sz]
            h = p.get('hash')
            fit_hash = None
            if h:
                hn = struct.unpack('>I', p.get('hash-1' if 'hash-1' in p else 'hash'))[0] if False else None
            # hash is a subnode
            hsh = None; algo = None
            for c in im.children:
                if c.name.startswith('hash'):
                    cp = props(c)
                    if 'value' in cp:
                        hsh = cp['value'].hex(); algo = cp.get('algo', b'').rstrip(b'\0').decode()
            calc = hashlib.sha256(data).hexdigest()
            rec = {'pos': pos, 'size': sz, 'type': p.get('type', b'').rstrip(b'\0').decode(),
                   'desc': p.get('description', b'').rstrip(b'\0').decode(),
                   'arch': p.get('arch', b'').rstrip(b'\0').decode() if 'arch' in p else '',
                   'os': p.get('os', b'').rstrip(b'\0').decode() if 'os' in p else '',
                   'load': hex(struct.unpack('>I', p['load'])[0]) if 'load' in p else '',
                   'compression': p.get('compression', b'').rstrip(b'\0').decode() if 'compression' in p else '',
                   'sha256': calc, 'fit_sha256': hsh, 'hash_ok': (hsh == calc)}
            res['images'][im.name] = rec
    if n.name == 'configurations':
        for c in n.children:
            cp = props(c)
            res['configurations'][c.name] = {k: (v.rstrip(b'\0').decode() if k != 'kernel' and all(32<=b<127 for b in v.rstrip(b'\0')) and v.endswith(b'\0') else (struct.unpack('>I', v)[0] if len(v)==4 else v.hex())) for k, v in cp.items()}
            res['configurations'][c.name]['subnodes'] = [x.name for x in c.children]
json.dump(res, open('raw/fit_verify.json', 'w'), indent=1, ensure_ascii=False)
for k, v in res['images'].items():
    print('%-8s pos=%#08x size=%-8d load=%-12s sha256=%s fit=%s %s' % (k, v['pos'], v['size'], v['load'], v['sha256'][:16], (v['fit_sha256'] or '')[:16], 'OK' if v['hash_ok'] else 'MISMATCH'))
print('configs', json.dumps(res['configurations'], ensure_ascii=False))
# version strings
for name in ['uboot.bin', 'atf-1.bin', 'optee.bin']:
    d = open('out/u-boot/fit/' + name, 'rb').read()
    ss = [m.group().decode('latin1') for m in re.finditer(rb'[ -~]{8,}', d)]
    hits = [s for s in ss if re.search(r'(U-Boot 20|v2\.\d|OP-TEE|ATF|Trusted Firmware|Version|20\d\d\.\d\d)', s)]
    print('\n##', name, 'strings', len(ss))
    for s in hits[:12]: print('  ', s[:150])
