# -*- coding: utf-8 -*-
import sys, struct
sys.path.insert(0, 'tools'); import fdt2dts

files = [('ynh733', 'out/android/dts/0bef205fc7e1.dtb'), ('ynh732', 'out/android/dts/4d3b0b81d602.dtb'), ('rk-kernel/evb7', 'out/android/dts/af975e20f697.dtb')]
def flat(path):
    root, rsv, info = fdt2dts.parse(open(path, 'rb').read())
    d = {}
    def walk(n, p):
        q = (p + '/' + n.name) if p else n.name
        d[q] = dict(n.props)
        for c in n.children: walk(c, q)
    walk(root, '')
    return d
D = [(t, flat(p)) for t, p in files]
def fmt(v):
    if v is None: return '-'
    if v.endswith(b'\0') and all(32 <= c < 127 for c in v[:-1]): return v.rstrip(b'\0').replace(b'\0', b'|').decode()
    if len(v) % 4 == 0 and len(v) <= 16: return '<' + ' '.join(hex(x) for x in struct.unpack('>'+('I'*(len(v)//4)), v)) + '>'
    return v[:24].hex() + ('...' if len(v) > 24 else '')
base_t, base = D[0]
out = ['# 三份 Android DTB 差异（基准 = ynh733）\n']
for tag, path in D[1:]:
    out.append('\n## %s vs %s\n' % (tag, base_t))
    out.append('### 仅 %s 有的节点 (%d)' % (tag, len(set(path)-set(base))))
    for k in sorted(set(path)-set(base)): out.append('- `%s`  compatible=%s' % (k, fmt(path[k].get('compatible'))))
    out.append('\n### 仅 %s 有的节点 (%d)' % (base_t, len(set(base)-set(path))))
    for k in sorted(set(base)-set(path)): out.append('- `%s`  compatible=%s' % (k, fmt(base[k].get('compatible'))))
    out.append('\n### 共有节点中属性不同')
    for k in sorted(set(base) & set(path)):
        diffs = []
        for pk in sorted(set(base[k]) | set(path[k])):
            a = base[k].get(pk); b = path[k].get(pk)
            if a != b:
                if pk in ('phandle', 'linux,phandle'): continue
                diffs.append((pk, fmt(a), fmt(b)))
        if diffs:
            out.append('- `%s`' % k)
            for pk, a, b in diffs: out.append('  - %s: %s → %s' % (pk, a, b))
txt = '\n'.join(out)
open('raw/dtb_diff.md', 'w', encoding='utf-8').write(txt)
print(txt[:6000])
print('... total lines', txt.count('\n'))
